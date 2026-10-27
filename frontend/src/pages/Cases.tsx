import { useState, FormEvent } from "react"; import { api } from "../api";
import { PageHeader, Card, Button, Input, Banner, ErrorMsg, Empty } from "../ui";
export default function Cases() {
  const [f, setF] = useState({ symptom: "", diagnosis: "", age_band: "" }); const [res, setRes] = useState<any>(null); const [err, setErr] = useState<string | null>(null);
  async function run(e: FormEvent) { e.preventDefault(); setErr(null); const qs = new URLSearchParams(Object.entries(f).filter(([, v]) => v) as [string, string][]);
    try { setRes(await api(`/similar-cases?${qs}`)); } catch (x: any) { setErr(x.message); } }
  return <>
    <PageHeader title="Similar cases" sub="Anonymised cases that look like yours. They’re for background reading and don’t predict what will work for you." />
    <div className="mb-5"><Banner tone="warn" title="Demonstration data">All cases here are synthetic. No real patient information is shown.</Banner></div>
    <Card className="mb-5"><form onSubmit={run} className="grid gap-4 md:grid-cols-4"><Input label="Symptom" value={f.symptom} onChange={(e) => setF({ ...f, symptom: e.target.value })} />
      <Input label="Diagnosis" value={f.diagnosis} onChange={(e) => setF({ ...f, diagnosis: e.target.value })} /><Input label="Age band" placeholder="e.g. 30-39" value={f.age_band} onChange={(e) => setF({ ...f, age_band: e.target.value })} />
      <div className="self-end"><Button type="submit" className="w-full">Find cases</Button></div></form></Card>
    <ErrorMsg msg={err} />
    {res && (!res.results.length ? <Empty>No matching cases. Try fewer filters.</Empty> : <ul className="space-y-4">{res.results.map((c: any) => <li key={c.case_ref}><Card>
      <p className="font-semibold">{c.summary}</p>{c.history && <p className="text-sm">History: {c.history}</p>}
      <p className="mt-2 text-sm"><b>Treatment in this case:</b> {c.treatment_used}</p><p className="text-sm"><b>Recorded outcome:</b> {c.recorded_outcome}{c.followup_months ? ` after ${c.followup_months} months` : " (follow-up unknown)"}</p>
      <p className="mt-2 text-sm text-slate-700">Similar: {c.similarities.join(", ") || "none matched on the fields you gave"} · Different: {c.differences.join(", ") || "none noted"}</p>
      <p className="mt-2 text-xs text-slate-600">Source: {c.provenance} data. {c.limitations.join(" ")}</p></Card></li>)}</ul>)}
    {res && <p className="mt-4 text-sm text-slate-600">{res.disclaimer}</p>}
  </>;
}
