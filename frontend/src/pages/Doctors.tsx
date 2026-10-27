import { useState, FormEvent } from "react"; import { Link, useParams } from "react-router-dom"; import { BadgeCheck } from "lucide-react";
import { useAuth } from "../auth"; import { api } from "../api";
import { PageHeader, Card, H2, Button, Input, Banner, ErrorMsg, Empty, Spinner, ConfirmButton, useAsync } from "../ui"; import { todayIso } from "../catalog";

function Outcome({ o }: { o: any }) {
  return <div className="rounded-md bg-mist p-3 text-sm"><p className="font-medium">{o.condition}</p>
    {o.sufficient_data ? <><p>{Math.round(o.rate * 100)}% recovered or improved <span className="text-slate-600">(95% CI {Math.round(o.ci95[0] * 100)}–{Math.round(o.ci95[1] * 100)}%)</span></p>
      <div className="relative mt-2 h-2 rounded bg-slate-200" aria-hidden><div className="absolute h-2 rounded bg-teal-600/40" style={{ left: `${o.ci95[0] * 100}%`, width: `${(o.ci95[1] - o.ci95[0]) * 100}%` }} /><div className="absolute top-[-2px] h-3 w-1 rounded bg-teal-700" style={{ left: `${o.rate * 100}%` }} /></div></>
      : <p className="text-amber-800">Not shown: {o.suppressed_reason}.</p>}
    <p className="mt-1 text-xs text-slate-600">{o.sample_known_outcomes} known outcomes ({o.breakdown.recovered} recovered, {o.breakdown.improved} improved, {o.breakdown.ongoing} ongoing) · {o.unknown_outcomes} unknown · observed {o.observation_months} months{o.synthetic_demo_data ? " · synthetic demo data" : ""}</p>
    <p className="text-xs text-slate-500">{o.definition}</p></div>;
}
const Verified = ({ v }: { v: boolean }) => v ? <span className="inline-flex items-center gap-1 text-xs text-teal-700"><BadgeCheck className="h-4 w-4" aria-hidden />Credentials verified</span> : <span className="text-xs text-slate-600">Credentials not verified</span>;

export function DoctorDirectory() {
  const [f, setF] = useState({ specialty: "", location: "", accepting: "", min_experience: "" }); const [q, setQ] = useState(""); const [rank, setRank] = useState(""); const [view, setView] = useState<"list" | "rank">("list");
  const { data, error, loading } = useAsync(async () => {
    if (view === "rank") return f.specialty ? api(`/doctors-ranking?specialty=${encodeURIComponent(f.specialty)}${rank ? `&condition=${encodeURIComponent(rank)}` : ""}`) : null;
    return api<any[]>(`/doctors?${q}`);
  }, [q, view, rank, f.specialty]);
  const apply = (e: FormEvent) => { e.preventDefault(); setQ(new URLSearchParams(Object.entries(f).filter(([, v]) => v) as [string, string][]).toString()); };
  const docs: any[] = view === "rank" ? (data as any)?.results || [] : (data as any[]) || [];
  return <>
    <PageHeader title="Find a doctor" sub="Search by specialty, location and availability, or compare doctors in one specialty with a transparent score." />
    <Card className="mb-5"><form onSubmit={apply} className="grid gap-4 md:grid-cols-5">
      <Input label="Specialty" value={f.specialty} onChange={(e) => setF({ ...f, specialty: e.target.value })} /><Input label="Location" value={f.location} onChange={(e) => setF({ ...f, location: e.target.value })} />
      <Input label="Min. years" type="number" min={0} value={f.min_experience} onChange={(e) => setF({ ...f, min_experience: e.target.value })} />
      <label className="block text-sm font-medium">Availability<select className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm" value={f.accepting} onChange={(e) => setF({ ...f, accepting: e.target.value })}><option value="">Any</option><option value="true">Accepting patients</option></select></label>
      <div className="self-end"><Button type="submit" className="w-full">Search</Button></div></form>
      <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-line pt-4 text-sm">
        <Button variant={view === "list" ? "primary" : "secondary"} onClick={() => setView("list")}>Directory</Button><Button variant={view === "rank" ? "primary" : "secondary"} onClick={() => setView("rank")}>Compare in a specialty</Button>
        {view === "rank" && <div className="w-56"><Input label="Condition (optional)" value={rank} onChange={(e) => setRank(e.target.value)} placeholder="e.g. hypertension" /></div>}</div></Card>
    {view === "rank" && !f.specialty && <Banner>Enter a specialty above to compare doctors.</Banner>}
    {view === "rank" && (data as any)?.method && <div className="mb-4 space-y-3"><Banner title="How scores work">{(data as any).method} Weights: {Object.entries((data as any).weights).map(([k, v]) => `${k.replace(/_/g, " ")} ${v}`).join(", ")}.</Banner>
      {(data as any).synthetic_demo_data && <Banner tone="warn" title="Demonstration data">These doctors and statistics are fictional.</Banner>}</div>}
    <ErrorMsg msg={error} />
    {loading ? <Spinner /> : !docs.length ? (view === "list" || f.specialty) && <Empty>No doctors match these filters.</Empty> :
      <ul className="space-y-4">{docs.map((d) => <li key={d.doctor_id}><Card><div className="flex flex-wrap items-start justify-between gap-3"><div>
        <Link className="text-lg font-semibold text-brand-700 underline" to={`/app/doctors/${d.doctor_id}`}>{d.name}</Link>
        <p className="text-sm text-slate-700">{d.specialty} · {d.location || "Location not given"} · {d.years_experience ?? "?"} years · {d.accepting_patients ? "Accepting patients" : "Not accepting patients"}</p>
        <Verified v={d.credentials_verified} />{d.synthetic_demo_profile && <span className="ml-2 text-xs text-amber-800">Fictional demo profile</span>}</div>
        {d.score !== undefined && <div className="text-right text-sm"><p className="text-2xl font-semibold">{d.score}</p><p className="text-xs text-slate-600">of 100</p></div>}</div>
        {d.score_components && <p className="mt-2 text-xs text-slate-600">{Object.entries(d.score_components).map(([k, v]) => `${k.replace(/_/g, " ")}: ${v}`).join(" · ")}</p>}
        {d.outcome && <div className="mt-3"><Outcome o={d.outcome} /></div>}</Card></li>)}</ul>}
  </>;
}

function BookCard({ doctorId, accepting }: { doctorId: string; accepting: boolean }) {
  const [date, setDate] = useState(todayIso()); const slots = useAsync(() => api(`/doctors/${doctorId}/slots?date=${date}`), [doctorId, date]); const [slot, setSlot] = useState(""); const [reason, setReason] = useState(""); const [share, setShare] = useState(false);
  const [err, setErr] = useState<string | null>(null); const [ok, setOk] = useState<any>(null); const [busy, setBusy] = useState(false);
  async function book() { setErr(null); setBusy(true); try { setOk(await api("/appointments", { method: "POST", body: { doctor_id: doctorId, start: `${date}T${slot}`, reason: reason || undefined, share_record: share } })); setSlot(""); slots.reload(); } catch (x: any) { setErr(x.message); slots.reload(); } finally { setBusy(false); } }
  if (!accepting) return <Card><H2>Book an appointment</H2><Banner>This doctor isn’t accepting new appointments.</Banner></Card>;
  return <Card><H2>Book an appointment</H2><div className="max-w-xs"><Input label="Date" type="date" min={todayIso()} value={date} onChange={(e) => { setDate(e.target.value); setSlot(""); setOk(null); }} /></div>
    <p className="mt-3 text-sm font-medium">Available times</p>{slots.loading ? <Spinner /> : !slots.data?.slots.length ? <p className="text-sm text-slate-600">No free times on this date.</p> :
      <div role="radiogroup" aria-label="Available times" className="mt-1 grid grid-cols-3 gap-2 sm:grid-cols-4 md:grid-cols-6">{slots.data.slots.map((t: string) => <button key={t} role="radio" aria-checked={slot === t} onClick={() => setSlot(t)}
        className={`min-h-[44px] rounded-md border text-sm ${slot === t ? "border-brand-600 bg-brand-600 text-white" : "border-line bg-white hover:bg-mist"}`}>{t}</button>)}</div>}
    {slot && <div className="mt-4 space-y-3"><Input label="Reason for visit (optional)" value={reason} onChange={(e) => setReason(e.target.value)} />
      <label className="flex items-start gap-3 text-sm"><input type="checkbox" className="mt-0.5" checked={share} onChange={(e) => setShare(e.target.checked)} /><span>Share my record with this doctor so they can see my allergies and medicines. They can read it but not change it, and you can stop sharing any time.</span></label>
      <ErrorMsg msg={err} /><Button onClick={book} disabled={busy}>{busy ? "Booking…" : `Book ${date} at ${slot}`}</Button></div>}
    {!slot && <div className="mt-3"><ErrorMsg msg={err} /></div>}{ok && <div className="mt-3"><Banner tone="ok" title="Appointment booked">{ok.start_at.replace("T", " at ")}. {ok.record_shared ? "Your record is shared with this doctor." : "Your record is not shared with this doctor."} Times are the clinic’s local time.</Banner></div>}</Card>;
}
export function DoctorProfile() {
  const { id } = useParams(); const { user } = useAuth(); const { data, error, loading } = useAsync(() => api(`/doctors/${id}`), [id]);
  const consents = useAsync(() => user!.role === "patient" ? api<any[]>(`/patients/${user!.id}/consents`) : Promise.resolve([]), [id]); const [err, setErr] = useState<string | null>(null);
  if (loading || consents.loading) return <Spinner />; if (error || !data) return <ErrorMsg msg={error} />;
  const shared = (consents.data || []).some((c: any) => c.doctor_id === id);
  const toggle = async () => { setErr(null); try { await api(`/patients/${user!.id}/consents/${id}`, { method: shared ? "DELETE" : "POST" }); consents.reload(); } catch (x: any) { setErr(x.message); } };
  return <>
    <PageHeader title={data.name} sub={`${data.specialty} · ${data.location || "Location not given"}`} />
    <div className="space-y-5"><Card><Verified v={data.credentials_verified} />{data.synthetic_demo_profile && <p className="text-sm text-amber-800">Fictional demo profile.</p>}
      <dl className="mt-3 grid gap-2 text-sm md:grid-cols-2"><div><dt className="font-medium">Experience</dt><dd>{data.years_experience ?? "Not given"} years</dd></div><div><dt className="font-medium">Affiliation</dt><dd>{data.affiliation || "Not given"}</dd></div>
        <div><dt className="font-medium">Qualifications</dt><dd>{data.qualifications || "Not given"}</dd></div><div><dt className="font-medium">Availability</dt><dd>{data.accepting_patients ? "Accepting patients" : "Not accepting patients"}</dd></div></dl></Card>
      <Card><H2>Outcome statistics</H2>{data.outcomes.length ? <div className="space-y-3">{data.outcomes.map((o: any) => <Outcome key={o.condition} o={o} />)}</div> : <Empty>No outcome data for this doctor.</Empty>}</Card>
      {user!.role === "patient" && <BookCard doctorId={data.doctor_id} accepting={data.accepting_patients} />}
      {user!.role === "patient" && <Card><H2>Share your record</H2><p className="mb-3 text-sm text-slate-700">Sharing lets this doctor read your allergies, history and medicines. They can’t change them. You can stop sharing any time.</p><ErrorMsg msg={err} />
        {shared ? <ConfirmButton label="Stop sharing" message="Stop sharing with this doctor?" onConfirm={toggle} /> : <Button onClick={toggle}>Share my record with this doctor</Button>}</Card>}</div></>;
}
