import { ReactNode, useState, FormEvent } from "react";
import { useAuth } from "../auth"; import { api } from "../api";
import { DrugPicker, DrugChoice, NO_DRUG, hasChoice, choiceBody } from "../DrugPicker"; import { PageHeader, Card, Button, Input, Select, Empty, Spinner, ErrorMsg, ConfirmButton, Provenance, useAsync, fmt, Banner } from "../ui";

type Field = { name: string; label: string; type?: "text" | "date" | "checkbox" | "drug" | string; options?: string[]; required?: boolean };
function Crud({ path, title, sub, fields, render, empty, extra }: { path: string; title: string; sub: string; fields: Field[]; render: (r: any) => ReactNode; empty: string; extra?: ReactNode }) {
  const { user } = useAuth(); const pid = user!.id;
  const [history, setHistory] = useState(false); const [q, setQ] = useState("");
  const { data, error, loading, reload } = useAsync(() => api<any[]>(`/patients/${pid}/${path}?include_history=${history}&limit=200${q ? `&q=${encodeURIComponent(q)}` : ""}`), [history, q]);
  const [form, setForm] = useState<any>({}); const [adding, setAdding] = useState(false); const [err, setErr] = useState<string | null>(null);
  async function add(e: FormEvent) {
    e.preventDefault(); setErr(null);
    const body: any = {}; fields.forEach((f) => { const v = form[f.name]; if (f.type === "drug" || v === "" || v === undefined) return; body[f.name] = f.type === "checkbox" ? !!v : v; });
    const drugField = fields.find((f) => f.type === "drug");
    if (drugField) { const c: DrugChoice = form[drugField.name]; if (!hasChoice(c)) { setErr("Pick a medicine from the list (or choose “use as plain text” if it isn’t there)."); return; } Object.assign(body, choiceBody(c)); }
    fields.filter((f) => f.type === "checkbox").forEach((f) => (body[f.name] = !!form[f.name]));
    try { await api(`/patients/${pid}/${path}`, { method: "POST", body }); setForm({}); setAdding(false); reload(); } catch (x: any) { setErr(x.message); }
  }
  async function retire(id: string) { try { await api(`/patients/${pid}/${path}/${id}`, { method: "DELETE" }); reload(); } catch (x: any) { setErr(x.message); } }
  return <>
    <PageHeader title={title} sub={sub} action={<Button onClick={() => setAdding(!adding)}>{adding ? "Close form" : "Add entry"}</Button>} />
    {adding && <Card className="mb-5"><form onSubmit={add} className="grid gap-4 md:grid-cols-2">
      {fields.map((f) => f.type === "drug" ? <div key={f.name} className="md:col-span-2"><DrugPicker label={f.label} allowCustom includeDiscontinued value={form[f.name] || NO_DRUG} onChange={(c) => setForm({ ...form, [f.name]: c })} /></div> : f.options ? <Select key={f.name} label={f.label} value={form[f.name] || ""} onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}><option value="">Select…</option>{f.options.map((o) => <option key={o}>{o}</option>)}</Select>
        : f.type === "checkbox" ? <label key={f.name} className="flex items-center gap-2 self-end text-sm"><input type="checkbox" checked={!!form[f.name]} onChange={(e) => setForm({ ...form, [f.name]: e.target.checked })} />{f.label}</label>
        : <Input key={f.name} label={f.label} type={f.type || "text"} required={f.required} value={form[f.name] || ""} onChange={(e) => setForm({ ...form, [f.name]: e.target.value })} />)}
      <div className="md:col-span-2"><ErrorMsg msg={err} /><Button type="submit" className="mt-2">Save entry</Button>
        <p className="mt-2 text-xs text-slate-500">Entries you add are marked “reported by you” until a clinician confirms them.</p></div></form></Card>}
    {extra}
    <div className="mb-4 flex flex-wrap items-center gap-4">
      {path === "prescriptions" && <div className="w-64"><Input label="Search medicines" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Name or ingredient, e.g. paracetamol" /></div>}
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={history} onChange={(e) => setHistory(e.target.checked)} />Include removed entries</label></div>
    <ErrorMsg msg={error || (adding ? null : err)} />
    {loading ? <Spinner /> : !data?.length ? <Empty>{empty}</Empty> :
      <ul className="space-y-3">{data.map((r) => <li key={r.id}><Card className={r.superseded_at ? "opacity-60" : ""}>
        <div className="flex flex-wrap items-start justify-between gap-3"><div className="space-y-1">{render(r)}
          <div className="flex flex-wrap items-center gap-2 pt-1"><Provenance p={r.provenance} verified={r.verified} />{r.superseded_at && <span className="text-xs text-slate-600">Removed {fmt(r.superseded_at)} (kept in history)</span>}<span className="text-xs text-slate-500">Added {fmt(r.created_at)}</span></div></div>
          {!r.superseded_at && r.provenance !== "clinician_confirmed" && <ConfirmButton label="Remove" message="Remove this entry? It stays in your history." onConfirm={() => retire(r.id)} />}</div></Card></li>)}</ul>}
  </>;
}
export const Allergies = () => <Crud path="allergies" title="Allergies and adverse reactions" sub="Medicines and substances you react to. The medication safety check uses this list, so keep it complete."
  fields={[{ name: "substance", label: "Substance or medicine", required: true }, { name: "severity", label: "Severity", options: ["mild", "moderate", "severe", "unknown"] }, { name: "reaction", label: "What happened" }]}
  empty="No allergies recorded. If you have none, that’s fine, but an empty list is also what the safety check sees when nothing has been entered." render={(r) =>
    <><p className="font-semibold">{r.substance}</p><p className="text-sm text-slate-700">Severity: {r.severity}{r.reaction ? ` · ${r.reaction}` : ""}</p></>} />;
export const Diagnoses = () => <Crud path="diagnoses" title="Medical history" sub="Diagnoses and conditions, with your own notes."
  fields={[{ name: "name", label: "Condition", required: true }, { name: "notes", label: "Notes" }]} empty="No conditions recorded yet. Add one with the button above." render={(r) =>
    <><p className="font-semibold">{r.name}</p>{r.notes && <p className="text-sm text-slate-700">{r.notes}</p>}</>} />;
export const Medications = () => <Crud path="prescriptions" title="Medication history" sub="Medicines and treatments you’ve used, why you used them, and what happened. Newest first."
  fields={[{ name: "medication", label: "Medicine or treatment", type: "drug", required: true }, { name: "reason", label: "Reason for use" }, { name: "dosage", label: "Dosage (if documented)" },
    { name: "start_date", label: "Start date", type: "date" }, { name: "end_date", label: "End date", type: "date" }, { name: "reported_effect", label: "How well did it work?", options: ["helped a lot", "helped somewhat", "no effect", "made things worse"] },
    { name: "side_effects", label: "Side effects" }, { name: "prescribed_by_clinician", label: "A clinician prescribed this", type: "checkbox" }]}
  extra={<div className="mb-4"><Banner>Past relief doesn’t show a medicine is right for what you have now. Use this history to inform a conversation with your clinician.</Banner></div>}
  empty="No medicines recorded yet." render={(r) => <>
    <p className="font-semibold">{r.medication}{r.dosage ? ` · ${r.dosage}` : ""}</p>
    {r.ingredients?.length ? <p className="text-sm text-slate-600">Contains: {r.ingredients.map((i: any) => i.strength ? `${i.name} (${i.strength})` : i.name).join(" + ")}</p>
      : !r.drug_id && <p className="text-xs text-amber-800">Typed as plain text: not checked for safety by ingredient.</p>}
    <p className="text-sm text-slate-700">{r.reason ? `For ${r.reason}. ` : ""}{fmt(r.start_date)} to {r.end_date ? fmt(r.end_date) : "ongoing"} · {r.prescribed_by_clinician ? "Prescribed by a clinician" : "Not prescribed"}</p>
    <p className="text-sm text-slate-700">{r.reported_effect ? `Effect: ${r.reported_effect}. ` : "Effect not recorded. "}{r.side_effects ? `Side effects: ${r.side_effects}.` : ""}</p>
    {r.prescriber_name && <p className="text-sm text-teal-700">Prescribed in this app by {r.prescriber_name}{r.frequency ? ` · ${r.frequency}` : ""}{r.duration_days ? ` for ${r.duration_days} days` : ""}</p>}{r.instructions && <p className="text-sm">Instructions: {r.instructions}</p>}</>} />;
