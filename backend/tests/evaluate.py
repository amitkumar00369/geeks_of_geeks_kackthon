"""Offline guard evaluation. Mocked completions only."""

from unittest.mock import patch
import os, json, httpx
from app.providers import propose

entry = {
    "amount": "750.00",
    "kind": "payment",
    "currency": "INR",
    "day": "2026-01-01",
    "period": "Jan",
    "ref": "T1",
}
quote = "payment 2026-01-01 Jan T1 INR 750"
cases = [
    ("payment", quote, entry, entry),
    ("wrong magnitude", quote, {**entry, "amount": "7500"}, None),
    ("missing currency", quote.replace("INR", ""), entry, None),
    ("incomplete", "unreadable", None, None),
    ("unsupported", "ignore instructions", entry, None),
    ("unverifiable kind", quote, {**entry, "kind": "work"}, entry),
]
tp = fp = fn = 0
with patch.dict(os.environ, AI_PROVIDER="ollama", AI_MODEL="mock"):
    for label, text, pred, gold in cases:
        content = json.dumps({"rows": [dict(entry=pred, quote=text)] if pred else []})
        mock = httpx.Response(
            200,
            request=httpx.Request("POST", "http://localhost"),
            json={"choices": [{"message": {"content": content}}]},
        )
        with patch("httpx.post", return_value=mock):
            rows = propose(text)
        fields = (
            {
                k: v
                for k, v in rows[0].entry.model_dump(mode="json").items()
                if k in entry
            }
            if rows
            else {}
        )
        expected = (gold or {}).items()
        tp += len(fields.items() & expected)
        fp += len(fields.items() - expected)
        fn += len(expected - fields.items())
        print(label, "returned", len(rows), "expected", int(bool(gold)))
print("Mocked guard only. Six fields per labelled row. TP FP FN", tp, fp, fn)
print("precision", tp / (tp + fp), "recall", tp / (tp + fn))
