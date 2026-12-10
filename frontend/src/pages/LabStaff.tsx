import { useState, FormEvent } from "react"; import { api } from "../api";
import { PageHeader, Card, Button, Input, Empty, Spinner, ErrorMsg, Banner, useAsync } from "../ui"; import { RowsEditor, toItems } from "./LabReports";
export function Stats({ items }: { items: [string, any][] }) {
  return <div className="mb-5 grid grid-cols-2 gap-3 md:grid-cols-4">{items.map(([k, v]) => <Card key={k}><p className="text-2xl font-semibold">{v}</p><p className="text-sm text-slate-700">{k}</p></Card>)}</div>;
}
export default function LabStaff() {
  const dash = useAsync(() => api("/lab/dashboard"), []); const d: any = dash.data;
  const { data, error, loading, reload } = useAsync(() => api<any[]>("/lab-bookings"), []); const [open, setOpen] = useState<any>(null); const [title, setTitle] = useState(""); const [rows, setRows] = useState<any[]>([]); const [err, setErr] = useState<string | null>(null);
  const collect = async (id: string) => { setErr(null); try { await api(`/lab-bookings/${id}`, { method: "PATCH", body: { status: "sample_collected" } }); reload(); dash.reload(); } catch (x: any) { setErr(x.message); } };
  const start = (b: any) => { setOpen(b); setTitle(b.tests.join(", ")); setRows(b.tests.map((t: string) => ({ test: t, result: "", unit: "", ref_low: "", ref_high: "" }))); setErr(null); };
  async function issue(e: FormEvent) { e.preventDefault(); setErr(null); const items = toItems(rows); if (!items.length) { setErr("Enter at least one result."); return; }
    try { await api(`/lab-bookings/${open.id}/report`, { method: "POST", body: { title, items } }); setOpen(null); reload(); dash.reload(); } catch (x: any) { setErr(x.message); } }
  return <>
    <PageHeader title="Lab bookings" sub="Collect samples and publish results. A published report appears in the patient’s record straight away." />
    <ErrorMsg msg={error || dash.error || (open ? null : err)} />
    {d && <Stats items={[["Samples to collect", d.awaiting_sample], ["Reports to publish", d.awaiting_report], ["Average turnaround", d.avg_turnaround_hours == null ? "—" : `${d.avg_turnaround_hours} h`], ["Slowest turnaround", d.slowest_hours == null ? "—" : `${d.slowest_hours} h`]]} />}
    {open && <Card className="mb-5"><h2 className="mb-1 text-xl font-semibold">Results for {open.patient_name}</h2><form onSubmit={issue} className="space-y-4"><Input label="Report title" required value={title} onChange={(e) => setTitle(e.target.value)} />
      <RowsEditor rows={rows} setRows={setRows} /><ErrorMsg msg={err} /><div className="flex gap-2"><Button type="submit">Publish report</Button><Button type="button" variant="secondary" onClick={() => setOpen(null)}>Cancel</Button></div>
      <p className="text-xs text-slate-600">Enter the reference range your lab uses; results outside it are flagged for the patient. You can’t edit a report after publishing in this prototype.</p></form></Card>}
    {loading ? <Spinner /> : !data?.length ? <Empty>No bookings yet.</Empty> : <ul className="space-y-3">{data.map((b) => <li key={b.id}><Card><div className="flex flex-wrap items-start justify-between gap-3"><div>
      <p className="font-semibold">{b.patient_name}</p><p className="text-sm text-slate-700">{b.tests.join(", ")}</p><p className="text-sm text-slate-700">{b.date} · {b.slot} · {b.collection_type === "home" ? `home collection: ${b.address}` : "visit"}</p><p className="text-xs text-slate-600">Status: {b.status.replace("_", " ")}</p></div>
      <div className="flex flex-wrap gap-2">{b.status === "booked" && <Button variant="secondary" onClick={() => collect(b.id)}>Sample collected</Button>}{["booked", "sample_collected"].includes(b.status) && <Button onClick={() => start(b)}>Enter results</Button>}</div></div></Card></li>)}</ul>}
    <div className="mt-4"><Banner>Lab accounts are created by an administrator. Lab credentials are not verified in this prototype.</Banner></div></>;
}
