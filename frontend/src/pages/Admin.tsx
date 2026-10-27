import { useState } from "react"; import { api } from "../api";
import { PageHeader, Card, Button, Spinner, ErrorMsg, Empty, useAsync, Banner } from "../ui";
export default function Admin() {
  const { data, error, loading, reload } = useAsync(() => api<any[]>("/doctors?limit=100"), []); const [err, setErr] = useState<string | null>(null);
  const set = async (id: string, v: boolean) => { setErr(null); try { await api(`/admin/doctors/${id}/verify?verified=${v}`, { method: "PATCH" }); reload(); } catch (x: any) { setErr(x.message); } };
  return <>
    <PageHeader title="Credential review" sub="Verify doctors’ credentials against an authoritative source before marking them verified." />
    <div className="mb-4"><Banner>Administrators can verify doctors. They cannot read patient medical records.</Banner></div><ErrorMsg msg={error || err} />
    {loading ? <Spinner /> : !data?.length ? <Empty>No doctor profiles yet.</Empty> : <ul className="space-y-3">{data.map((d) => <li key={d.doctor_id}><Card className="flex flex-wrap items-center justify-between gap-3">
      <span><b>{d.name}</b> · {d.specialty} · {d.credentials_verified ? "Verified" : "Not verified"}{d.synthetic_demo_profile ? " · fictional demo" : ""}</span>
      <Button variant={d.credentials_verified ? "secondary" : "primary"} onClick={() => set(d.doctor_id, !d.credentials_verified)}>{d.credentials_verified ? "Remove verification" : "Mark verified"}</Button></Card></li>)}</ul>}</>;
}
