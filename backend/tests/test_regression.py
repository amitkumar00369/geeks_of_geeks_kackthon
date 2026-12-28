import pytest
from app.domain import Entry, reconcile


def data(i, ref, kind="work", amount="100", day="2026-01-01"):
    return dict(id=i, data=dict(day=day, period="P", ref=ref, kind=kind, amount=amount))


def test_exact_ref_before_chronology():
    (g,) = reconcile([data(1, "A"), data(2, "B"), data(3, "B", "payment")])
    assert g["allocations"] == [dict(source=3, to=2, value=10000)]


def test_equivalent_money():
    (g,) = reconcile([data(1, "A"), data(2, "A", amount="100.00")])
    assert g["expected"] == 10000


def test_epoch_not_calendar_day():
    with pytest.raises(ValueError):
        Entry(**data(1, "A", day="0")["data"])


def test_csv_duplicate_headers():
    from app.ingest import extract
    from fastapi import HTTPException

    with pytest.raises(HTTPException):
        extract(
            "x.csv", b"day,period,ref,kind,amount,amount\n2026-01-01,P,A,work,100,900"
        )
