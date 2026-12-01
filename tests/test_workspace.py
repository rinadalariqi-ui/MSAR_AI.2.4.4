from workspace import build_workspace, restore_workspace


def test_workspace_round_trip_sanitizes_and_preserves_valid_state():
    payload = build_workspace(
        profile={"full_name": "Student", "major": "Computer Science", "gpa": 3.5, "gpa_scale": "4.0"},
        saved_ids=["A", "A", "UNKNOWN"],
        compare_ids=["A", "B", "C", "D", "E"],
        journey_done={"A:0": True, "A:99": True, "UNKNOWN:1": True, "A:1": "yes"},
        application_status={"A": "In progress", "B": "not-a-status"},
        journey_scholarship_id="A",
        chat=[{"role": "user", "content": "Hello"}, {"role": "system", "content": "ignored"}],
    )
    import json
    restored = restore_workspace(json.dumps(payload).encode(), {"A", "B", "C", "D", "E"})
    assert restored["saved_ids"] == ["A"]
    assert restored["compare_ids"] == ["A", "B", "C", "D"]
    assert restored["journey_done"] == {"A:0": True}
    assert restored["application_status"] == {"A": "In progress"}
    assert restored["chat"] == [{"role": "user", "content": "Hello"}]


def test_workspace_rejects_wrong_format():
    assert restore_workspace(b'{"format":"other","version":1}', {"A"}) is None


def test_workspace_rejects_oversized_backup():
    assert restore_workspace(b" " * 1_000_001, {"A"}) is None


def test_workspace_rejects_invalid_gpa_scale_and_value():
    import json
    payload = build_workspace(
        profile={"full_name": "Student", "major": "Physics", "gpa": 4.8, "gpa_scale": "4.0"},
        saved_ids=[], compare_ids=[], journey_done={}, application_status={},
        journey_scholarship_id=None, chat=[],
    )
    assert restore_workspace(json.dumps(payload).encode(), {"A"}) is None


def test_workspace_rejects_non_finite_gpa():
    import json
    payload = build_workspace(
        profile={"gpa": float("nan")}, saved_ids=[], compare_ids=[], journey_done={},
        application_status={}, journey_scholarship_id=None, chat=[],
    )
    assert restore_workspace(json.dumps(payload).encode(), {"A"}) is None


def test_workspace_limits_language_test_score_without_conversion():
    import json
    payload = build_workspace(
        profile={"english_test": "IELTS", "english_score": 9.5},
        saved_ids=[], compare_ids=[], journey_done={}, application_status={},
        journey_scholarship_id=None, chat=[],
    )
    assert restore_workspace(json.dumps(payload).encode(), {"A"}) is None
