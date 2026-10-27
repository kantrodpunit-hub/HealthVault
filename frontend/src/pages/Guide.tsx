import { useState, FormEvent } from "react"; import { api } from "../api";
import { PageHeader, Card, Button, Input, Banner, ErrorMsg, Empty, Spinner, Tabs, useAsync } from "../ui";

function Medicine({ md }: { md: any }) {
  const [alt, setAlt] = useState<any>(null); const [err, setErr] = useState<string | null>(null);
  const load = async () => { try { setAlt(alt ? null : await api(`/catalog/medicines/${encodeURIComponent(md.generic)}/alternatives`)); } catch (x: any) { setErr(x.message); } };
  return <Card><div className="flex flex-wrap items-baseline justify-between gap-2"><h3 className="text-lg font-semibold capitalize">{md.generic}</h3><span className="text-sm text-slate-600">{md.category}</span></div>
    {md.matched_brand && <p className="text-sm text-teal-700">“{md.matched_brand}” is a brand name for {md.generic}.</p>}
    <p className="mt-2 text-sm"><b>Used for:</b> {md.uses}</p><p className="mt-1 text-sm text-slate-700"><b>Good to know:</b> {md.note}</p>
    {md.brands.length > 0 && <p className="mt-1 text-sm text-slate-600">Brand examples: {md.brands.join(", ")}</p>}
    <div className="mt-3"><Button variant="secondary" onClick={load}>{alt ? "Hide generic options" : "Generic and cheaper options"}</Button></div><div className="mt-2"><ErrorMsg msg={err} /></div>
    {alt && <div className="mt-3 space-y-2 rounded-md bg-mist p-4 text-sm"><p>{alt.same_active_ingredient}</p><p><b>How to ask:</b> {alt.how_to_ask}</p><p className="text-slate-700">{alt.price_note}</p>
      {alt.programmes.map((p: string) => <p key={p} className="text-slate-700">{p}</p>)}
      {alt.other_medicines_in_same_group.length > 0 && <p className="text-slate-700"><b>Other medicines in the same group:</b> {alt.other_medicines_in_same_group.join(", ")}. {alt.group_note}</p>}</div>}</Card>;
}
export default function Guide() {
  const [tab, setTab] = useState("meds"); const [q, setQ] = useState(""); const [term, setTerm] = useState("");
  const path = tab === "meds" ? "medicines" : tab === "conditions" ? "diagnoses" : "lab-tests";
  const { data, error, loading } = useAsync(() => api(`/catalog/${path}?${term ? `q=${encodeURIComponent(term)}` : ""}`), [path, term]);
  const go = (e: FormEvent) => { e.preventDefault(); setTerm(q.trim()); };
  return <>
    <PageHeader title="Health guide" sub="Look up what a medicine, condition or lab test is for. Search by generic or brand name." />
    <Tabs tabs={[["meds", "Medicines"], ["conditions", "Conditions"], ["tests", "Lab tests"]]} value={tab} onChange={(t) => { setTab(t); setQ(""); setTerm(""); }} />
    <form onSubmit={go} className="mb-4 flex items-end gap-3"><div className="flex-1"><Input label="Search" value={q} onChange={(e) => setQ(e.target.value)} placeholder={tab === "meds" ? "e.g. Dolo, metformin, antibiotic" : tab === "conditions" ? "e.g. blood pressure" : "e.g. thyroid"} /></div><Button type="submit">Search</Button></form>
    {data?.note && <div className="mb-4"><Banner>{data.note}</Banner></div>}<ErrorMsg msg={error} />
    {loading ? <Spinner /> : !data?.results.length ? <Empty>Nothing matches “{term}”. The catalog is a curated starter list, not every medicine.</Empty> :
      <ul className="space-y-3">{data.results.map((r: any) => <li key={r.generic || r.name || r.id}>{tab === "meds" ? <Medicine md={r} /> : tab === "conditions" ?
        <Card><h3 className="text-lg font-semibold">{r.name}</h3><p className="text-sm">{r.description}</p><p className="mt-1 text-sm text-slate-600">Usually seen by: {r.specialty}</p></Card> :
        <Card><h3 className="text-lg font-semibold">{r.name}</h3><p className="text-sm text-slate-600">{r.category}</p><p className="mt-1 text-sm">{r.measures}</p><p className="mt-1 text-sm text-slate-700"><b>Preparation:</b> {r.prep}</p></Card>}</li>)}</ul>}
    <p className="mt-4 text-xs text-slate-500">Reference list version {data?.version || "curated"}. It is not a ranking of what is most prescribed and does not replace advice from a doctor or pharmacist.</p>
  </>;
}
