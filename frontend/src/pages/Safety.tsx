import { useState, FormEvent } from "react"; import { useAuth } from "../auth"; import { api } from "../api";
import { PageHeader, Card, H2, Button, Banner, ErrorMsg, Empty, fmt } from "../ui"; import { DrugPicker, NO_DRUG, DrugChoice, hasChoice, choiceBody } from "../DrugPicker";
const sev: Record<string, string> = { critical: "border-red-400 bg-red-50 text-red-900", high: "border-orange-300 bg-orange-50 text-orange-900", major: "border-orange-300 bg-orange-50 text-orange-900",
  moderate: "border-amber-300 bg-amber-50 text-amber-900", unknown: "border-slate-300 bg-slate-50 text-slate-800" };
const label: Record<string, string> = { allergy: "Recorded allergy", allergy_class: "Allergy in the same drug class", interaction: "Possible interaction", duplicate_ingredient: "Same active ingredient", prior_adverse_reaction: "Earlier reaction",
  unrecognized_medication: "Medicine not recognised: not checked", unchecked_allergy: "Allergy couldn’t be checked", unchecked_active_medication: "A current medicine couldn’t be checked", no_allergy_data: "No allergy data on file" };
export default function Safety() {
  const { user } = useAuth(); const [med, setMed] = useState<DrugChoice>(NO_DRUG); const [res, setRes] = useState<any>(null); const [prev, setPrev] = useState<any[]>([]); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  async function run(e: FormEvent) {
    e.preventDefault(); setErr(null); setRes(null);
    if (!hasChoice(med)) { setErr("Pick a medicine from the list (or choose “use as plain text” if it isn’t there)."); return; }
    setBusy(true);
    try {
      const term = med.drug ? med.drug.ingredients[0]?.name || med.drug.name : med.custom;   // history: anything with the same first ingredient, not only the same brand
      const [r, p] = await Promise.all([api(`/patients/${user!.id}/medication-safety`, { method: "POST", body: choiceBody(med) }), api<any[]>(`/patients/${user!.id}/prescriptions?q=${encodeURIComponent(term)}&include_history=true`)]);
      setRes(r); setPrev(p);
    } catch (x: any) { setErr(x.message); } finally { setBusy(false); }
  }
  return <>
    <PageHeader title="Medication safety check" sub="Check a medicine against your allergies, earlier reactions and current medicines. This tool never prescribes, starts or stops anything." />
    <Card className="mb-5"><form onSubmit={run} className="flex flex-wrap items-end gap-3"><div className="min-w-64 flex-1"><DrugPicker label="Medicine name" allowCustom includeDiscontinued value={med} onChange={setMed} /></div><Button type="submit" disabled={busy}>{busy ? "Checking…" : "Check medicine"}</Button></form></Card>
    <ErrorMsg msg={err} />
    {res && <div className="space-y-5">
      <Card><H2>Results for {res.candidate.input}</H2>
        <p className="mb-3 text-sm text-slate-700">{res.candidate.match === "unrecognized" ? "Not recognised, so no safety rules could be applied." : `Recognised as ${(res.candidate.ingredients || [res.candidate.ingredient]).join(" + ")}${res.candidate.classes?.length ? ` (${res.candidate.classes.join(", ")} class)` : res.candidate.class ? ` (${res.candidate.class} class)` : ""}.${res.candidate.match === "normalised" ? " Matched after ignoring strength or form words; confirm this is the medicine you meant." : ""}${res.candidate.match === "partial" ? ` Part of the name was NOT recognised (${(res.candidate.unrecognised_parts || []).join(", ")}) and was not checked.` : ""}`}
          {" "}Checked against {res.inputs_considered.allergies_on_file} allergies and {res.inputs_considered.active_medications} current medicines.</p>
        {res.warnings.length ? <ul className="space-y-3">{res.warnings.map((w: any, i: number) => <li key={i} className={`rounded-lg border p-4 text-sm ${sev[w.severity] || sev.unknown}`}>
          <p className="font-semibold">{label[w.type] || w.type} <span className="font-normal">· severity {w.severity} · {w.match} match</span></p><p className="mt-1">{w.reason}</p><p className="mt-1 text-xs opacity-80">Source: {w.source}</p></li>)}</ul>
          : <Banner tone="info" title="No warnings found in the available data">That does not mean this medicine is safe for you.</Banner>}
      </Card>
      <Card><H2>Your history with this medicine</H2>{prev.length ? <ul className="space-y-3 text-sm">{prev.map((p) => <li key={p.id} className="rounded-md bg-mist p-3"><p className="font-medium">{p.medication}{p.reason ? ` for ${p.reason}` : ""}</p>
        <p>{fmt(p.start_date)} to {p.end_date ? fmt(p.end_date) : "ongoing"} · outcome: {p.reported_effect || "not recorded"} · side effects: {p.side_effects || "none recorded"}</p></li>)}</ul> : <Empty>Nothing in your history matches this name.</Empty>}
        <div className="mt-3"><Banner>Past relief doesn’t show this medicine suits your current condition. Talk to a clinician or pharmacist before using it.</Banner></div></Card>
      <Banner tone="warn" title={`Reference data: ${res.reference.name} (${res.reference.version})`}>{res.reference.source}. It is not a complete drug database. {res.disclaimer}</Banner>
    </div>}
  </>;
}
