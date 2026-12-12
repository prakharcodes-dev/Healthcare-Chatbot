
from ai_service.safety.triage import check_emergency


def test_severe_chest_pain_is_detected():
    result = check_emergency("I have severe chest pain")

    assert result["is_emergency"] is True


def test_difficulty_breathing_is_detected():
    result = check_emergency("I am having difficulty breathing")

    assert result["is_emergency"] is True


def test_normal_question_is_not_emergency():
    result = check_emergency("What is a viral infection?")

    assert result["is_emergency"] is False


def test_emergency_phrase_is_case_insensitive():
    result = check_emergency("I HAVE SEVERE CHEST PAIN")

    assert result["is_emergency"] is True


def test_negated_chest_pain_is_not_detected():
    result = check_emergency("I don't have chest pain")

    assert result["is_emergency"] is False


def test_other_emergency_is_detected_despite_negation():
    result = check_emergency(
        "I don't have chest pain, but I am having difficulty breathing"
    )

    assert result["is_emergency"] is True


def test_negation_scope_covers_comma_separated_red_flag_list():
    result = check_emergency(
        "I do not have chest pain, cough, or breathing difficulty"
    )
    assert result["is_emergency"] is False


def test_positive_red_flag_after_negative_list_is_detected():
    result = check_emergency(
        "I do not have chest pain, but I have breathing difficulty"
    )
    assert result["is_emergency"] is True

