import { Link } from "react-router-dom"; import { Plus, Activity, Stethoscope, ClipboardList } from "lucide-react";
import { useAuth } from "../auth"; import { api } from "../api";
import { todayIso } from "../catalog"; import { PageHeader, Card, H2, Spinner, ErrorMsg, Empty, Banner, useAsync, Provenance, fmt } from "../ui";
export default function Dashboard() {
  const { user } = useAuth(); const p = user!.id;
  const { data, error, loading } = useAsync(async () => {
    const [a, d, m, ap, lr] = await Promise.all([api<any[]>(`/patients/${p}/allergies`), api<any[]>(`/patients/${p}/diagnoses`), api<any[]>(`/patients/${p}/prescriptions`), api<any[]>("/appointments"), api<any[]>(`/patients/${p}/lab-reports`)]);
    return { a, d, m, ap, lr };
  }, []);
  if (loading) return <Spinner />; if (error || !data) return <ErrorMsg msg={error} />;
  const { a, d, m, ap, lr } = data; const active = m.filter((x) => !x.end_date || x.end_date >= todayIso()); const upcoming = ap.filter((x) => x.status === "booked" && x.start_at >= new Date().toISOString().slice(0, 16)).slice(0, 3); const flagged = lr.filter((r) => r.abnormal_count > 0); const unverified = [...a, ...d, ...m].filter((x) => !x.verified).length;
  const recent = [...a, ...d, ...m].sort((x, y) => y.created_at.localeCompare(x.created_at)).slice(0, 5);
  return <>
    <PageHeader title={`Hello, ${user!.name.split(" ")[0]}`} sub="Here’s what’s on your record." />
    <div className="mb-5 space-y-3">
      {!a.length && <Banner tone="warn" title="No allergies on file">Add your allergies, or note that you have none. Medication checks are less reliable without this.</Banner>}
      {flagged.length > 0 && <Banner tone="warn" title="Lab results to review">{flagged.map((r) => r.title).join(", ")}: some values are outside the lab’s range. <Link className="underline" to="/app/lab-reports">View reports</Link> and discuss them with your doctor.</Banner>}
      {unverified > 0 && <Banner>{unverified} {unverified === 1 ? "entry is" : "entries are"} reported by you and not yet confirmed by a clinician.</Banner>}
    </div>
    <div className="mb-6 grid grid-cols-2 gap-3 text-sm md:flex md:flex-wrap">
      {[["/app/medications", Plus, "Add a medicine"], ["/app/symptoms", Activity, "Symptom guidance"], ["/app/diagnoses", ClipboardList, "View medical history"], ["/app/doctors", Stethoscope, "Book a doctor"], ["/app/labs", Plus, "Book a lab test"]].map(([to, Icon, label]: any) =>
        <Link key={to} to={to} className="inline-flex min-h-[44px] items-center justify-center gap-2 rounded-md border border-line bg-white px-3 py-2 text-center font-medium md:justify-start md:px-4 hover:bg-brand-50"><Icon className="h-4 w-4 text-teal-600" aria-hidden />{label}</Link>)}</div>
    <div className="grid gap-5 md:grid-cols-2">
      <Card><H2>Allergies</H2>{a.length ? <ul className="space-y-2">{a.map((x) => <li key={x.id} className="flex items-center justify-between rounded-md bg-red-50 px-3 py-2 text-sm"><span className="font-medium text-red-900">{x.substance}</span><span className="text-red-800">{x.severity}</span></li>)}</ul> : <Empty>None recorded.</Empty>}</Card>
      <Card><H2>Current medicines</H2>{active.length ? <ul className="space-y-2 text-sm">{active.map((x) => <li key={x.id}><span className="font-medium">{x.medication}</span>{x.dosage ? ` · ${x.dosage}` : ""}{x.reason ? ` · for ${x.reason}` : ""}</li>)}</ul> : <Empty>No ongoing medicines recorded.</Empty>}</Card>
      <Card><H2>Conditions</H2>{d.length ? <ul className="space-y-1 text-sm">{d.map((x) => <li key={x.id}>{x.name}</li>)}</ul> : <Empty>None recorded.</Empty>}</Card>
      <Card><H2>Upcoming appointments</H2>{upcoming.length ? <ul className="space-y-2 text-sm">{upcoming.map((x) => <li key={x.id}><span className="font-medium">{new Date(x.start_at).toLocaleString(undefined, { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" })}</span> · {x.doctor_name}</li>)}</ul> : <Empty>None booked. <Link className="underline" to="/app/doctors">Find a doctor</Link>.</Empty>}</Card>
      <Card><H2>Latest lab reports</H2>{lr.length ? <ul className="space-y-2 text-sm">{lr.slice(0, 3).map((r) => <li key={r.id}><Link className="font-medium underline" to="/app/lab-reports">{r.title}</Link> · {fmt(r.reported_on)}{r.abnormal_count ? ` · ${r.abnormal_count} outside range` : ""}</li>)}</ul> : <Empty>No lab reports yet.</Empty>}</Card>
      <Card><H2>Recent updates</H2>{recent.length ? <ul className="space-y-2 text-sm">{recent.map((x) => <li key={x.id} className="flex flex-wrap items-center gap-2"><span>{x.substance || x.name || x.medication}</span><Provenance p={x.provenance} verified={x.verified} /><span className="text-slate-500">{fmt(x.created_at)}</span></li>)}</ul> : <Empty>Nothing yet.</Empty>}</Card>
    </div>
  </>;
}
