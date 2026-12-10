import { useState, FormEvent } from "react"; import { Link } from "react-router-dom"; import { api } from "../api"; import { todayIso } from "../catalog";
import { PageHeader, Card, H2, Button, Input, Select, ConfirmButton, Empty, Spinner, ErrorMsg, Banner, Tabs, useAsync } from "../ui";
function Book({ onBooked }: { onBooked: () => void }) {
  const [city, setCity] = useState(""); const [qc, setQc] = useState("");
  const labs = useAsync(() => api<any[]>(`/labs${qc ? `?city=${encodeURIComponent(qc)}` : ""}`), [qc]); const cat = useAsync(() => api("/catalog/lab-tests"), []);
  const [lab, setLab] = useState<any>(null); const [tests, setTests] = useState<string[]>([]); const [f, setF] = useState({ date: todayIso(), slot: "", collection_type: "visit", address: "" });
  const [err, setErr] = useState<string | null>(null); const [ok, setOk] = useState(false); const [busy, setBusy] = useState(false);
  const info = (id: string) => cat.data?.results.find((t: any) => t.id === id);
  async function submit(e: FormEvent) { e.preventDefault(); setErr(null); setOk(false); setBusy(true);
    try { await api("/lab-bookings", { method: "POST", body: { lab_id: lab.id, test_ids: tests, ...f, address: f.collection_type === "home" ? f.address : undefined } }); setOk(true); setTests([]); onBooked(); } catch (x: any) { setErr(x.message); } finally { setBusy(false); } }
  return <>
    <Card className="mb-5"><form onSubmit={(e) => { e.preventDefault(); setQc(city); }} className="flex items-end gap-3"><div className="flex-1"><Input label="City" value={city} onChange={(e) => setCity(e.target.value)} placeholder="Leave empty to see all labs" /></div><Button type="submit">Search labs</Button></form></Card>
    <ErrorMsg msg={labs.error} />{labs.loading ? <Spinner /> : !labs.data?.length ? <Empty>No labs found.</Empty> : <ul className="mb-5 space-y-3">{labs.data.map((l) => <li key={l.id}><Card className={lab?.id === l.id ? "ring-2 ring-brand-600" : ""}>
      <div className="flex flex-wrap items-start justify-between gap-3"><div><p className="font-semibold">{l.name}</p><p className="text-sm text-slate-700">{l.city}{l.address ? ` · ${l.address}` : ""} · {l.home_collection ? "Home collection available" : "Visit only"}</p>
        <p className="mt-1 text-xs text-slate-600">{l.tests.length} tests{l.synthetic_demo_lab ? " · fictional demo lab" : ""}</p></div>
        <Button variant={lab?.id === l.id ? "primary" : "secondary"} onClick={() => { setLab(l); setTests([]); setOk(false); }}>{lab?.id === l.id ? "Selected" : "Choose this lab"}</Button></div></Card></li>)}</ul>}
    {lab && <Card><H2>Book at {lab.name}</H2><form onSubmit={submit} className="space-y-4">
      <fieldset><legend className="mb-1 text-sm font-medium">Tests</legend><div className="grid gap-1 md:grid-cols-2">{lab.tests.map((t: any) => <label key={t.id} className="flex items-start gap-3 rounded-md border border-line p-2 text-sm">
        <input type="checkbox" className="mt-0.5" checked={tests.includes(t.id)} onChange={(e) => setTests(e.target.checked ? [...tests, t.id] : tests.filter((x) => x !== t.id))} /><span>{t.name}{info(t.id) && <span className="block text-xs text-slate-600">{info(t.id).prep}</span>}</span></label>)}</div></fieldset>
      <div className="grid gap-4 md:grid-cols-3"><Input label="Date" type="date" min={todayIso()} required value={f.date} onChange={(e) => setF({ ...f, date: e.target.value })} />
        <Select label="Time window" required value={f.slot} onChange={(e) => setF({ ...f, slot: e.target.value })}><option value="">Select…</option>{cat.data?.slots.map((s: string) => <option key={s}>{s}</option>)}</Select>
        <Select label="Sample collection" value={f.collection_type} onChange={(e) => setF({ ...f, collection_type: e.target.value })}><option value="visit">I will visit the lab</option>{lab.home_collection && <option value="home">Collect at my home</option>}</Select></div>
      {f.collection_type === "home" && <Input label="Home address" required value={f.address} onChange={(e) => setF({ ...f, address: e.target.value })} />}
      <ErrorMsg msg={err} />{ok && <Banner tone="ok">Booked. Your report will appear under Lab reports when the lab uploads it.</Banner>}
      <Button type="submit" disabled={busy || !tests.length}>{busy ? "Booking…" : `Book ${tests.length || ""} test${tests.length === 1 ? "" : "s"}`}</Button>
      <p className="text-xs text-slate-600">Follow the preparation notes or your lab’s instructions. Each time window has limited places, so pick another if one is full. The lab may contact you to confirm.</p></form></Card>}</>;
}
function Compare() {
  const cat = useAsync(() => api("/catalog/lab-tests"), []); const [sel, setSel] = useState<string[]>([]);
  const res = useAsync(() => sel.length ? api<any[]>(`/labs-compare?${sel.map((t) => `tests=${t}`).join("&")}`) : Promise.resolve([]), [sel.join()]);
  return <><Card className="mb-5"><H2>Pick tests to compare</H2><div className="grid gap-1 md:grid-cols-3">{cat.data?.results.map((t: any) => <label key={t.id} className="flex gap-2 text-sm"><input type="checkbox" checked={sel.includes(t.id)} onChange={() => setSel(sel.includes(t.id) ? sel.filter((x) => x !== t.id) : [...sel, t.id])} />{t.name}</label>)}</div></Card>
    <ErrorMsg msg={cat.error || res.error} />
    {sel.length > 0 && (res.loading ? <Spinner /> : !res.data?.length ? <Empty>No lab offers these tests.</Empty> : <ul className="space-y-3">{res.data.map((l, i) => <li key={l.id}><Card>
      <p className="font-semibold">{l.name}: {l.total == null ? "price not listed" : `₹${l.total}`}{i === 0 && !l.missing.length && l.total != null ? " · lowest for all selected tests" : ""}</p>
      <p className="text-sm text-slate-700">{l.city} · {l.home_collection ? "Home collection" : "Visit only"}</p>
      {l.missing.length > 0 && <p className="text-sm text-amber-900">Total excludes tests not offered: {l.missing.join(", ")}</p>}</Card></li>)}</ul>)}
    <p className="mt-3 text-xs text-slate-600">Demo prices are made up. Confirm the price with the lab.</p></>;
}
export default function Labs() {
  const [tab, setTab] = useState("book"); const bk = useAsync(() => api<any[]>("/lab-bookings"), []); const [err, setErr] = useState<string | null>(null);
  const cancel = async (id: string) => { try { await api(`/lab-bookings/${id}`, { method: "PATCH", body: { status: "cancelled" } }); bk.reload(); } catch (x: any) { setErr(x.message); } };
  return <>
    <PageHeader title="Lab tests" sub="Find a pathology lab, book tests, and get the results in your record." />
    <Tabs tabs={[["book", "Book a test"], ["compare", "Compare prices"], ["mine", "My bookings"]]} value={tab} onChange={setTab} />
    {tab === "compare" ? <Compare /> : tab === "book" ? <Book onBooked={bk.reload} /> : <><ErrorMsg msg={bk.error || err} />{bk.loading ? <Spinner /> : !bk.data?.length ? <Empty>No bookings yet.</Empty> : <ul className="space-y-3">{bk.data.map((b) => <li key={b.id}><Card>
      <div className="flex flex-wrap items-start justify-between gap-3"><div><p className="font-semibold">{b.lab_name}</p><p className="text-sm text-slate-700">{b.tests.join(", ")}</p>
        <p className="text-sm text-slate-700">{b.date} · {b.slot} · {b.collection_type === "home" ? "home collection" : "visit"}</p><p className="text-xs text-slate-600">Status: {b.status.replace("_", " ")}</p>
        {b.status === "completed" && <Link className="text-sm text-brand-700 underline" to="/app/lab-reports">View report</Link>}</div>
        {b.status === "booked" && <ConfirmButton label="Cancel" message="Cancel this booking?" onConfirm={() => cancel(b.id)} />}</div></Card></li>)}</ul>}</>}</>;
}
