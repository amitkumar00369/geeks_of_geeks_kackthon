from app.domain import Entry, reconcile
from app.ingest import extract
from fastapi import HTTPException
import pytest


def fact(i, kind="work", **changes):
    data = dict(day="2024-02-29", kind=kind, ref=f"T{i}", period="June", amount="25")
    data.update(changes)
    return dict(id=i, data=data)


@pytest.mark.parametrize(
    "field,bad",
    [
        ("amount", "100000000"),
        ("amount", "1."),
        ("amount", "1 00"),
        ("amount", "12/2"),
        ("amount", "+1"),
        ("units", "0"),
        ("units", "10001"),
        ("units", 1.5),
        ("units", -1),
        ("currency", "inr"),
        ("currency", "₹"),
        ("currency", "JPY"),
        ("basis", "project"),
        ("kind", "refund"),
        ("kind", "debit"),
        ("target", 5),
        ("target", -5),
        ("day", "2025-02-29"),
        ("day", "2026-04-31"),
        ("day", "05/04/2026"),
        ("day", "2026-13-01"),
        ("day", "20260101"),
        ("ref", ""),
        ("ref", "=cmd()"),
        ("ref", "@worker"),
        ("ref", "<script>"),
        ("ref", "X" * 51),
        ("period", " "),
        ("period", "-7"),
        ("period", "a\nb"),
        ("period", "\x00"),
        ("extra", "ignore"),
    ],
)
def test_invalid(field, bad):
    data = fact(1)["data"]
    data[field] = bad
    with pytest.raises(ValueError):
        Entry(**data)


@pytest.mark.parametrize(
    "a,paise",
    [
        ("0.01", 1),
        ("0.1", 10),
        ("1.90", 190),
        ("0001.09", 109),
        ("99999999.99", 9999999999),
    ],
)
def test_exact(a, paise):
    assert Entry(**fact(1, amount=a)["data"]).value == paise


@pytest.mark.parametrize("kind", ["payment", "deduction", "incentive"])
def test_no_multiplier(kind):
    with pytest.raises(ValueError):
        Entry(**fact(1, kind, units=10, target=int(kind == "incentive"))["data"])


@pytest.mark.parametrize("currency", ["USD", "EUR"])
def test_currency(currency):
    groups = reconcile([fact(1), fact(2, "payment", currency=currency)])
    assert len(groups) == 2 and all(not g["possible"] for g in groups)


@pytest.mark.parametrize(
    "units,basis,earned",
    [(4, "hour", 0), (5, "hour", 2500), (6, "hour", 2500), (6, "task", 0)],
)
def test_threshold(units, basis, earned):
    (g,) = reconcile(
        [
            fact(1, units=units, basis=basis),
            fact(2, "incentive", target=5, basis="hour"),
        ]
    )
    assert g["incentive"] == earned


def test_disputed_bonus():
    (g,) = reconcile(
        [
            fact(1),
            fact(2, "incentive", target=1),
            fact(3, "incentive", ref="T2", target=2),
        ]
    )
    assert g["status"] == "Review references" and not g["incentive"]


def test_date_hint_only():
    g, h = reconcile([fact(1), fact(2, "payment", period="Other")])
    assert g["possible"] == ["Other"] and h["gap"] == -2500


def test_separate_period():
    g, h = reconcile([fact(1), fact(2, "payment", period="Other", day="2025-01-01")])
    assert not g["possible"] and not h["allocations"]


def test_deductions():
    (g,) = reconcile(
        [fact(1), fact(2, "payment", amount="20"), fact(3, "deduction", amount="5")]
    )
    assert g["status"] == "Matched" and len(g["allocations"]) == 2


def test_split():
    (g,) = reconcile([fact(1, units=2), fact(2, "payment"), fact(3, "payment")])
    assert g["gap"] == 0 and len(g["allocations"]) == 2


def test_combined():
    (g,) = reconcile([fact(1), fact(2), fact(3, "payment", amount="50")])
    assert g["gap"] == 0 and len(g["allocations"]) == 2


def test_empty():
    assert reconcile([]) == []


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"\xff",
        b"x,y\n1,2",
        b"day,period,ref,kind,amount",
        b"day,period,ref,kind,amount\n2026-01-01,A,T1,work,5,4",
        b"\x00",
    ],
)
def test_malformed_csv(raw):
    with pytest.raises(HTTPException):
        extract("jobs.csv", raw)


def test_pdf_text():
    import pymupdf

    with pymupdf.open() as pdf:
        pdf.new_page().insert_text((25, 25), "INR 750")
        _, snippet, rows = extract("proof.pdf", pdf.tobytes())
    assert "Page 1" in snippet and "750" in snippet and not rows


def test_pages_limit():
    import pymupdf

    with pymupdf.open() as pdf:
        for _ in range(6):
            pdf.new_page()
        with pytest.raises(HTTPException):
            extract("proof.pdf", pdf.tobytes())
