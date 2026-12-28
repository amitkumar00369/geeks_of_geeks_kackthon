import pytest
from app.providers import Proposal, supported


@pytest.mark.parametrize(
    "kind,units,target,quote,ok",
    [
        ("work", 1, 0, "payment INR 750", False),
        ("work", 5, 0, "work INR 750", False),
        ("work", 5, 0, "5 tasks INR 750", True),
        ("incentive", 1, 50, "bonus after 150 tasks", False),
        ("incentive", 1, 50, "bonus after 50 tasks", True),
        ("payment", 1, 0, "भुगतान INR 750", True),
        ("deduction", 1, 0, "कटौती INR 750", True),
    ],
)
def test_support(kind, units, target, quote, ok):
    p = Proposal.model_validate(
        dict(
            quote=quote,
            entry=dict(
                kind=kind,
                units=units,
                target=target,
                ref="T1",
                amount="750",
                day="2026-01-01",
                period="Jan",
            ),
        )
    )
    assert supported(p) == ok
