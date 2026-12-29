import { createRoot } from "react-dom/client";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { api, ROLE_LABEL, ROLES, type Call, type Memo, type Quote, type Role } from "./api";

type View = { kind: "search" } | { kind: "compare" } | { kind: "memo" } | { kind: "call"; id: string; t: string | null };

function parseHash(): View {
  const m = location.hash.match(/^#\/call\/([A-Z0-9]+)(?:@(\d\d:\d\d))?$/);
  if (m) return { kind: "call", id: m[1]!, t: m[2] ?? null };
  if (location.hash === "#/compare") return { kind: "compare" };
  if (location.hash === "#/memo") return { kind: "memo" };
  return { kind: "search" };
}

function RoleTag({ role }: { readonly role: Role }) {
  return <span className={`tag tag-${role}`}>{ROLE_LABEL[role]}</span>;
}

function QuoteCard({ q }: { readonly q: Quote }) {
  return (
    <article className="quote" data-testid="quote">
      <p>“{q.text}”</p>
      <footer><RoleTag role={q.role} /> {q.title} · <a href={`#/call/${q.call_id}@${q.t}`}>{q.ref}</a></footer>
    </article>
  );
}

function TopicForm({ label, onSubmit, busy }: { readonly label: string; readonly onSubmit: (v: string) => void; readonly busy: boolean }) {
  const [v, setV] = useState("");
  const submit = (e: FormEvent) => { e.preventDefault(); if (v.trim().length >= 2) onSubmit(v.trim()); };
  return (
    <form className="bar" onSubmit={submit}>
      <label htmlFor="topic" className="sr-only">{label}</label>
      <input id="topic" value={v} onChange={(e) => setV(e.target.value)} placeholder={label} data-testid="topic" />
      <button type="submit" disabled={busy}>{busy ? "Working…" : "Go"}</button>
    </form>
  );
}

/** Runs one request at a time from the UI's point of view: a slower, older response never replaces a newer one. */
function useRequest<T>() {
  const [data, setData] = useState<T | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const seq = useRef(0);
  const run = async (p: Promise<T>) => {
    const mine = ++seq.current;
    setBusy(true); setError("");
    try { const v = await p; if (mine === seq.current) setData(v); }
    catch (e) { if (mine === seq.current) setError(e instanceof Error ? e.message : String(e)); }
    finally { if (mine === seq.current) setBusy(false); }
  };
  return { data, busy, error, run };
}

function SearchView() {
  const [role, setRole] = useState<Role | null>(null);
  const [last, setLast] = useState("");
  const r = useRequest<Quote[]>();
  const go = (q: string, rl: Role | null) => { setLast(q); void r.run(api.search(q, rl)); };
  return (
    <section>
      <TopicForm label="Search every call, e.g. why did customers churn" onSubmit={(q) => go(q, role)} busy={r.busy} />
      <div className="chips" role="group" aria-label="Filter by speaker">
        {[null, ...ROLES].map((x) => (
          <button key={x ?? "all"} className={x === role ? "chip on" : "chip"} aria-pressed={x === role}
            onClick={() => { setRole(x); if (last) go(last, x); }}>{x ? ROLE_LABEL[x] : "All"}</button>
        ))}
      </div>
      {r.error && <p className="error" role="alert">{r.error}</p>}
      {r.data?.length === 0 && <p className="muted">No quotes match. Try other words.</p>}
      <div aria-busy={r.busy} data-testid="results">{r.data?.map((q) => <QuoteCard key={q.ref} q={q} />)}</div>
    </section>
  );
}

function CompareView() {
  const r = useRequest<Record<Role, Quote[]>>();
  return (
    <section>
      <TopicForm label="Compare perspectives on a topic, e.g. pricing" onSubmit={(t) => void r.run(api.compare(t))} busy={r.busy} />
      {r.data && (
        <div className="grid">
          {ROLES.map((role) => (
            <div key={role} data-testid={`col-${role}`}>
              <h3><RoleTag role={role} /></h3>
              {r.data![role].length ? r.data![role].map((q) => <QuoteCard key={q.ref} q={q} />) : <p className="muted">Nothing on this topic.</p>}
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function MemoView() {
  const r = useRequest<Memo>();
  const byRef = new Map(r.data?.sources.map((q) => [q.ref, q]) ?? []);
  return (
    <section>
      <TopicForm label="Draft memo findings on a topic" onSubmit={(t) => void r.run(api.memo(t))} busy={r.busy} />
      {r.error && <p className="error" role="alert">{r.error}</p>}
      {r.data && (
        <div className="memo" data-testid="memo">
          <h2>Findings: {r.data.topic}</h2>
          {r.data.mode === "extractive" && <p className="muted">No model configured: showing the most relevant verbatim quotes.</p>}
          <ul>
            {r.data.claims.map((c) => (
              <li key={c.text} data-testid="claim">
                {c.text}{" "}
                {c.refs.map((ref) => (
                  <a key={ref} className="cite" href={`#/call/${ref}`} title={byRef.get(ref)?.text ?? ""}>{ref}</a>
                ))}
              </li>
            ))}
          </ul>
          {r.data.cut.length > 0 && (
            <details data-testid="cut">
              <summary>{r.data.cut.length} claim(s) cut for missing evidence</summary>
              <ul>{r.data.cut.map((c) => <li key={c.claim}>{c.claim} <span className="muted">({c.reason})</span></li>)}</ul>
            </details>
          )}
        </div>
      )}
    </section>
  );
}

function CallView({ id, t }: { readonly id: string; readonly t: string | null }) {
  const [call, setCall] = useState<Call | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.call(id).then(setCall, (e: Error) => setError(e.message)); }, [id]);
  useEffect(() => { if (call && t) document.getElementById(`t-${t}`)?.scrollIntoView({ block: "center" }); }, [call, t]);
  if (error) return <p className="error" role="alert">{error}</p>;
  if (!call) return <p className="muted">Loading…</p>;
  return (
    <section>
      <a href="#/">← Back</a>
      <h2>{call.id}: {call.title} <RoleTag role={call.role} /></h2>
      <ol className="transcript">
        {call.turns.map((q) => (
          <li key={q.t} id={`t-${q.t}`} className={q.t === t ? "hl" : ""} data-testid={q.t === t ? "highlighted" : "turn"}>
            <time>{q.t}</time> {q.text}
          </li>
        ))}
      </ol>
    </section>
  );
}

function App() {
  const [view, setView] = useState<View>(parseHash());
  useEffect(() => { const f = () => setView(parseHash()); addEventListener("hashchange", f); return () => removeEventListener("hashchange", f); }, []);
  const tab = (k: View["kind"], href: string, label: string) =>
    <a href={href} className={view.kind === k ? "nav on" : "nav"} aria-current={view.kind === k ? "page" : undefined}>{label}</a>;
  return (
    <main>
      <header><h1>Expert Call Research</h1><nav>{tab("search", "#/", "Search")}{tab("compare", "#/compare", "Compare")}{tab("memo", "#/memo", "Memo")}</nav></header>
      <p className="muted small">20 synthetic expert calls about a fictional company, Ledgerly.</p>
      {view.kind === "search" && <SearchView />}
      {view.kind === "compare" && <CompareView />}
      {view.kind === "memo" && <MemoView />}
      {view.kind === "call" && <CallView id={view.id} t={view.t} />}
    </main>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
