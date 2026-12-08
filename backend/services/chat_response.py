
"""Presentation-ready chat response shaping, independent of HTTP."""

from backend.core.health_metrics import evaluate_health_metric_status


def build_structured_chat_response(
    user_symptoms,
    final_matches,
    user_measurements=None,
    urgent_flags=None,
    insufficient_evidence=False,
):
    measurements_summary = []

    if user_measurements:
        if 'temperature' in user_measurements:
            t_c = user_measurements['temperature']
            t_f = round(t_c * 9 / 5 + 32, 1)

            st_temp = evaluate_health_metric_status('temperature', t_f)

            measurements_summary.append({
                'metric': 'Body Temperature',
                'value': f"{t_c} °C ({t_f} °F)",
                'status': st_temp,
                'type': 'temperature',
                'icon': 'fa-temperature-high',
                'badge_class': (
                    'badge-severity-high'
                    if st_temp in ['High', 'Elevated']
                    else 'badge-severity-mild'
                )
            })

        if 'bp_sys' in user_measurements:
            sys_v = user_measurements['bp_sys']
            dia_v = user_measurements.get('bp_dia', 80)

            st_bp = evaluate_health_metric_status(
                'blood_pressure',
                sys_v,
                dia_v
            )

            measurements_summary.append({
                'metric': 'Blood Pressure',
                'value': f"{int(sys_v)}/{int(dia_v)} mmHg",
                'status': st_bp,
                'type': 'blood_pressure',
                'icon': 'fa-heart-pulse',
                'badge_class': (
                    'badge-severity-high'
                    if 'High' in st_bp
                    else (
                        'badge-severity-moderate'
                        if 'Elevated' in st_bp
                        else 'badge-severity-mild'
                    )
                )
            })

        if 'weight' in user_measurements:
            wt_v = user_measurements['weight']

            measurements_summary.append({
                'metric': 'Body Weight',
                'value': f"{wt_v} kg",
                'status': 'Normal',
                'type': 'weight',
                'icon': 'fa-weight-scale',
                'badge_class': 'badge-match'
            })

    if urgent_flags:
        return {
            'possible_causes': [],
            'why': 'Emergency warning takes priority; this chatbot cannot assess urgent symptoms safely.',
            'emergency_warning': (
                f"URGENT SAFETY ALERT: You reported {', '.join(urgent_flags)}. "
                "Seek emergency medical assessment now. Call your local emergency number "
                "(112 in India). Do not wait for an AI response."
            ),
            'measurements_summary': measurements_summary,
        }

    if not final_matches:
        return {
            'possible_causes': [],
            'why': (
                (
                    "The available information is not enough to rank possible conditions. "
                    "Please share additional symptoms or relevant context. This does not "
                    "rule out a health condition."
                ) if insufficient_evidence else (
                    f"No condition matches found in dataset for reported "
                    f"symptoms: {', '.join(user_symptoms)}. "
                    "This does not rule out a health condition."
                )
            ),
            'what_you_can_do': (
                "Rest, stay hydrated, monitor your health, "
                "and consult a healthcare professional if you feel unwell."
            ),
            'seek_medical_care_if': (
                "Symptoms persist, worsen, or new unexplained symptoms develop."
            ),
            'emergency_warning': (
                "Seek emergency medical care if you experience sudden chest "
                "pain, severe difficulty breathing, loss of consciousness, "
                "or severe bleeding. Call your local emergency number "
                "(112 in India)."
            ),
            'measurements_summary': measurements_summary
        }

    top_3 = final_matches[:3]
    top_match = top_3[0]

    possible_causes = [
        m['disease'] for m in final_matches[:5]
    ]

    symptoms_str = ", ".join(user_symptoms)

    why_text = (
        f"Your reported symptoms ({symptoms_str}) have some overlap "
        f"with symptoms listed for {top_match['disease']} "
        f"({top_match.get('match_percentage', 0)}/100 heuristic overlap score). "
        "This is not a disease probability or medical diagnosis. "
        "The source medical records have not been independently verified."
    )

    if user_measurements:
        m_parts = []

        if 'temperature' in user_measurements:
            m_parts.append(
                f"Temperature: {user_measurements['temperature']} °C"
            )

        if 'bp_sys' in user_measurements:
            bp_s = (
                f"{user_measurements['bp_sys']}/"
                f"{user_measurements.get('bp_dia', 80)}"
            )
            m_parts.append(f"Blood Pressure: {bp_s} mmHg")

        if 'weight' in user_measurements:
            m_parts.append(
                f"Weight: {user_measurements['weight']} kg"
            )

        if m_parts:
            why_text += (
                f" Recorded measurements: {', '.join(m_parts)}."
            )

    care_details = {
        'treatment': (
            "This symptom similarity result cannot establish a diagnosis "
            "or support a condition-specific treatment recommendation. "
            "Consult a qualified healthcare professional for personal advice."
        ),
        'advice': (
            "The disease information in this catalog has not been "
            "independently medically verified."
        ),
        'prevention': (
            "Condition-specific prevention guidance is omitted until it "
            "has been reviewed against reliable medical sources."
        ),
        'specialist': 'Not determined from symptom similarity.',
    }
    what_you_can_do = care_details['treatment']
    seek_care = (
        "Contact a qualified healthcare professional if symptoms persist, "
        "worsen, or concern you."
    )

    emergency = (
        "If you develop sudden chest pain, severe difficulty "
        "breathing, loss of consciousness, or severe bleeding, "
        "seek emergency medical care immediately. "
        "Call your local emergency number (112 in India)."
    )

    return {
        'possible_causes': possible_causes,
        'why': why_text,
        'what_you_can_do': what_you_can_do,
        'what_you_can_do_details': care_details,
        'seek_medical_care_if': seek_care,
        'emergency_warning': emergency,
        'measurements_summary': measurements_summary
    }
