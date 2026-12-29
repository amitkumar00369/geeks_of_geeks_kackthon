import { Follow } from "./Follow";
import { z } from "zod";
import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
  useNavigate,
  Link,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import { useForm } from "react-hook-form";

import {
  LayoutDashboard,
  Files,
  Scale,
  Settings,
  LogOut,
  ArrowUpRight,
  Plus,
  Check,
  Upload,
  ArrowRight,
} from "lucide-react";
import { api, money, type State, type Fact, type Data } from "./api";
import "./style.css";
const client = new QueryClient();
type Run = (
  path: string,
  body: unknown,
  after?: (id: number) => void,
  method?: string,
) => void;
export type Props = { s: State; run: Run };
function Brand() {
  return (
    <strong className="flex items-center gap-2 text-xl tracking-tight">
      <img width="36" alt="" src="/mark.svg" />
      KaamKaHisaab
    </strong>
  );
}
function Welcome({ run }: { run: Run }) {
  const [mode, set] = useState("login");
  const { register, handleSubmit } = useForm<{
    name: string;
    password: string;
  }>();
  return (
    <main className="welcome">
      <section>
        <Brand />
        <h1>
          Every hour.
          <br />
          Every task.
          <br />
          <em>Every rupee</em>
          <br />
          accounted for.
        </h1>
        <p>
          Check your work against your payments. Keep the proof for every
          difference.
        </p>
        <button onClick={() => run("demo", {})}>
          Explore synthetic demo <ArrowRight />
        </button>
      </section>
      <form onSubmit={handleSubmit((d) => run(mode, d))}>
        <h2>{mode === "login" ? "Welcome back" : "Create your ledger"}</h2>
        <label>
          Username
          <input
            required
            pattern="[a-zA-Z0-9._\-]{3,50}"
            {...register("name")}
          />
        </label>
        <label>
          Password · 10+ characters
          <input
            required
            minLength={10}
            type="password"
            {...register("password")}
          />
        </label>
        <button>{mode === "login" ? "Sign in" : "Register"}</button>
        <button
          type="button"
          className="light"
          onClick={() => set(mode === "login" ? "register" : "login")}
        >
          {mode === "login" ? "Create account" : "Back to sign in"}
        </button>
      </form>
    </main>
  );
}
function Profile({ s, run }: Props) {
  const nav = useNavigate();
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        run("profile", Object.fromEntries(new FormData(e.currentTarget)), () =>
          nav("/"),
        );
      }}
    >
      <h2>Your work preferences</h2>
      {Object.entries({
        role: ["Delivery", "Gig", "Freelance", "Daily wage", "Contract"],
        language: ["English", "Hindi"],
        currency: ["INR", "USD", "EUR"],
      }).map(([k, opts]) => (
        <label key={k}>
          {k === "language" ? "Draft language" : k}
          <select name={k} defaultValue={s.profile[k]}>
            {opts.map((o) => (
              <option key={o}>{o}</option>
            ))}
          </select>
        </label>
      ))}
      <label>
        Time zone
        <input name="zone" defaultValue={s.profile.zone || "Asia/Kolkata"} />
      </label>
      <button>Save preferences</button>
    </form>
  );
}
function Editor({
  s,
  run,
  f,
  doc,
  done,
}: Props & { f?: Fact; doc: number; done: (id: number) => void }) {
  const [kind, set] = useState(f?.data.kind || "work");
  const d = f?.data;
  return (
    <form
      onSubmit={(ev) => {
        ev.preventDefault();
        const values = Object.fromEntries(new FormData(ev.currentTarget));
        const status =
          ((ev.nativeEvent as SubmitEvent).submitter as HTMLButtonElement)
            ?.value || "accepted";
        run(
          f ? "facts/" + f.id + "?status=" + status : "facts?doc=" + doc,
          values,
          f ? undefined : done,
        );
      }}
    >
      <h3>
        {f ? "#" + f.id + " · " + f.source + " · " + f.status : "Add a record"}
      </h3>
      <div className="grid grid-cols-1 min-[460px]:grid-cols-2 gap-3">
        {Object.entries({
          kind: ["work", "payment", "deduction", "incentive"],
          currency: ["INR", "USD", "EUR"],
        }).map(([k, opts]) => (
          <label key={k}>
            {k}
            <select
              name={k}
              defaultValue={
                k === "kind" ? kind : d?.currency || s.profile.currency || "INR"
              }
              onChange={(e) => {
                if (k === "kind") set(e.target.value);
              }}
            >
              {opts.map((o) => (
                <option key={o}>{o}</option>
              ))}
            </select>
          </label>
        ))}
        {(
          [
            "day",
            "period",
            "ref",
            "amount",
            ...(kind === "work"
              ? ["units"]
              : kind === "incentive"
                ? ["target"]
                : []),
          ] as (keyof Data)[]
        ).map((k) => (
          <label key={k}>
            {
              {
                day: "Date",
                period: "Settlement group",
                ref: "Unique reference",
                amount: kind === "work" ? "Rate per unit" : "Amount",
                units: "Units",
                target: "Required units",
                currency: "",
                kind: "",
                basis: "",
              }[k]
            }
            <input
              name={k}
              inputMode={k === "amount" ? "decimal" : undefined}
              required
              type={
                k === "day"
                  ? "date"
                  : ["units", "target"].includes(k)
                    ? "number"
                    : "text"
              }
              min="1"
              pattern={
                k === "amount" ? "[0-9]{1,8}([.][0-9]{1,2})?" : undefined
              }
              defaultValue={d?.[k] ?? (k === "units" ? 1 : "")}
            />
          </label>
        ))}
        {["work", "incentive"].includes(kind) && (
          <label>
            Unit
            <select name="basis" defaultValue={d?.basis}>
              <option>task</option>
              <option>hour</option>
            </select>
          </label>
        )}
      </div>
      <p>Use the same settlement group for related work and receipts.</p>
      <button value="accepted">
        <Check />
        {f ? "Accept values" : "Save for review"}
      </button>
      {f && (
        <button className="light" value="rejected">
          Reject
        </button>
      )}
      {!!f?.history.length && (
        <details>
          <summary>Previous values</summary>
          <pre>{JSON.stringify(f.history, null, 2)}</pre>
        </details>
      )}
    </form>
  );
}
function Evidence({ s, run }: Props) {
  const [id, choose] = useState(
    Number(new URLSearchParams(location.search).get("doc")) ||
      s.docs[0]?.id ||
      0,
  );
  const d = s.docs.find((x) => x.id === id);
  const src = "/api/documents/" + id;
  return (
    <>
      <h1>Evidence</h1>
      <div className="split evidence-layout">
        <section>
          <article>
            <label>
              <div className="flex flex-col items-center cursor-pointer justify-center gap-4 border-[#888] my-6 border border-dashed p-5 rounded-xl">
              <Upload />
               Upload a slip or statement
              </div>
              <input
                type="file"
                accept=".csv,.pdf,.png,.jpg,.jpeg"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) {
                    if (!z.file().max(5242880).safeParse(file).success) {
                      alert("Choose a file under 5 MB");
                      return;
                    }
                    const fd = new FormData();
                    fd.append("file", file);
                    run("documents", fd, choose);
                    e.target.value = "";
                  }
                }}
                hidden
              />
            </label>
            <p>
              PNG, JPEG, PDF or CSV · 5 MB ·{" "}
              <a href="/example.csv" download>
                CSV example
              </a>
            </p>
            <select
              aria-label="Source"
              value={id}
              onChange={(e) => choose(+e.target.value)}
            >
              <option value="0">New manual record</option>
              {s.docs.map((x) => (
                <option key={x.id} value={x.id}>
                  {x.name}
                </option>
              ))}
            </select>
            {d && (
              <>
                {d.mime.startsWith("image") && (
                  <img alt="Original slip" src={src} />
                )}
                {!s.demo && s.provider !== "off" && d.excerpt && (
                  <details>
                    <summary>Suggest records with {s.provider}</summary>
                    <p>
                      Review this excerpt for sensitive details. Select only
                      lines you wish to share.
                    </p>
                    <pre>{d.excerpt}</pre>
                    <button
                      onClick={() => {
                        const excerpt =
                          window.getSelection()?.toString() || d.excerpt;
                        if (
                          confirm(
                            "Send this text to " + s.provider + "?\n" + excerpt,
                          )
                        )
                          run("propose/" + id, {
                            approved: true,
                            mode: s.provider,
                            excerpt,
                          });
                      }}
                    >
                      Review and send excerpt
                    </button>
                  </details>
                )}
                <pre>
                  {d.snippet || "No readable text. Enter values manually."}
                </pre>
                <a href={src} download={d.name}>
                  Download original
                </a>{" "}
                <button
                  className="light"
                  onClick={() =>
                    confirm(
                      "Delete this original, its records and corrections?",
                    ) && run("documents/" + id, {}, () => choose(0), "DELETE")
                  }
                >
                  Delete
                </button>
              </>
            )}
          </article>
        </section>
        <section>
          <p>
            Check each value against the original. Only accepted records count.
          </p>
          {s.facts
            .filter((f) => f.doc === id)
            .map((f) => (
              <Editor
                key={f.id + ":" + f.history.length}
                {...{ f, s, run, doc: id, done: choose }}
              />
            ))}
          <details open={!id || !s.facts.some((f) => f.doc === id)}>
            <summary>Add record manually</summary>
            <Editor key={id} {...{ s, run, doc: id, done: choose }} />
          </details>
        </section>
      </div>
    </>
  );
}
function Ledger({ s, full = false }: { s: State; full?: boolean }) {
  const currencies = Array.from(
    new Set([s.profile.currency || "INR", ...s.groups.map((g) => g.currency)]),
  );
  const pending = s.facts.filter((f) => f.status === "pending");
  return (
    <>
      <header>
        <div>
          <small>
            {s.profile.role && `${s.profile.role} · `}{s.demo ? "Sample worker" : s.name}
          </small>
          <h1>{full ? "Reconciliation" : "Earnings overview"}</h1>
        </div>
        <Link className="btn" to="/evidence">
          <Plus />
          Add evidence
        </Link>
      </header>
      {!!pending.length && (
        <Link className="notice" to={"/evidence?doc=" + pending[0].doc}>
          {pending.length} pending verification · Review evidence{" "}
          <ArrowUpRight />
        </Link>
      )}
      {!s.groups.length && (
        <article>
          Upload your first receipt or enter work manually. Accept the values to
          see totals here.
        </article>
      )}
      {currencies.map((c) => {
        const gs = s.groups.filter((g) => g.currency === c);
        if (!gs.length) return null;
        const max = Math.max(1, ...gs.flatMap((g) => [g.expected, g.payment]));
        return (
          <section key={c}>
            <div className="metrics">
              {(["expected", "payment", "deduction", "gap"] as const).map(
                (k, i) => (
                  <div key={k}>
                    {["Expected", "Received", "Deductions", "Difference"][i]}
                    <b>
                      {money(
                        gs.reduce((v, g) => v + g[k], 0),
                        c,
                      )}
                    </b>
                  </div>
                ),
              )}
            </div>
            {!full && (
              <div className="split">
                <article>
                  <h2>Payment timeline</h2>
                  <p>
                    ● Expected　
                    <span className="text-teal-700">● Received</span>
                  </p>
                  {[...gs]
                    .sort((a, b) =>
                      a.lines[0].day.localeCompare(b.lines[0].day),
                    )
                    .map((g) => (
                      <div className="my-5" key={g.period}>
                        {g.period} · {g.lines[0].day}
                        <b className="float-right">{money(g.payment, c)}</b>
                        <i style={{ width: (g.expected / max) * 100 + "%" }} />
                        <i style={{ width: (g.payment / max) * 100 + "%" }} />
                      </div>
                    ))}
                </article>
                <article>
                  <h2>Recent evidence</h2>
                  {s.docs.slice(0, 5).map((d) => (
                    <Link
                      key={d.id}
                      className="row"
                      to={"/evidence?doc=" + d.id}
                    >
                      <Files />
                      {d.name}
                      <ArrowUpRight />
                    </Link>
                  ))}
                </article>
              </div>
            )}
            <h2>{full ? "All settlements" : "Needs attention"}</h2>
            {gs.every((g) => g.status === "Matched") && !full && (
              <p>All reviewed settlements match.</p>
            )}
            {gs
              .filter((g) => full || g.status !== "Matched")
              .map((g) => (
                <details key={g.period} open={full}>
                  <summary>
                    {g.period} · {g.status} <b>{money(g.gap, c)}</b>
                  </summary>
                  <p>
                    Expected {money(g.expected, c)} − received{" "}
                    {money(g.payment, c)} − deductions {money(g.deduction, c)}
                  </p>
                  {!!g.possible.length && (
                    <p>
                      Same day and amount in {g.possible.join(", ")}. Check
                      groups before combining.
                    </p>
                  )}
                  {g.lines.map((l) => (
                    <Link
                      key={l.id}
                      className="row"
                      to={
                        "/evidence?doc=" +
                        s.facts.find((f) => f.id === l.id)?.doc
                      }
                    >
                      #{l.id} {l.ref} · {l.kind} · {l.reason}{" "}
                      <b>{money(l.value, c)}</b>
                    </Link>
                  ))}
                  {g.allocations.map((a) => (
                    <p key={a.source + "-" + a.to}>
                      #{a.source} → #{a.to} · {money(a.value, c)}
                    </p>
                  ))}
                </details>
              ))}
          </section>
        );
      })}
    </>
  );
}
function App() {
  const nav = useNavigate();
  const [msg, tell] = useState("");
  const [busy, wait] = useState(false);
  const q = useQuery({
    queryKey: ["workspace"],
    queryFn: async () => (await api("workspace")) as State,
    retry: false,
    refetchOnWindowFocus: false,
  });
  const run: Run = async (path, body, after, method) => {
    wait(true);
    tell("");
    try {
      const r = await api(path, body, method);
      if (path === "register") nav("/settings", { replace: true });
      if (path === "logout" || path === "demo") {
        client.removeQueries({ queryKey: ["workspace"], type: "inactive" });
        nav("/");
      }
      await q.refetch();
      after?.(r as number);
      tell("Saved");
    } catch (e) {
      tell(e instanceof Error ? e.message : "Please retry");
    } finally {
      wait(false);
    }
  };
  const s = q.data;
  return (
    <>
      {(busy || msg) && (
        <button role="status" className="toast" onClick={() => tell("")}>
          {busy ? "Working…" : msg + " ×"}
        </button>
      )}
      {q.isLoading ? (
        <p>Loading ledger…</p>
      ) : q.isError && q.error.message !== "signed out" ? (
        <button onClick={() => q.refetch()}>Connection failed · Retry</button>
      ) : !s || q.isError ? (
        <Welcome run={run} />
      ) : (
        <div className="layout">
          <aside>
            <Brand />
            <nav aria-label="Main">
              {(
                [
                  ["/", "Overview", LayoutDashboard],
                  ["/evidence", "Evidence", Files],
                  ["/ledger", "Reconcile", Scale],
                  ["/reports", "Reports", Files],
                  ["/settings", "Settings", Settings],
                ] as const
              ).map(([p, l, I]) => (
                <NavLink end key={p} to={p}>
                  <I />
                  {l}
                </NavLink>
              ))}
            </nav>
            <button className="light" onClick={() => run("logout", {})}>
              <LogOut />
              Sign out
            </button>
          </aside>
          <main>
            {s.demo && (
              <div className="demo">
                Synthetic demo · Use sample files only{" "}
                <button
                  className="light"
                  onClick={() =>
                    confirm("Start a fresh demo?") && run("demo", {})
                  }
                >
                  Reset demo
                </button>
              </div>
            )}
            <Routes>
              <Route path="/reports" element={<Follow {...{ s, run }} />} />
              <Route path="/evidence" element={<Evidence {...{ s, run }} />} />
              <Route path="/settings" element={<Profile {...{ s, run }} />} />
              <Route path="/ledger" element={<Ledger s={s} full />} />
              <Route path="*" element={<Ledger s={s} />} />
            </Routes>
          </main>
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={client}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
