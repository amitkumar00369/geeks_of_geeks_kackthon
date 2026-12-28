import React from "react";
import { Link } from "react-router-dom";
import { money, type Case } from "./api";
import type { Props } from "./main";
export function Follow({ s, run }: Props) {
  return (
    <>
      <h1>Reports & cases</h1>
      <article>
        <h2>Settlement statement</h2>
        <p>Includes all reviewed settlements. Keep downloaded files private.</p>
        <a className="btn" href="/api/report/pdf">
          PDF report
        </a>{" "}
        <a className="btn" href="/api/report/csv">
          CSV export
        </a>
      </article>
      {s.groups
        .filter((g) => g.status !== "Matched")
        .map((g) => (
          <article key={g.period + g.currency}>
            <h2>
              {g.period} · {money(g.gap, g.currency)}
            </h2>
            <p>Draft only · Review before sharing</p>
            <textarea
              readOnly
              rows={4}
              value={
                s.profile.language === "Hindi"
                  ? "नमस्ते, क्या आप " +
                    g.period +
                    " का भुगतान विवरण साझा कर सकते हैं? मेरे रिकॉर्ड में " +
                    money(g.gap, g.currency) +
                    " का अंतर है। कृपया कटौतियों और भुगतान की पुष्टि करें। धन्यवाद।"
                  : "Hello, could you share the payment breakdown for " +
                    g.period +
                    "? My records show a difference of " +
                    money(g.gap, g.currency) +
                    ". Please confirm payments and adjustments. Thank you."
              }
            />
            {!s.cases.some(
              (c) => c.period === g.period && c.currency === g.currency,
            ) && (
              <button
                onClick={() =>
                  run("cases", {
                    period: g.period,
                    currency: g.currency,
                    status: "pending",
                    note: g.status + " " + money(g.gap, g.currency),
                  })
                }
              >
                Open case
              </button>
            )}
          </article>
        ))}
      {!s.cases.length && (
        <p>No cases yet. Reviewed differences can be tracked here.</p>
      )}
      {s.cases.map((c) => (
        <History key={c.id} {...{ s, run, c }} />
      ))}
    </>
  );
}
function History({ c, s, run }: Props & { c: Case }) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        const form = e.currentTarget;
        run(
          "cases?id=" + c.id,
          {
            period: c.period,
            currency: c.currency,
            ...Object.fromEntries(new FormData(form)),
          },
          () => form.reset(),
        );
      }}
    >
      <h2>
        {c.period} · Case #{c.id}
      </h2>
      {c.history.map((x) => (
        <p key={x.at}>
          {new Date(x.at).toLocaleString("en-IN", { timeZone: s.profile.zone })}{" "}
          · {x.status} · {x.note}{" "}
          {x.doc > 0 &&
            (s.docs.some((d) => d.id === x.doc) ? (
              <Link to={"/evidence?doc=" + x.doc}>View document #{x.doc}</Link>
            ) : (
              "Source removed"
            ))}
        </p>
      ))}
      <label>
        Next status
        <select name="status">
          {["reviewed", "resolved", "closed", "pending"].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </label>
      <label>
        Supporting evidence
        <select name="doc">
          <option value="0">None</option>
          {s.docs.map((d) => (
            <option key={d.id} value={d.id}>
              {d.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Follow-up note
        <input required name="note" maxLength={500} />
      </label>
      <button>Record update</button>
    </form>
  );
}
