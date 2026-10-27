import { useState, FormEvent } from "react"; import { Link } from "react-router-dom"; import { useAuth } from "../auth"; import { api } from "../api";
import { PageHeader, Card, H2, Empty, Spinner, ErrorMsg, ConfirmButton, Banner, Button, Input, useAsync, fmt, fmtDT } from "../ui";

function AccessLog({ pid }: { pid: string }) {
  const { data, error, loading } = useAsync(() => api<any>(`/patients/${pid}/access-log`), []);
  return <Card><H2>Access log</H2><p className="mb-3 text-sm text-slate-600">Who else has looked at your record, taken from the system’s audit log. Your own activity is not listed.</p>
    <ErrorMsg msg={error} />{loading ? <Spinner /> : !data?.entries?.length ? <Empty>Nobody else has accessed your record.</Empty> :
      <ul className="divide-y divide-line text-sm">{data.entries.map((e: any, i: number) => <li key={i} className="py-2"><b>{e.who}</b>{e.role ? ` (${e.role})` : ""}: {e.what}<span className="block text-xs text-slate-500">{fmtDT(e.at)}</span></li>)}</ul>}</Card>;
}

function Sessions({ logout }: { logout: () => void }) {
  const { data, error, loading, reload } = useAsync(() => api<any>("/auth/sessions"), []); const [err, setErr] = useState<string | null>(null);
  const all = async () => { try { await api("/auth/logout-all", { method: "POST" }); logout(); } catch (x: any) { setErr(x.message); } };
  return <Card><H2>Signed-in devices</H2><ErrorMsg msg={error || err} />
    {loading ? <Spinner /> : <p className="mb-3 text-sm">{data?.active_sessions?.length ?? 0} active session(s). {data?.note}</p>}
    <div className="flex gap-3"><ConfirmButton label="Log out everywhere" message="Sign out on all devices, including this one?" onConfirm={all} /><Button variant="secondary" onClick={reload}>Refresh</Button></div></Card>;
}

function ChangePassword({ logout }: { logout: () => void }) {
  const [cur, setCur] = useState(""); const [nw, setNw] = useState(""); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const submit = async (e: FormEvent) => { e.preventDefault(); setErr(null); setBusy(true);
    try { await api("/auth/change-password", { method: "POST", body: { current_password: cur, new_password: nw } }); logout(); } catch (x: any) { setErr(x.message); } finally { setBusy(false); } };
  return <Card><H2>Change password</H2><form onSubmit={submit} className="max-w-sm space-y-3"><ErrorMsg msg={err} />
    <Input label="Current password" type="password" autoComplete="current-password" required value={cur} onChange={(e) => setCur(e.target.value)} />
    <Input label="New password" type="password" autoComplete="new-password" minLength={10} required hint="At least 10 characters. You will be signed out everywhere afterwards." value={nw} onChange={(e) => setNw(e.target.value)} />
    <Button type="submit" disabled={busy}>{busy ? "Saving…" : "Change password"}</Button></form></Card>;
}

function ExportData() {
  const [err, setErr] = useState<string | null>(null);
  const run = async () => { setErr(null); try {
    const data = await api<any>("/me/export"); const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
    const a = document.createElement("a"); a.href = url; a.download = "healthvault-export.json"; a.click(); URL.revokeObjectURL(url);
  } catch (x: any) { setErr(x.message); } };
  return <Card><H2>Download your data</H2><ErrorMsg msg={err} /><p className="mb-3 text-sm">A JSON file with everything stored about you. (A PDF version is not built yet.)</p><Button variant="secondary" onClick={run}>Download JSON</Button></Card>;
}

function DeleteAccount({ logout }: { logout: () => void }) {
  const [pw, setPw] = useState(""); const [conf, setConf] = useState(""); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false); const [done, setDone] = useState<any>(null);
  const submit = async (e: FormEvent) => { e.preventDefault(); setErr(null); setBusy(true);
    try { setDone(await api("/me", { method: "DELETE", body: { password: pw, confirm: conf } })); } catch (x: any) { setErr(x.message); } finally { setBusy(false); } };
  if (done) return <Card><H2>Account deleted</H2><p className="mb-2 text-sm">Your account was anonymised and signed out.</p>
    <p className="mb-3 text-sm">Kept in anonymised form: {Object.entries(done.retained_anonymised || {}).map(([k, v]) => `${k} ${v}`).join(", ") || "nothing"}. {done.note}</p><Button onClick={logout}>Continue</Button></Card>;
  return <Card><H2>Delete account</H2>
    <Banner tone="warn" title="This cannot be undone">Records you entered yourself are erased. Records confirmed by a clinician, lab-issued reports, past appointments and the audit log are kept without your name or email, because clinical records may have to be retained. The retention rules are still awaiting legal review.</Banner>
    <form onSubmit={submit} className="mt-3 max-w-sm space-y-3"><ErrorMsg msg={err} />
      <Input label="Password" type="password" autoComplete="current-password" required value={pw} onChange={(e) => setPw(e.target.value)} />
      <Input label="Type DELETE to confirm" required value={conf} onChange={(e) => setConf(e.target.value)} />
      <Button type="submit" variant="danger" disabled={busy || conf !== "DELETE"}>{busy ? "Deleting…" : "Delete my account"}</Button></form></Card>;
}

export default function SettingsPage() {
  const { user, logout } = useAuth(); const isPatient = user!.role === "patient";
  const { data, error, loading, reload } = useAsync(() => isPatient ? api<any[]>(`/patients/${user!.id}/consents`) : Promise.resolve([] as any[]), []); const [err, setErr] = useState<string | null>(null);
  const revoke = async (id: string) => { try { await api(`/patients/${user!.id}/consents/${id}`, { method: "DELETE" }); reload(); } catch (x: any) { setErr(x.message); } };
  const revokeAll = async () => { try { await api(`/patients/${user!.id}/revoke-all-sharing`, { method: "POST" }); reload(); } catch (x: any) { setErr(x.message); } };
  return <>
    <PageHeader title="Privacy and account" sub="You decide who can read your record." />
    <div className="space-y-5">
      {isPatient && <Card><H2>Who can see your record</H2><ErrorMsg msg={error || err} />
        {loading ? <Spinner /> : !data?.length ? <Empty>No one. Open a doctor’s profile in <Link className="underline" to="/app/doctors">Find a doctor</Link> to share.</Empty> :
          <><ul className="space-y-3">{data.map((c) => <li key={c.doctor_id} className="flex flex-wrap items-center justify-between gap-3 text-sm"><span><b>{c.doctor_name}</b> · since {fmt(c.granted_at)} · read-only</span><ConfirmButton label="Stop sharing" message="Stop sharing?" onConfirm={() => revoke(c.doctor_id)} /></li>)}</ul>
          <div className="mt-4"><ConfirmButton label="Stop sharing with everyone" message="Revoke every share of your record and lab reports?" onConfirm={revokeAll} /></div></>}</Card>}
      {isPatient && <AccessLog pid={user!.id} />}
      <Card><H2>Account</H2><p className="text-sm">{user!.name}</p></Card>
      <ChangePassword logout={logout} /><Sessions logout={logout} /><ExportData />
      {isPatient && <DeleteAccount logout={logout} />}
      <Banner tone="warn" title="Not available yet in this prototype">Password reset by email, email verification, two-factor sign-in and a PDF export are not built. Nothing on this screen implies they exist.</Banner></div></>;
}
