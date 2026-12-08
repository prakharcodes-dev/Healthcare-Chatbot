import numpy as np
from fuzzywuzzy import fuzz
from backend.utils import normalize_symptom_term


def _normalize_symptom(value):
    return normalize_symptom_term(value)


def _negative_adjustment(score, disease_terms, negative_display):
    negative_terms = set(negative_display)
    contradicted = disease_terms & negative_terms
    # Absence is weak evidence because catalog symptoms are associations, not
    # required criteria. A direct contradiction lowers the heuristic score but
    # never removes a candidate.
    penalty = min(0.20, 0.20 * len(contradicted))
    evidence = [negative_display[term] for term in negative_display if term in contradicted]
    return score * (1 - penalty), evidence


def _unique_ranked(matches, limit):
    best_by_name = {}
    for match in matches:
        key = match['disease'].strip().casefold()
        current = best_by_name.get(key)
        if current is None or match.get('match_score', 0) > current.get('match_score', 0):
            best_by_name[key] = match
    ranked = sorted(
        best_by_name.values(),
        key=lambda item: (item.get('match_score', 0), item.get('confidence', 0)),
        reverse=True,
    )
    return ranked[:limit]


_LEADING_MODIFIERS = {
    'acute', 'chronic', 'sudden', 'severe', 'mild', 'high', 'low',
    'persistent', 'recurrent', 'intermittent', 'progressive', 'gradual',
    'unexplained', 'unintentional', 'prolonged', 'occasional', 'frequent',
}


def _phrase_score(query, candidate):
    """Score phrase similarity with cautious support for detail-rich wording."""
    if query == candidate:
        return 100
    score = fuzz.ratio(query, candidate)
    if score >= 90:
        return score

    query_words = query.split()
    while len(query_words) > 1 and query_words[0] in _LEADING_MODIFIERS:
        query_words.pop(0)
    if len(query_words) < len(query.split()):
        reduced_score = fuzz.ratio(' '.join(query_words), candidate)
        if reduced_score >= 90:
            return min(94, reduced_score)

    # A shared multiword phrase can support a partial match, but a single
    # generic word never becomes a high-scoring symptom match.
    if len(candidate.split()) >= 2 and candidate in query:
        return 72
    if len(query.split()) >= 2 and query in candidate:
        return 72
    return 0


class EnhancedDiseaseMatcher:
    def __init__(self, diseases):
        self.diseases = diseases
        self._disease_symptom_terms = []
        self._disease_symptom_sets = []
        self._disease_display_symptoms = []
        for disease in diseases:
            display = {}
            for symptom in disease.get('symptoms', []):
                if isinstance(symptom, str) and symptom.strip():
                    display.setdefault(_normalize_symptom(symptom), symptom.strip())
            terms = tuple(display)
            self._disease_symptom_terms.append(terms)
            self._disease_symptom_sets.append(set(terms))
            self._disease_display_symptoms.append(display)
        self.symptom_index = self._build_symptom_index()
        self.symptom_to_idx, self.disease_vectors = self._build_disease_vectors()
    
    def _build_symptom_index(self):
        symptom_index = {}
        for idx, disease in enumerate(self.diseases):
            for symptom in disease['symptoms']:
                symptom_lower = symptom.lower()
                if symptom_lower not in symptom_index:
                    symptom_index[symptom_lower] = []
                symptom_index[symptom_lower].append({
                    'disease_idx': idx,
                    'disease': disease['disease']
                })
        return symptom_index
    
    def _build_disease_vectors(self):
        # A single deterministic vocabulary must be reused at query time. The
        # former implementation rebuilt it from a set in vector_match(), so
        # vector positions could differ and duplicate disease names overwrote
        # one another in a dict.
        vocabulary = sorted({
            _normalize_symptom(symptom)
            for disease in self.diseases
            for symptom in disease.get('symptoms', [])
            if isinstance(symptom, str) and symptom.strip()
        })
        symptom_to_idx = {symptom: idx for idx, symptom in enumerate(vocabulary)}
        vectors = []
        for disease in self.diseases:
            vector = [0] * len(vocabulary)
            for symptom in disease.get('symptoms', []):
                if isinstance(symptom, str) and symptom.strip():
                    vector[symptom_to_idx[_normalize_symptom(symptom)]] = 1
            vectors.append(vector)
        return symptom_to_idx, vectors
    
    def _fuzzy_match(self, user_symptom, symptom_list, threshold=70):
        matches = []
        user_lower = user_symptom.lower()
        for symptom in symptom_list:
            if not isinstance(symptom, str):
                continue
            score = fuzz.ratio(user_lower, symptom.lower())
            # Whole-phrase comparison avoids awarding a perfect score when a
            # short common word is merely contained in a long composite phrase.
            if score >= max(threshold, 85):
                matches.append((symptom, score))
        return sorted(matches, key=lambda x: x[1], reverse=True)
    
    def _cosine_similarity(self, v1, v2):
        dot = np.dot(v1, v2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        return dot / (norm1 * norm2) if norm1 and norm2 else 0
    
    def match_with_weights(self, user_symptoms, symptom_weights=None, negative_symptoms=None):
        if symptom_weights is None:
            symptom_weights = {s: 1.0 for s in user_symptoms}
        negative_symptoms = negative_symptoms or []
        user_symptom_list = list(symptom_weights)
        normalized_users = [_normalize_symptom(s) for s in user_symptom_list]
        user_weights = [symptom_weights[s] for s in user_symptom_list]
        max_possible = sum(user_weights)
        negative_display = {}
        for symptom in negative_symptoms:
            if isinstance(symptom, str) and symptom.strip():
                negative_display.setdefault(_normalize_symptom(symptom), symptom)
        
        matches = []
        
        for disease_idx, disease in enumerate(self.diseases):
            display_symptoms = self._disease_display_symptoms[disease_idx]
            disease_symptoms = self._disease_symptom_terms[disease_idx]
            if not disease_symptoms:
                continue

            # Build a one-to-one set of query-to-catalog matches. One dataset
            # symptom cannot satisfy several different user symptoms.
            candidates = []
            for user_index, normalized_user in enumerate(normalized_users):
                for disease_symptom_index, disease_symptom in enumerate(disease_symptoms):
                    if normalized_user == disease_symptom:
                        component_score = 100
                    else:
                        component_score = _phrase_score(normalized_user, disease_symptom)
                    if component_score:
                        candidates.append((component_score, user_index, disease_symptom_index))

            candidates.sort(key=lambda candidate: (-candidate[0], candidate[1], candidate[2]))
            used_users, used_disease_symptoms = set(), set()
            assignments = []
            for component_score, user_index, disease_symptom_index in candidates:
                if user_index in used_users or disease_symptom_index in used_disease_symptoms:
                    continue
                used_users.add(user_index)
                used_disease_symptoms.add(disease_symptom_index)
                assignments.append((component_score / 100.0, user_index, disease_symptom_index))

            if assignments:
                query_coverage = sum(
                    score * user_weights[user_index]
                    for score, user_index, _ in assignments
                ) / max_possible if max_possible else 0
                disease_coverage = sum(score for score, _, _ in assignments) / len(disease_symptoms)
                final_score = (0.65 * query_coverage + 0.35 * disease_coverage) * 100
                final_score, negative_evidence = _negative_adjustment(
                    final_score, self._disease_symptom_sets[disease_idx], negative_display
                )
                confidence = final_score
                matched_symptoms = [user_symptom_list[user_index] for _, user_index, _ in assignments]
                matched_dataset_symptoms = [display_symptoms[disease_symptoms[disease_index]] for _, _, disease_index in assignments]
                
                matches.append({
                    'disease': disease['disease'],
                    'match_score': round(final_score, 2),
                    'match_percentage': round(final_score),
                    'confidence': round(confidence, 2),
                    'score_interpretation': 'heuristic symptom similarity; not a diagnostic probability',
                    'matched_symptoms': matched_symptoms,
                    'matched_dataset_symptoms': matched_dataset_symptoms,
                    'negative_evidence': negative_evidence,
                    'severity': disease.get('severity', 'unknown'),
                    'category': disease.get('category', 'unknown'),
                    'medicine': None,
                    'advice': None,
                    'prevention_tips': None,
                    'specialist': None,
                    'symptoms': disease.get('symptoms', []),
                    'causes': None,
                    'risk_factors': None,
                    'prevention': None,
                    'treatment': None,
                    'when_to_seek_care': None,
                    'source_review_status': disease.get('review_status', 'unverified'),
                })
        
        return _unique_ranked(matches, 10)
    
    def vector_match(self, user_symptoms, negative_symptoms=None):
        if not self.disease_vectors:
            return []
        negative_symptoms = negative_symptoms or []
        normalized_user_symptoms = list(dict.fromkeys(
            _normalize_symptom(symptom) for symptom in user_symptoms
            if isinstance(symptom, str) and symptom.strip()
        ))
        normalized_user_set = set(normalized_user_symptoms)
        negative_display = {}
        for symptom in negative_symptoms:
            if isinstance(symptom, str) and symptom.strip():
                negative_display.setdefault(_normalize_symptom(symptom), symptom)
        
        similarities = []
        for disease_idx, disease in enumerate(self.diseases):
            display_symptoms = self._disease_display_symptoms[disease_idx]
            disease_symptoms = self._disease_symptom_sets[disease_idx]
            if not disease_symptoms:
                continue
            matched = [s for s in normalized_user_symptoms if s in disease_symptoms]
            if matched:
                query_coverage = len(matched) / max(1, len(normalized_user_set))
                disease_coverage = len(set(matched)) / len(disease_symptoms)
                similarity = 0.65 * query_coverage + 0.35 * disease_coverage
                similarity, negative_evidence = _negative_adjustment(
                    similarity, disease_symptoms, negative_display
                )
                similarities.append({
                    'disease': disease['disease'],
                    'match_score': round(similarity * 100, 2),
                    'match_percentage': round(similarity * 100),
                    'confidence': round(similarity * 100, 2),
                    'matched_symptoms': list(dict.fromkeys(matched)),
                    'matched_dataset_symptoms': [display_symptoms[s] for s in matched],
                    'negative_evidence': negative_evidence,
                    'score_interpretation': 'heuristic symptom overlap; not a diagnostic probability',
                    'severity': disease.get('severity', 'unknown'),
                    'category': disease.get('category', 'unknown'),
                    'medicine': None,
                    'advice': None,
                    'prevention_tips': None,
                    'specialist': None,
                    'symptoms': disease.get('symptoms', []),
                    'causes': None,
                    'risk_factors': None,
                    'prevention': None,
                    'treatment': None,
                    'when_to_seek_care': None,
                    'source_review_status': disease.get('review_status', 'unverified'),
                })

        
        return _unique_ranked(similarities, 5)
