import { useState, FormEvent, ReactNode } from "react"; import { api } from "../api"; import { useAuth } from "../auth";
import { PageHeader, Card, H2, Button, Input, Select, ConfirmButton, Empty, Spinner, ErrorMsg, Banner, Provenance, useAsync, fmt } from "../ui";
const flagUi: Record<string, [string, string]> = { low: ["Below range", "bg-amber-100 text-amber-900"], high: ["Above range", "bg-amber-100 text-amber-900"], normal: ["In range", "bg-teal-50 text-teal-700"], unknown: ["No range given", "bg-slate-100 text-slate-700"] };
const gap = (i: any) => i.value == null ? "" : i.flag === "high" && i.ref_high != null ? `▲ ${+(i.value - i.ref_high).toFixed(2)} more than upper limit ${i.ref_high}` : i.flag === "low" && i.ref_low != null ? `▼ ${+(i.ref_low - i.value).toFixed(2)} less than lower limit ${i.ref_low}` : "";
function Summary({ items }: { items: any[] }) {
  const out = items.filter((i) => i.flag === "high" || i.flag === "low"), unknown = items.filter((i) => i.flag === "unknown").length;
  return <div className="my-3 rounded-lg border border-line p-3 text-sm"><p className="font-semibold">{out.length ? `${out.length} of ${items.length} results outside the range` : "No results flagged outside the range"}{unknown ? ` (${unknown} could not be compared)` : ""}</p>
    {out.map((i, k) => <p key={k} className="text-amber-900"><b>{i.test}</b> is {i.flag === "high" ? "HIGH" : "LOW"}: {i.value ?? i.text_value} {i.unit || ""} {gap(i)}</p>)}
    {out.length > 0 && <p className="mt-1 text-slate-600">Discuss these with your doctor. A result outside the range is not a diagnosis.</p>}</div>;
}
export function ReportCard({ r, children }: { r: any; children?: ReactNode }) {
  return <Card><div className="flex flex-wrap items-start justify-between gap-2"><div><h3 className="text-lg font-semibold">{r.title}</h3><p className="text-sm text-slate-700">{r.lab_name || "Lab not named"} · {fmt(r.reported_on)}</p></div>
    <div className="flex flex-col items-end gap-1"><Provenance p={r.provenance === "lab_issued" ? "imported" : "patient_reported"} verified={r.verified} />{r.provenance === "lab_issued" && <span className="text-xs text-slate-600">Issued by the lab</span>}
      {r.abnormal_count > 0 && <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs text-amber-900">{r.abnormal_count} outside range</span>}</div></div>
    <Summary items={r.items} />
    <div className="mt-3 overflow-x-auto"><table className="w-full min-w-[480px] text-left text-sm"><thead><tr className="border-b border-line text-slate-600"><th className="py-2 pr-3 font-medium">Test</th><th className="pr-3 font-medium">Result</th><th className="pr-3 font-medium">Range</th><th className="font-medium">Status</th></tr></thead>
      <tbody>{r.items.map((i: any, k: number) => <tr key={k} className="border-b border-line last:border-0"><td className="py-2 pr-3">{i.test}</td><td className="pr-3">{i.value ?? i.text_value} {i.value != null ? i.unit || "" : ""}</td>
        <td className="pr-3 text-slate-600">{i.ref_low != null || i.ref_high != null ? `${i.ref_low ?? "…"} – ${i.ref_high ?? "…"}` : "—"}</td><td><span className={`rounded-full px-2 py-0.5 text-xs ${flagUi[i.flag][1]}`}>{flagUi[i.flag][0]}</span></td></tr>)}</tbody></table></div>
    {r.notes && <p className="mt-2 text-sm text-slate-700">Note: {r.notes}</p>}<p className="mt-2 text-xs text-slate-500">Ranges are the ones printed by the lab. This app doesn’t interpret results. Talk to your doctor about what they mean for you.</p>{children}</Card>;
}
function Share({ r, reload }: { r: any; reload: () => void }) {
  const { user } = useAuth(); const docs = useAsync(() => api<any[]>("/doctors?limit=100"), []); const [d, setD] = useState(""); const [err, setErr] = useState<string | null>(null);
  const call = async (method: string, id: string) => { setErr(null); try { await api(`/patients/${user!.id}/lab-reports/${r.id}/shares/${id}`, { method }); reload(); } catch (x: any) { setErr(x.message); } };
  const options = (docs.data || []).filter((x) => !r.shared_with.some((s: any) => s.doctor_id === x.doctor_id));
  return <div className="mt-4 border-t border-line pt-3"><p className="text-sm font-medium">Shared with</p>
    {r.shared_with.length ? <ul className="mt-1 space-y-1 text-sm">{r.shared_with.map((s: any) => <li key={s.doctor_id} className="flex flex-wrap items-center gap-2">{s.doctor_name}<ConfirmButton label="Stop sharing" message="Stop sharing this report?" onConfirm={() => call("DELETE", s.doctor_id)} /></li>)}</ul> : <p className="text-sm text-slate-600">Not shared with anyone.</p>}
    <div className="mt-2 flex flex-wrap items-end gap-2"><div className="min-w-48 flex-1"><Select label="Share with a doctor" value={d} onChange={(e) => setD(e.target.value)}><option value="">Select a doctor…</option>{options.map((x) => <option key={x.doctor_id} value={x.doctor_id}>{x.name} · {x.specialty}</option>)}</Select></div>
      <Button variant="secondary" disabled={!d} onClick={() => { call("POST", d); setD(""); }}>Share</Button></div><div className="mt-2"><ErrorMsg msg={err} /></div></div>;
}
type Row = { test: string; result: string; unit: string; ref_low: string; ref_high: string };
export const toItems = (rows: Row[]) => rows.filter((r) => r.test.trim() && r.result.trim()).map((r) => { const n = Number(r.result); const num = r.result.trim() !== "" && !Number.isNaN(n);
  return { test: r.test.trim(), value: num ? n : null, text_value: num ? null : r.result.trim(), unit: r.unit || null, ref_low: r.ref_low === "" ? null : Number(r.ref_low), ref_high: r.ref_high === "" ? null : Number(r.ref_high) }; });
export function RowsEditor({ rows, setRows }: { rows: Row[]; setRows: (r: Row[]) => void }) {
  const up = (i: number, k: keyof Row, v: string) => setRows(rows.map((r, j) => j === i ? { ...r, [k]: v } : r));
  return <div className="space-y-3">{rows.map((r, i) => <div key={i} className="grid grid-cols-2 gap-2 rounded-md border border-line p-3 md:grid-cols-6"><div className="col-span-2"><Input label="Test" value={r.test} onChange={(e) => up(i, "test", e.target.value)} /></div>
    <Input label="Result" value={r.result} onChange={(e) => up(i, "result", e.target.value)} /><Input label="Unit" value={r.unit} onChange={(e) => up(i, "unit", e.target.value)} />
    <Input label="Range low" inputMode="decimal" value={r.ref_low} onChange={(e) => up(i, "ref_low", e.target.value)} /><Input label="Range high" inputMode="decimal" value={r.ref_high} onChange={(e) => up(i, "ref_high", e.target.value)} />
    {rows.length > 1 && <div className="col-span-2 md:col-span-6"><Button type="button" variant="secondary" onClick={() => setRows(rows.filter((_, j) => j !== i))}>Remove row</Button></div>}</div>)}
    <Button type="button" variant="secondary" onClick={() => setRows([...rows, { test: "", result: "", unit: "", ref_low: "", ref_high: "" }])}>Add another test</Button></div>;
}
export default function LabReports() {
  const { user } = useAuth(); const { data, error, loading, reload } = useAsync(() => api<any[]>(`/patients/${user!.id}/lab-reports`), []);
  const [adding, setAdding] = useState(false); const [f, setF] = useState({ title: "", lab_name: "", reported_on: "" }); const [rows, setRows] = useState<Row[]>([{ test: "", result: "", unit: "", ref_low: "", ref_high: "" }]); const [err, setErr] = useState<string | null>(null);
  async function add(e: FormEvent) { e.preventDefault(); setErr(null); const items = toItems(rows); if (!items.length) { setErr("Add at least one test with a result."); return; }
    try { await api(`/patients/${user!.id}/lab-reports`, { method: "POST", body: { title: f.title, lab_name: f.lab_name || null, reported_on: f.reported_on || null, items } }); setAdding(false); setF({ title: "", lab_name: "", reported_on: "" }); reload(); } catch (x: any) { setErr(x.message); } }
  const remove = async (id: string) => { try { await api(`/patients/${user!.id}/lab-reports/${id}`, { method: "DELETE" }); reload(); } catch (x: any) { setErr(x.message); } };
  return <>
    <PageHeader title="Lab reports" sub="Results from labs you booked here appear automatically. You can also add results from an older paper or PDF report." action={<Button onClick={() => setAdding(!adding)}>{adding ? "Close form" : "Add a report"}</Button>} />
    {adding && <Card className="mb-5"><H2>Add a report</H2><form onSubmit={add} className="space-y-4"><div className="grid gap-4 md:grid-cols-3"><Input label="Report title" required value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />
      <Input label="Lab name" value={f.lab_name} onChange={(e) => setF({ ...f, lab_name: e.target.value })} /><Input label="Report date" type="date" value={f.reported_on} onChange={(e) => setF({ ...f, reported_on: e.target.value })} /></div>
      <RowsEditor rows={rows} setRows={setRows} /><ErrorMsg msg={err} /><Button type="submit">Save report</Button><p className="text-xs text-slate-600">Reports you type in are marked unverified until a clinician confirms them.</p></form></Card>}
    <ErrorMsg msg={error || (adding ? null : err)} />{loading ? <Spinner /> : !data?.length ? <Empty>No lab reports yet. Book a test under Lab tests, or add an older report.</Empty> :
      <ul className="space-y-4">{data.map((r) => <li key={r.id}><ReportCard r={r}><Share r={r} reload={reload} />{r.provenance === "patient_uploaded" && <div className="mt-3"><ConfirmButton label="Remove" message="Remove this report?" onConfirm={() => remove(r.id)} /></div>}</ReportCard></li>)}</ul>}
    <div className="mt-5"><Banner>Only doctors you choose can see a report, and you can stop sharing at any time.</Banner></div></>;
}
