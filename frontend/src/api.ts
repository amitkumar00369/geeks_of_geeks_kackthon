export type Data = {
  day: string;
  ref: string;
  period: string;
  kind: string;
  amount: string;
  currency: string;
  units: number;
  basis: string;
  target: number;
};
export type Fact = {
  id: number;
  data: Data;
  doc: number;
  status: string;
  history: unknown[];
  source: string;
};
export type Doc = {
  id: number;
  name: string;
  mime: string;
  snippet: string;
  excerpt: string;
};
export type Group = {
  period: string;
  currency: string;
  gap: number;
  expected: number;
  payment: number;
  deduction: number;
  status: string;
  lines: (Data & { id: number; value: number; reason: string })[];
  possible: string[];
  allocations: { source: number; to: number; value: number }[];
};
export type Case = {
  id: number;
  period: string;
  currency: string;
  history: { at: string; note: string; status: string; doc: number }[];
};
export type State = {
  provider: string;
  cases: Case[];
  name: string;
  demo: boolean;
  profile: Record<string, string>;
  facts: Fact[];
  docs: Doc[];
  groups: Group[];
};
export const money = (n: number, c = "INR") =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: c,
    minimumFractionDigits: n % 100 ? 2 : 0,
  }).format(n / 100);
export async function api(
  path: string,
  body?: unknown,
  method = body ? "POST" : "GET",
  retry = true,
): Promise<unknown> {
  const file = body instanceof FormData;
  const r = await fetch("/api/" + path, {
    method,
    headers: {
      "X-Hisaab": "1",
      ...(!file && body ? { "Content-Type": "application/json" } : {}),
    },
    body: file ? body : JSON.stringify(body),
  });
  if (
    r.status === 401 &&
    retry &&
    !["login", "register", "logout"].includes(path)
  ) {
    await api("refresh", {}, "POST", false);
    return api(path, body, method, false);
  }
  const d = await r.json();
  if (!r.ok)
    throw new Error(
      r.status === 401 && path === "refresh"
        ? "signed out"
        : typeof d.detail === "string"
          ? d.detail
          : "Check dates, positive amounts, units and incentive targets.",
    );
  return d;
}
