import { useState, useEffect, FormEvent } from "react"; import { Link, useParams } from "react-router-dom"; import { api } from "../api"; import { useAuth } from "../auth"; import { useMedicineNames } from "../catalog"; import { DrugPicker, NO_DRUG, DrugChoice } from "../DrugPicker";
import { PageHeader, Card, H2, Button, Input, Select, Banner, ErrorMsg, Empty, Spinner, Provenance, useAsync, fmt } from "../ui"; import { ReportCard } from "./LabReports";
const DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
export function DoctorHome({ profileOnly = false }: { profileOnly?: boolean }) {
  const { user } = useAuth(); const pats = useAsync(() => api<any[]>("/doctors/me/patients"), []);
  const [f, setF] = useState<any>({ specialty: "", qualifications: "", years_experience: "", location: "", affiliation: "", work_start: "09:00", work_end: "17:00", workdays: "0,1,2,3,4", slot_minutes: 30 });
  const [msg, setMsg] = useState<string | null>(null); const [err, setErr] = useState<string | null>(null);
  useEffect(() => { if (profileOnly) api(`/doctors/${user!.id}`).then((p) => setF((x: any) => ({ ...x, ...Object.fromEntries(Object.entries(p).filter(([, v]) => v != null)) }))).catch(() => {}); }, [profileOnly]); // eslint-disable-line
  const days: string[] = String(f.workdays).split(",").filter(Boolean);
  const toggle = (i: number) => setF({ ...f, workdays: (days.includes(String(i)) ? days.filter((d) => d !== String(i)) : [...days, String(i)]).sort().join(",") });
  async function save(e: FormEvent) { e.preventDefault(); setErr(null); setMsg(null); if (!days.length) { setErr("Choose at least one working day."); return; }
    const b: any = { specialty: f.specialty, qualifications: f.qualifications, years_experience: f.years_experience === "" ? null : Number(f.years_experience), location: f.location, affiliation: f.affiliation, accepting_patients: true,
      work_start: f.work_start, work_end: f.work_end, workdays: f.workdays, slot_minutes: Number(f.slot_minutes) }; Object.keys(b).forEach((k) => (b[k] === "" || b[k] === null) && delete b[k]);
    try { await api("/doctors/me/profile", { method: "PUT", body: b }); setMsg("Profile saved. Credential verification is done by an administrator."); } catch (x: any) { setErr(x.message); } }
  return <>
    <PageHeader title={profileOnly ? "My profile" : "My patients"} sub={profileOnly ? "What patients see in the directory, and the hours patients can book." : "Patients who have chosen to share their record with you. Access is read-only, but you can prescribe."} />
    {!profileOnly && (pats.loading ? <Spinner /> : !pats.data?.length ? <Empty>No patients have shared a record with you yet.</Empty> :
      <ul className="space-y-3">{pats.data.map((p) => <li key={p.patient_id}><Card className="flex flex-wrap items-center justify-between gap-2"><span><b>{p.name}</b> · shared since {fmt(p.shared_since)}</span><Link className="inline-flex min-h-[44px] items-center text-brand-700 underline" to={`/app/patients/${p.patient_id}`}>Open record</Link></Card></li>)}</ul>)}
    {profileOnly && <Card><form onSubmit={save} className="grid gap-4 md:grid-cols-2">
      <Input label="Specialty" required value={f.specialty} onChange={(e) => setF({ ...f, specialty: e.target.value })} /><Input label="Location" value={f.location} onChange={(e) => setF({ ...f, location: e.target.value })} />
      <Input label="Years of experience" type="number" min={0} value={f.years_experience} onChange={(e) => setF({ ...f, years_experience: e.target.value })} /><Input label="Affiliation" value={f.affiliation} onChange={(e) => setF({ ...f, affiliation: e.target.value })} />
      <div className="md:col-span-2"><Input label="Qualifications" value={f.qualifications} onChange={(e) => setF({ ...f, qualifications: e.target.value })} /></div>
      <Input label="Day starts" type="time" value={f.work_start} onChange={(e) => setF({ ...f, work_start: e.target.value })} /><Input label="Day ends" type="time" value={f.work_end} onChange={(e) => setF({ ...f, work_end: e.target.value })} />
      <Select label="Appointment length" value={f.slot_minutes} onChange={(e) => setF({ ...f, slot_minutes: e.target.value })}>{[15, 20, 30, 45, 60].map((n) => <option key={n} value={n}>{n} minutes</option>)}</Select>
      <fieldset><legend className="text-sm font-medium">Working days</legend><div className="mt-1 flex flex-wrap gap-x-4">{DAYS.map((d, i) => <label key={d} className="flex items-center gap-2 text-sm"><input type="checkbox" checked={days.includes(String(i))} onChange={() => toggle(i)} />{d}</label>)}</div></fieldset>
      <div className="space-y-3 md:col-span-2"><ErrorMsg msg={err} />{msg && <Banner tone="ok">{msg}</Banner>}<Button type="submit">Save profile</Button></div></form></Card>}</>;
}
const FREQ = ["once daily", "twice daily", "three times daily", "four times daily", "at night", "every 8 hours", "as needed"];
function Prescribe({ pid, onDone }: { pid: string; onDone: () => void }) {
  const meds = useMedicineNames(); const [drug, setDrug] = useState<DrugChoice>(NO_DRUG); const [f, setF] = useState({ dosage: "", frequency: "once daily", duration_days: "7", reason: "", instructions: "" });
  const [warnings, setWarnings] = useState<any[] | null>(null); const [ack, setAck] = useState(false); const [why, setWhy] = useState(""); const [err, setErr] = useState<string | null>(null); const [done, setDone] = useState<any>(null); const [busy, setBusy] = useState(false);
  const first = drug.drug?.ingredients[0]?.name.toLowerCase(); const info = drug.drug?.ingredients.length === 1 ? meds.find((m) => m.generic === first) : undefined;   // plain-language note only for single-ingredient products in the curated guide
  async function submit(e: FormEvent) { e.preventDefault(); setErr(null); setDone(null);
    if (!drug.drug) { setErr("Pick a medicine from the list."); return; }
    setBusy(true);
    try { const r = await api(`/doctors/me/patients/${pid}/prescriptions`, { method: "POST", body: { drug_id: drug.drug.id, ...f, duration_days: Number(f.duration_days), reason: f.reason || null, instructions: f.instructions || null, acknowledge_warnings: ack, override_reason: why || null } });
      setDone(r); setWarnings(null); setAck(false); setWhy(""); setF({ ...f, dosage: "", reason: "", instructions: "" }); setDrug(NO_DRUG); onDone();
    } catch (x: any) { if (x.status === 409 && x.data?.detail?.warnings) { setWarnings(x.data.detail.warnings); setAck(false); } else setErr(x.message); } finally { setBusy(false); } }
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value });
  const pickDrug = (c: DrugChoice) => { setDrug(c); setWarnings(null); setAck(false); setWhy(""); };
  return <Card><H2>Write a prescription</H2><form onSubmit={submit} className="grid gap-4 md:grid-cols-2">
    <div className="md:col-span-2"><DrugPicker label="Medicine" value={drug} onChange={pickDrug} hint="Search by brand or generic name and pick from the list. Discontinued products are hidden." />
      {info && <p className="mt-1 text-xs text-slate-600">{info.generic}: {info.uses}</p>}</div>
    <Input label="Dose" required value={f.dosage} onChange={set("dosage")} placeholder="e.g. 5 mg" /><Select label="How often" value={f.frequency} onChange={set("frequency")}>{FREQ.map((x) => <option key={x}>{x}</option>)}</Select>
    <Input label="Duration (days)" type="number" min={1} max={365} required value={f.duration_days} onChange={set("duration_days")} /><Input label="Reason / diagnosis" value={f.reason} onChange={set("reason")} />
    <div className="md:col-span-2"><Input label="Instructions for the patient" value={f.instructions} onChange={set("instructions")} placeholder="e.g. take after food" /></div>
    {warnings && <div className="space-y-3 md:col-span-2"><Banner tone="danger" title="Safety warnings: review before prescribing"><ul className="mt-1 list-disc space-y-1 pl-5">{warnings.map((w, i) => <li key={i}><b>{w.type.replace(/_/g, " ")}</b> ({w.severity}): {w.reason}</li>)}</ul></Banner>
      {warnings.some((w) => ["critical", "high", "major"].includes(w.severity)) && <><label className="flex items-start gap-3 text-sm"><input type="checkbox" className="mt-0.5" checked={ack} onChange={(e) => setAck(e.target.checked)} />I have reviewed these warnings and am responsible for this prescribing decision.</label>
        {ack && <Input label="Reason for prescribing despite the warning" required minLength={5} value={why} onChange={(e) => setWhy(e.target.value)} />}</>}</div>}
    <div className="space-y-3 md:col-span-2"><ErrorMsg msg={err} />
      {done && <Banner tone="ok" title="Prescription saved">It now appears in the patient’s medication history.{done.warnings?.length ? ` Notes: ${done.warnings.map((w: any) => w.reason).join(" ")}` : ""}</Banner>}
      <Button type="submit" disabled={busy || (!!warnings && (!ack || why.trim().length < 5) && warnings.some((w) => ["critical", "high", "major"].includes(w.severity)))}>{warnings ? "Prescribe anyway" : "Prescribe"}</Button>
      <p className="text-xs text-slate-600">Allergies, current medicines and interactions are checked against an incomplete test reference list. A missing warning does not mean the medicine is safe. You remain responsible for clinical judgement.</p></div></form></Card>;
}
export function PatientView() {
  const { id } = useParams(); const a = useAsync(() => api<any[]>(`/patients/${id}/allergies`), [id]); const d = useAsync(() => api<any[]>(`/patients/${id}/diagnoses`), [id]); const m = useAsync(() => api<any[]>(`/patients/${id}/prescriptions`), [id]);
  const labs = useAsync(() => api<any[]>(`/doctors/me/shared-lab-reports?patient_id=${id}`), [id]);
  if (a.error) return <><PageHeader title="Record unavailable" /><Banner tone="danger">You don’t have access to this record. The patient may have stopped sharing.</Banner></>;
  if (!a.data || !d.data || !m.data) return <Spinner />;   // only block on the first load, so a reload keeps forms and confirmations on screen
  const Sec = ({ t, rows, r }: { t: string; rows: any[] | null; r: (x: any) => string }) => <Card><H2>{t}</H2>{rows?.length ? <ul className="space-y-2 text-sm">{rows.map((x) => <li key={x.id} className="flex flex-wrap items-center gap-2">{r(x)}<Provenance p={x.provenance} verified={x.verified} /></li>)}</ul> : <Empty>None recorded.</Empty>}</Card>;
  return <><PageHeader title="Patient record" sub="The patient shared this with you and can stop at any time." /><div className="space-y-5">
    <Sec t="Allergies" rows={a.data} r={(x) => `${x.substance} (${x.severity})`} /><Sec t="Conditions" rows={d.data} r={(x) => x.name} />
    <Sec t="Medicines" rows={m.data} r={(x) => `${x.medication}${x.dosage ? ` ${x.dosage}` : ""}${x.frequency ? `, ${x.frequency}` : ""}${x.reason ? ` for ${x.reason}` : ""}${x.end_date ? ` until ${fmt(x.end_date)}` : ""}${x.side_effects ? ` · side effects: ${x.side_effects}` : ""}`} />
    <Prescribe pid={id!} onDone={m.reload} />
    <div><H2>Shared lab reports</H2>{labs.loading ? <Spinner /> : !labs.data?.length ? <Empty>The patient hasn’t shared any lab reports with you.</Empty> : <ul className="space-y-4">{labs.data.map((r) => <li key={r.id}><ReportCard r={r} /></li>)}</ul>}</div></div></>;
}
