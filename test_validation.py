import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validation import validate_student


def test_gpa_validation_uses_five_point_scale():
    data = {"full_name": "Student", "major": "Physics", "gpa": 4.5, "gpa_scale": "5.0"}
    assert validate_student(data) == []


def test_gpa_validation_uses_hundred_point_scale():
    data = {"full_name": "Student", "major": "Physics", "gpa": 88, "gpa_scale": "100"}
    assert validate_student(data) == []


def test_gpa_above_selected_scale_is_rejected():
    data = {"full_name": "Student", "major": "Physics", "gpa": 4.5, "gpa_scale": "4.0"}
    assert any("بين 0 و4" in error for error in validate_student(data))


def test_ielts_score_above_nine_is_rejected():
    data = {"full_name": "Student", "major": "Physics", "gpa": 3.5, "gpa_scale": "4.0", "english_test": "IELTS", "english_score": 10}
    assert any("IELTS" in error and "9" in error for error in validate_student(data))


def test_duolingo_score_uses_its_own_recorded_scale_without_conversion():
    data = {"full_name": "Student", "major": "Physics", "gpa": 3.5, "gpa_scale": "4.0", "english_test": "Duolingo English Test", "english_score": 155}
    assert validate_student(data) == []


def test_nan_gpa_is_rejected():
    data = {"full_name": "Student", "major": "Physics", "gpa": float("nan"), "gpa_scale": "4.0"}
    assert any("صالحاً" in error for error in validate_student(data))
