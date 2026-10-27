import { useState } from "react"; import { Link } from "react-router-dom"; import { api } from "../api"; import { useAuth } from "../auth"; import { nowClinicIso } from "../catalog";
import { PageHeader, Card, H2, Button, ConfirmButton, Empty, Spinner, ErrorMsg, Banner, useAsync, fmtDT } from "../ui";
export default function Appointments() {
  const { user } = useAuth(); const { data, error, loading, reload } = useAsync(() => api<any[]>("/appointments"), []); const [err, setErr] = useState<string | null>(null);
  const set = async (id: string, status: string) => { setErr(null); try { await api(`/appointments/${id}`, { method: "PATCH", body: { status } }); reload(); } catch (x: any) { setErr(x.message); } };
  const now = nowClinicIso(); const up = (data || []).filter((a) => a.status === "booked" && a.start_at >= now); const rest = (data || []).filter((a) => !up.includes(a)).reverse();
  const doctor = user!.role === "doctor";
  const Row = ({ a }: { a: any }) => <li><Card><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="font-semibold">{fmtDT(a.start_at)}</p>
    <p className="text-sm text-slate-700">{doctor ? a.patient_name : a.doctor_name}{a.reason ? ` · ${a.reason}` : ""}</p><p className="text-xs text-slate-600">Status: {a.status}{a.record_shared ? " · record shared" : ""}</p></div>
    {a.status === "booked" && <div className="flex flex-wrap gap-2">{doctor && a.record_shared && <Link className="inline-flex min-h-[44px] items-center rounded-md border border-line px-4 text-sm" to={`/app/patients/${a.patient_id}`}>Open record</Link>}
      {doctor && <Button variant="secondary" onClick={() => set(a.id, "completed")}>Mark completed</Button>}<ConfirmButton label="Cancel" message="Cancel this appointment?" onConfirm={() => set(a.id, "cancelled")} /></div>}</div></Card></li>;
  return <>
    <PageHeader title="Appointments" sub={doctor ? "Your booked consultations." : "Your upcoming and past consultations. Book from a doctor’s profile."} action={!doctor && <Link className="inline-flex min-h-[44px] items-center rounded-md bg-brand-600 px-4 text-sm font-medium text-white" to="/app/doctors">Find a doctor</Link>} />
    <ErrorMsg msg={error || err} />{loading ? <Spinner /> : <div className="space-y-6">
      <section><H2>Upcoming</H2>{up.length ? <ul className="space-y-3">{up.map((a) => <Row key={a.id} a={a} />)}</ul> : <Empty>No upcoming appointments.</Empty>}</section>
      {rest.length > 0 && <section><H2>Past and cancelled</H2><ul className="space-y-3">{rest.map((a) => <Row key={a.id} a={a} />)}</ul></section>}
      <Banner>Times are in the clinic’s local time. This app does not send reminders yet.</Banner></div>}</>;
}
