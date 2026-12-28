import csv
import io
import textwrap
from decimal import Decimal

import pymupdf


def render(groups, sources, fmt, demo):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Settlement",
            "Currency",
            "Expected",
            "Received",
            "Deductions",
            "Difference",
            "Status",
            "Date",
            "Reference",
            "Kind",
            "Value",
            "Decision",
            "Source",
            "Units",
            "Rate",
            "Target",
            "Dataset",
        ]
    )
    lines = [
        "KaamKaHisaab   /   Payment statement",
        "Synthetic demo" if demo else "Worker-reviewed records",
        "Differences may require additional evidence.",
    ]

    def amt(v):
        return f"{Decimal(v) / 100:.2f}"

    for g in groups:
        totals = [amt(g[k]) for k in ("expected", "payment", "deduction", "gap")]
        lines.extend(
            [
                "",
                f"{g['period']}   {g['currency']}   {g['status']}",
                "Expected {} - received {} - deductions {} = {}".format(*totals),
            ]
        )
        for i, l in enumerate(g["lines"]):
            source = sources[l["id"]]
            writer.writerow(
                [
                    g["period"],
                    g["currency"],
                    *(totals if not i else [""] * 4),
                    g["status"],
                    l["day"],
                    l["ref"],
                    l["kind"],
                    amt(l["value"]),
                    l["reason"],
                    source,
                    l["units"],
                    l["amount"],
                    l["target"],
                    "Synthetic" if demo else "Reviewed",
                ]
            )
            lines.extend(
                textwrap.wrap(
                    f"{l['day']}  #{l['id']} {l['ref']} {l['kind']} {l['units']} x {l['amount']} = {amt(l['value'])}  {l['reason']}  {source}",
                    82,
                )
            )
    if fmt == "csv":
        return buf.getvalue().encode("utf-8-sig")
    with pymupdf.open() as pdf:
        for i in range(0, len(lines), 44):
            page = pdf.new_page()
            page.insert_text(
                (36, 40),
                f"SETTLEMENT LEDGER     /     {1 + i // 44}",
                color=(0, 0.4, 0.3),
            )
            for j, t in enumerate(lines[i : i + 44]):
                page.insert_text((36, 74 + j * 16), t, fontsize=10)
        return pdf.tobytes()
