from collections import defaultdict
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Ref = Annotated[str, Field(pattern=r"^[\w][\w ./-]{0,49}$")]


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    kind: Literal["work", "payment", "deduction", "incentive"]
    day: date = Field(strict=False)
    period: Ref
    ref: Ref
    currency: Literal["INR", "USD", "EUR"] = "INR"
    amount: str = Field(pattern=r"^[0-9]{1,8}(\.[0-9]{1,2})?$")
    units: int = Field(default=1, ge=1, le=10000)
    target: int = Field(default=0, ge=0, le=1000000)
    basis: Literal["task", "hour"] = "task"

    @field_validator("day", mode="before")
    @classmethod
    def iso_day(cls, v):
        if not isinstance(v, date) and (
            not isinstance(v, str) or len(v) != 10 or v[4] != "-" or v[7] != "-"
        ):
            raise ValueError("Use YYYY-MM-DD")
        return v

    @field_validator("amount")
    @classmethod
    def normalize(cls, v: str) -> str:
        whole, _, frac = v.partition(".")
        return str(int(whole)) + "." + frac.ljust(2, "0")

    @model_validator(mode="after")
    def valid(self):
        if (
            self.value <= 0
            or self.kind != "work"
            and self.units != 1
            or bool(self.target) != (self.kind == "incentive")
        ):
            raise ValueError("Check amount, work units and incentive target")
        return self

    @property
    def value(self) -> int:
        a, _, b = self.amount.partition(".")
        return (int(a) * 100 + int(b.ljust(2, "0"))) * self.units


def reconcile(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list] = defaultdict(list)
    identities: dict[tuple, dict] = defaultdict(dict)
    for row in sorted(rows, key=lambda r: r["id"]):
        e = Entry(**row["data"])
        ident = (e.currency, e.kind, e.ref.casefold())
        identities[ident][row["id"]] = e
        groups[e.currency, e.period].append((row["id"], e, ident))
    results = []
    for (currency, period), items in sorted(groups.items()):
        totals = {"work": 0, "incentive": 0, "deduction": 0, "payment": 0}
        issues = []
        lines = []
        balances: list[list[int]] = []
        credits: list[list[int]] = []
        seen = set()
        valid = [
            e
            for i, e, k in items
            if len({x.model_dump_json() for x in identities[k].values()}) == 1
            and i == min(identities[k])
        ]
        for i, e, k in sorted(items, key=lambda x: (x[1].day, x[0])):
            reason = "Counted"
            if len({x.model_dump_json() for x in identities[k].values()}) > 1:
                reason = "Conflicting reference"
            elif k in seen:
                reason = "Duplicate"
            elif (
                e.target
                and sum(
                    x.units for x in valid if x.kind == "work" and x.basis == e.basis
                )
                < e.target
            ):
                reason = "Target unmet"
            else:
                totals[e.kind] += e.value
                (credits if e.kind in ("payment", "deduction") else balances).append(
                    [i, e.value]
                )
            if reason in ("Conflicting reference", "Duplicate"):
                issues.append(i)
            seen.add(k)
            lines.append(
                dict(id=i, value=e.value, reason=reason, **e.model_dump(mode="json"))
            )
        allocations = []
        refs = {i: e.ref.casefold() for i, e, _ in items}
        targets = {refs[b[0]]: b for b in balances}
        # Reserve exact matches before distributing pooled receipts.
        for credit in credits:
            dest_row = targets.get(refs[credit[0]])
            if dest_row and dest_row[1]:
                used = min(credit[1], dest_row[1])
                allocations.append(
                    {"source": credit[0], "to": dest_row[0], "value": used}
                )
                credit[1] -= used
                dest_row[1] -= used
        balances = [b for b in balances if b[1]]
        index = 0
        for source, amount in credits:
            while amount and index < len(balances):
                dest, left = balances[index]
                used = min(amount, left)
                allocations.append({"source": source, "to": dest, "value": used})
                amount -= used
                balances[index][1] -= used
                if used == left:
                    index += 1
        expected = totals["work"] + totals["incentive"]
        gap = expected - totals["payment"] - totals["deduction"]
        status = (
            "Review references"
            if issues
            else "Missing evidence"
            if not expected or not credits
            else "Unexplained difference"
            if gap
            else "Matched"
        )
        results.append(
            dict(
                period=period,
                currency=currency,
                expected=expected,
                gap=gap,
                status=status,
                lines=lines,
                allocations=allocations,
                **totals,
            )
        )
    for g in results:
        g["possible"] = [
            h["period"]
            for h in results
            if h["currency"] == g["currency"]
            and g["gap"] > 0
            and h["gap"] == -g["gap"]
            and {x["day"] for x in g["lines"]} & {x["day"] for x in h["lines"]}
        ]
    return results
