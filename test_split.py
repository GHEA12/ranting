import pytest
from split import plan_split, format_xlm, to_stroops

PRESET = [
    {"label": "Freelancer A", "percent": 50, "account_exists": True},
    {"label": "Freelancer B", "percent": 30, "account_exists": True},
    {"label": "Freelancer C", "percent": 20, "account_exists": False},
]


def test_preset_spike_100_xlm():
    plan = plan_split(100, PRESET)
    assert [o["amount_xlm"] for o in plan["operations"]] == ["50", "30", "20"]
    assert [o["op"] for o in plan["operations"]] == [
        "payment", "payment", "create_account"]
    assert plan["atomic"] is True


def test_total_never_leaks_a_stroop():
    plan = plan_split("10.0000001", [
        {"label": "A", "percent": "33.33"},
        {"label": "B", "percent": "33.33"},
        {"label": "C", "percent": "33.34"},
    ])
    assert sum(o["stroops"] for o in plan["operations"]) == to_stroops("10.0000001")


def test_percent_must_sum_100():
    with pytest.raises(ValueError):
        plan_split(100, [{"label": "A", "percent": 60}])


def test_new_account_below_minimum_rejected():
    with pytest.raises(ValueError):
        plan_split(2, [
            {"label": "A", "percent": 90},
            {"label": "Baru", "percent": 10, "account_exists": False},
        ])


def test_format_roundtrip():
    assert format_xlm(to_stroops("12.3400000")) == "12.34"
    assert format_xlm(1) == "0.0000001"
