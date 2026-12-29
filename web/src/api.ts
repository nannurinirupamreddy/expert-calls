export type Role = "customer" | "churned" | "competitor" | "expert";
export const ROLES: readonly Role[] = ["customer", "churned", "competitor", "expert"];

export interface Quote { readonly call_id: string; readonly t: string; readonly ref: string; readonly role: Role; readonly title: string; readonly text: string }
export interface Claim { readonly text: string; readonly refs: readonly string[] }
export interface Memo {
  readonly topic: string; readonly mode: "llm" | "extractive" | "empty";
  readonly claims: readonly Claim[]; readonly cut: readonly { claim: string; reason: string }[]; readonly sources: readonly Quote[];
}
export interface Call { readonly id: string; readonly role: Role; readonly title: string; readonly turns: readonly Quote[] }

async function get<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, init);
  if (!r.ok) throw new Error(((await r.json().catch(() => ({}))) as { detail?: string }).detail ?? `HTTP ${r.status}`);
  return (await r.json()) as T;
}

export const api = {
  search: (q: string, role: Role | null) => get<Quote[]>(`/api/search?${new URLSearchParams({ q, ...(role ? { role } : {}) })}`),
  compare: (topic: string) => get<Record<Role, Quote[]>>(`/api/compare?${new URLSearchParams({ topic })}`),
  memo: (topic: string) => get<Memo>("/api/memo", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ topic }) }),
  call: (id: string) => get<Call>(`/api/calls/${encodeURIComponent(id)}`),
};

export const ROLE_LABEL: Record<Role, string> = { customer: "Customer", churned: "Churned", competitor: "Competitor", expert: "Expert" };
