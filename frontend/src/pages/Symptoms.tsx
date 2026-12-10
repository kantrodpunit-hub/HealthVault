import { useState, FormEvent } from "react"; import { Link } from "react-router-dom"; import { useAuth } from "../auth"; import { api } from "../api";
import { PageHeader, Card, H2, Button, Input, Select, Banner, ErrorMsg } from "../ui";
export default function Symptoms() {
  const { user } = useAuth(); const [f, setF] = useState({ main_symptom: "", duration: "", severity: "", associated: "" }); const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value });
  async function run(e: FormEvent) {
    e.preventDefault(); setErr(null); setBusy(true); setRes(null);
    const body: any = { main_symptom: f.main_symptom, associated: f.associated.split(",").map((s) => s.trim()).filter(Boolean) };
    if (f.duration) body.duration = f.duration; if (f.severity) body.severity = Number(f.severity);
    try { setRes(await api(`/patients/${user!.id}/symptom-assessment`, { method: "POST", body })); } catch (x: any) { setErr(x.message); } finally { setBusy(false); }
  }
  return <>
    <PageHeader title="Symptom guidance" sub="Describe what you’re feeling. Urgent warning signs are checked first." />
    <Card className="mb-5"><form onSubmit={run} className="grid gap-4 md:grid-cols-2">
      <div className="md:col-span-2"><Input label="Main symptom" required value={f.main_symptom} onChange={set("main_symptom")} placeholder="e.g. sore throat" /></div>
      <Input label="How long?" value={f.duration} onChange={set("duration")} placeholder="e.g. 3 days" />
      <Select label="Severity" value={f.severity} onChange={set("severity")}><option value="">Not sure</option>{[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => <option key={n} value={n}>{n}{n === 1 ? " (very mild)" : n === 10 ? " (worst)" : ""}</option>)}</Select>
      <div className="md:col-span-2"><Input label="Other symptoms" value={f.associated} onChange={set("associated")} hint="Separate with commas." /></div>
      <div className="md:col-span-2"><Button type="submit" disabled={busy}>{busy ? "Checking…" : "Get guidance"}</Button></div></form></Card>
    <ErrorMsg msg={err} />
    {res?.emergency && <div className="space-y-3"><Banner tone="emergency" title="This may be an emergency"><p className="text-base">{res.guidance}</p><p className="mt-2">What you described matched: {res.red_flags.join(", ")}.</p></Banner><p className="text-sm text-slate-600">{res.disclaimer}</p></div>}
    {res && !res.emergency && <div className="space-y-5">
      <Card><H2>Summary</H2><p>{res.summary}</p>{res.missing_information.length > 0 && <p className="mt-2 text-sm text-slate-700">Useful to add: {res.missing_information.join(", ")}.</p>}</Card>
      <Card><H2>Suggested next step</H2>{res.urgency && <p className="font-semibold capitalize">Urgency: {res.urgency}</p>}<p>{res.care_pathway}</p>{res.why?.length > 0 && <p className="mt-2 text-sm text-slate-700">Because of: {res.why.join("; ")}.</p>}
        <ul className="mt-2 text-sm">{res.areas?.map((a: any) => <li key={a.area}><b>{a.area}</b> → {a.specialty} (matched: {a.matched.join(", ")})</li>)}</ul></Card>
      {res.doctors?.length > 0 && <Card><H2>Doctors to consider</H2><ul className="text-sm space-y-1">{res.doctors.map((d: any) => <li key={d.id}><Link className="underline" to={`/app/doctors/${d.id}`}>{d.name}</Link>: {d.specialty}, {d.location}, {d.years} years{d.verified ? ", verified" : ", unverified"}</li>)}</ul></Card>}
      {res.suggested_tests?.length > 0 && <Card><H2>Tests a doctor may order</H2><p className="text-sm text-slate-700">Check with a doctor before booking.</p><ul className="list-disc pl-5 text-sm">{res.suggested_tests.map((t: any) => <li key={t.id}><b>{t.name}</b>: {t.prep}</li>)}</ul>
        <ul className="mt-3 text-sm">{res.labs.map((l: any) => <li key={l.id}><Link className="underline" to="/app/labs">{l.name}</Link>, {l.city}: offers {l.offers} of {l.of}{l.home_collection ? ", home collection" : ""}</li>)}</ul></Card>}
      <Card><H2>Get urgent care if</H2><ul className="list-disc pl-5 text-sm">{res.warning_signs.map((w: string) => <li key={w}>{w}</li>)}</ul></Card>
      <Card><H2>Where this guidance comes from</H2><ul className="list-disc pl-5 text-sm">{res.rules_applied.map((r: any) => <li key={r.id}><b>{r.id}</b>: {r.description}{r.triggered ? "" : " (not triggered)"}</li>)}</ul>
        {!res.content_status.reviewed && <p className="mt-2 text-sm text-amber-800">Not clinically reviewed. {res.content_status.note}</p>}</Card>
      <p className="text-sm text-slate-600">{res.disclaimer}</p></div>}
  </>;
}
