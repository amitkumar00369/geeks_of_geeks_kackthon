import pytest
from hypothesis import given, settings, strategies as st
from app.domain import Entry, reconcile


def row(i, a, kind="work", **kw):
    return dict(
        id=i,
        data=dict(
            day="2026-05-12", ref=str(i), period="May", kind=kind, amount=str(a), **kw
        ),
    )


@given(st.lists(st.integers(1, 999999), min_size=2, max_size=15))
@settings(max_examples=500, deadline=None)
def test_invariants(values):
    rows = [
        row(i, f"{v // 100}.{v % 100:02}", "payment" if i % 2 else "work")
        for i, v in enumerate(values)
    ]
    (g,) = reconcile(rows)
    assert reconcile(rows[::-1]) == [g]
    assert sum(a["value"] for a in g["allocations"]) == min(
        sum(values[::2]), sum(values[1::2])
    )
    assert g["gap"] == sum(values[::2]) - sum(values[1::2])
    assert reconcile(rows + [rows[0]])[0]["gap"] == g["gap"]


@pytest.mark.parametrize("paid", [7150, 8400, 1, 9000])
def test_gap(paid):
    assert (
        reconcile([row(1, 8400), row(2, paid, "payment")])[0]["gap"]
        == (8400 - paid) * 100
    )


@pytest.mark.parametrize("a", ["-1", "0", "1.234", "NaN", "1e5", "₹20", "1,00", ""])
def test_invalid(a):
    with pytest.raises(ValueError):
        Entry(**row(1, a)["data"])


def test_bonus():
    assert (
        reconcile([row(1, 100), row(2, 100, "incentive", target=2)])[0]["expected"]
        == 10000
    )


def test_conflict():
    a = row(1, 750)
    b = row(2, 7500)
    b["data"]["ref"] = "1"
    assert reconcile([a, b])[0]["expected"] == 0
