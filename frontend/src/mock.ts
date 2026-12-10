// In-browser demo backend for preview mode. Mirrors the real API's contracts and safety rules; all data is synthetic.
const iso = (d = 0) => new Date(Date.now() - d * 864e5).toISOString(); const day = (d: number) => iso(d).slice(0, 10);
let n = 100; const nid = () => `id${++n}`; const wait = () => new Promise((r) => setTimeout(r, 120));
const users: any[] = [["p1", "demo.patient@example.test", "patient", "Demo Patient (synthetic)"], ["a1", "demo.admin@example.test", "admin", "Demo Admin (synthetic)"],
  ["d1", "alder@example.test", "doctor", "Dr. Demo Alder (fictional)"], ["d2", "birch@example.test", "doctor", "Dr. Demo Birch (fictional)"], ["d3", "cedar@example.test", "doctor", "Dr. Demo Cedar (fictional)"]]
  .map(([id, email, role, name]) => ({ id, email, role, name, password: "demo-password-123" }));
const rec = (pid: string, o: any) => ({ id: nid(), patient_id: pid, provenance: "patient_reported", verified: false, created_at: iso(5), superseded_at: null, ...o });
const db: Record<string, any[]> = {
  allergies: [rec("p1", { substance: "penicillin", severity: "severe", reaction: "rash and swelling", provenance: "clinician_confirmed", verified: true }), rec("p1", { substance: "latex", severity: "mild", reaction: null })],
  diagnoses: [rec("p1", { name: "Hypertension", notes: "Diagnosed 2021, monitored annually.", provenance: "clinician_confirmed", verified: true }), rec("p1", { name: "Seasonal allergic rhinitis", notes: null })],
  prescriptions: [rec("p1", { medication: "ramipril", reason: "blood pressure", dosage: "5 mg daily", start_date: day(900), end_date: null, prescribed_by_clinician: true, reported_effect: "helped somewhat", side_effects: null, provenance: "clinician_confirmed", verified: true }),
    rec("p1", { medication: "paracetamol", reason: "headache", dosage: "500 mg", start_date: day(60), end_date: day(58), prescribed_by_clinician: false, reported_effect: "helped a lot", side_effects: null }),
    rec("p1", { medication: "ibuprofen", reason: "back pain", dosage: null, start_date: day(300), end_date: day(290), prescribed_by_clinician: false, reported_effect: "helped somewhat", side_effects: "stomach upset" })] };
const profiles: any[] = [["d1", "cardiology", 15, "Demo City", true], ["d2", "cardiology", 6, "Demo City", true], ["d3", "cardiology", 22, "Demo Town", false]]
  .map(([user_id, specialty, years_experience, location, ok]) => ({ user_id, specialty, years_experience, location, accepting_patients: ok, credentials_verified: user_id !== "d3", qualifications: "Fictional demo profile", affiliation: "Demo General Hospital", is_synthetic: true }));
const stats: any[] = [["d1", 120, 60, 20, 10, 24], ["d2", 8, 4, 3, 2, 12], ["d3", 60, 30, 10, 5, 36]].map(([doctor_id, r, i, o, u, m]) => ({ doctor_id, condition: "hypertension", n_recovered: r, n_improved: i, n_ongoing: o, n_unknown: u, observation_months: m, is_synthetic: true }));
const consents: any[] = [{ patient_id: "p1", doctor_id: "d1", granted_at: iso(10), revoked: false }];
const cases: any[] = [["recurrent headaches and dizziness", "hypertension", "50-59", "none", "lifestyle changes + ACE inhibitor (synthetic)", "improved", 12], ["sore throat and fever", "viral pharyngitis", "20-29", null, "rest and fluids (synthetic)", "recovered", 1],
  ["headaches", "tension headache", "30-39", null, "paracetamol and sleep hygiene (synthetic)", "improved", 3], ["headaches with blurred vision", "hypertension", "40-49", "family history of heart disease", "calcium channel blocker (synthetic)", "improved", 6],
  ["persistent cough", "post-viral cough", "30-39", null, "observation only (synthetic)", "recovered", 2]].map(([symptoms, diagnosis, age_band, history, treatment, outcome, followup_months]) => ({ symptoms, diagnosis, age_band, history, treatment, outcome, followup_months, provenance: "synthetic" }));
// ---- tiny stand-in for the medicine list (the real one is imported on the backend) ----
const DRUGS = [["Dolo 650 Tablet", "Paracetamol", "650mg"], ["Crocin 500 Tablet", "Paracetamol", "500mg"], ["Brufen 400 Tablet", "Ibuprofen", "400mg"], ["Augmentin 625 Duo Tablet", "Amoxicillin", "500mg"],
  ["Mox 500 Capsule", "Amoxicillin", "500mg"], ["Amlong 5 Tablet", "Amlodipine", "5mg"], ["Warf 5 Tablet", "Warfarin", "5mg"]].map(([name, ing, str], i) => ({ id: `mock-${i + 1}`, name, composition: `${ing} (${str})`,
  ingredients: [{ name: ing, strength: str }], manufacturer: "Sample manufacturer (fixture)", pack: "strip of 10 tablets", form: "allopathy", discontinued: false }));
let cur: any = null; const fail = (m: string): never => { throw new Error(m); };
const strip = (u: any) => u;

// ---- ported deterministic engines ----
const ING: Record<string, [string, string | null]> = { amoxicillin: ["amoxicillin", "penicillin"], augmentin: ["amoxicillin", "penicillin"], penicillin: ["penicillin", "penicillin"], ibuprofen: ["ibuprofen", "nsaid"], advil: ["ibuprofen", "nsaid"], aspirin: ["aspirin", "nsaid"], warfarin: ["warfarin", null], paracetamol: ["paracetamol", null], acetaminophen: ["paracetamol", null], tylenol: ["paracetamol", null] };
const INTER: Record<string, [string, string]> = { "ibuprofen|warfarin": ["major", "Increased bleeding risk"], "aspirin|warfarin": ["major", "Increased bleeding risk"] };
const REF = { name: "HealthVault test fixture", version: "0.1-fixture", comprehensive: false, source: "Illustrative only; not clinically validated" };
const norm = (s: string) => { const k = s.trim().toLowerCase(); const v = ING[k]; return v ? { input: s, ingredient: v[0], class: v[1], match: "exact" } : { input: s, ingredient: null, class: null, match: "unrecognized" }; };
function check(cand: string, allergies: string[], active: string[], adverse: string[]) {
  const c: any = norm(cand), w: any[] = [], src = REF.version;
  if (c.match === "unrecognized") w.push({ type: "unrecognized_medication", severity: "unknown", match: "uncertain", reason: `'${cand}' is not in the reference dataset; NO safety check was possible. This is not a sign of safety.`, source: src });
  for (const a of allergies) { const x: any = norm(a);
    if (c.ingredient && x.ingredient === c.ingredient) w.push({ type: "allergy", severity: "critical", match: "exact", reason: `Recorded allergy to ${a}`, source: "patient record" });
    else if (c.class && (x.class === c.class || x.ingredient === c.class)) w.push({ type: "allergy_class", severity: "high", match: "class", reason: `Recorded allergy to ${a} (same drug class: ${c.class})`, source: src });
    else if (c.match !== "unrecognized" && x.match === "unrecognized") w.push({ type: "unchecked_allergy", severity: "unknown", match: "uncertain", reason: `Allergy '${a}' could not be normalised; cross-reactivity not checked`, source: src }); }
  for (const a of adverse) if (c.ingredient && (norm(a) as any).ingredient === c.ingredient) w.push({ type: "prior_adverse_reaction", severity: "high", match: "exact", reason: `Prior adverse reaction recorded for ${a}`, source: "patient record" });
  for (const m of active) { const x: any = norm(m);
    if (c.ingredient && x.ingredient === c.ingredient) w.push({ type: "duplicate_ingredient", severity: "moderate", match: "exact", reason: `Already taking ${m} (same active ingredient)`, source: src });
    const k = [c.ingredient, x.ingredient].sort().join("|"); if (c.ingredient && x.ingredient && INTER[k]) w.push({ type: "interaction", severity: INTER[k][0], match: "exact", reason: `${cand} + ${m}: ${INTER[k][1]}`, source: src }); }
  return { candidate: c, warnings: w, reference: REF, disclaimer: "Absence of a warning does not mean a medicine is safe. This reference is incomplete. Clinician/pharmacist review is required; this tool never prescribes or changes medicines." };
}
const RULES: [string, RegExp][] = [["chest pain/pressure", /chest (pain|pressure|tightness)/], ["difficulty breathing", /(can'?t|cannot|difficulty|trouble|struggling to) breathe?|shortness of breath|breathless/], ["possible stroke", /(face|facial) droop|slurred speech|sudden (weakness|numbness)/],
  ["severe bleeding", /won'?t stop bleeding|severe bleeding|coughing (up )?blood|vomiting blood/], ["loss of consciousness", /faint(ed|ing)|passed out|unconscious|unresponsive|seizure/], ["severe allergic reaction", /throat (swelling|closing)|swollen (tongue|lips)|anaphyla/], ["self-harm risk", /suicid|kill myself|end my life|self[- ]harm/]];
const wilson = (k: number, n: number): [number, number] | null => { if (!n) return null; const z = 1.96, p = k / n, d = 1 + z * z / n, c = p + z * z / (2 * n), r = z * Math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return [(c - r) / d, (c + r) / d]; };
function outcome(s: any) {
  const known = s.n_recovered + s.n_improved + s.n_ongoing, ci = wilson(s.n_recovered + s.n_improved, known), ok = known >= 30 && s.observation_months >= 6;
  return { condition: s.condition, definition: "Share of cases with a known outcome that ended recovered or improved. Not adjusted for case severity.", sample_known_outcomes: known, unknown_outcomes: s.n_unknown, observation_months: s.observation_months,
    breakdown: { recovered: s.n_recovered, improved: s.n_improved, ongoing: s.n_ongoing, unknown: s.n_unknown }, rate: ok ? Math.round((s.n_recovered + s.n_improved) / known * 1000) / 1000 : null,
    ci95: ok && ci ? ci.map((x) => Math.round(x * 1000) / 1000) : null, sufficient_data: ok, suppressed_reason: ok ? null : "Needs >= 30 known outcomes and >= 6 months observation", synthetic_demo_data: s.is_synthetic };
}
const pview = (p: any) => ({ doctor_id: p.user_id, name: users.find((u) => u.id === p.user_id).name, specialty: p.specialty, qualifications: p.qualifications, years_experience: p.years_experience, location: p.location, affiliation: p.affiliation, accepting_patients: p.accepting_patients, credentials_verified: p.credentials_verified, synthetic_demo_profile: p.is_synthetic });
const like = (a: string | null | undefined, b: string) => (a || "").toLowerCase().includes(b.toLowerCase());
function authorize(pid: string, write = false) { if (cur?.id === pid) return; if (cur?.role === "doctor" && !write && consents.some((c) => c.patient_id === pid && c.doctor_id === cur.id && !c.revoked)) return; fail("Not found"); }

export async function mock(path: string, o: { method?: string; body?: any } = {}): Promise<any> {
  await wait(); const m = o.method || "GET", b = o.body || {}, u = new URL(path, "http://x"), p = u.pathname.split("/").filter(Boolean), q = u.searchParams;
  if (p[0] === "auth") {
    if (p[1] === "login") { const x = users.find((y) => y.email === String(b.email).toLowerCase() && y.password === b.password); if (!x) fail("Invalid credentials"); cur = x; return { access_token: "mock", user_id: x.id, role: x.role, full_name: x.name }; }
    if (users.some((y) => y.email === String(b.email).toLowerCase())) fail("Email already registered");
    const x = { id: nid(), email: String(b.email).toLowerCase(), role: b.role, name: b.full_name, password: b.password }; users.push(x); return { id: x.id, role: x.role };
  }
  if (p[0] === "drugs") {
    if (p[1] === "meta") return { loaded: true, label: "mock sample", is_sample: true, count: DRUGS.length };
    if (p[1] === "search") { const s = (q.get("q") || "").trim().toLowerCase(); if (s.length < 2) return { query: s, results: [] }; return { query: s, results: DRUGS.filter((d) => (d.name + " " + d.composition).toLowerCase().includes(s)) }; }
  }
  if (p[0] === "patients") {
    const pid = p[1], what = p[2];
    if (db[what]) {
      if (m === "GET") { authorize(pid); const hist = q.get("include_history") === "true", s = q.get("q"); return db[what].filter((r) => r.patient_id === pid && (hist || !r.superseded_at) && (!s || like(r.medication, s))).sort((a, c) => c.created_at.localeCompare(a.created_at)); }
      if (m === "POST") { authorize(pid, true); const d = b.drug_id ? DRUGS.find((x) => x.id === b.drug_id) : null; if (b.drug_id && !d) fail("That medicine is not in the medicine list. Pick one from the search results."); const r = rec(pid, { ...b, ...(d ? { medication: d.name, ingredients: d.ingredients } : {}), created_at: iso() }); db[what].push(r); return r; }
      if (m === "DELETE") { authorize(pid, true); const r = db[what].find((x) => x.id === p[3] && x.patient_id === pid); if (!r) fail("Not found"); r.superseded_at = iso(); return; }
    }
    if (what === "consents") {
      authorize(pid, true);
      if (m === "GET") return consents.filter((c) => c.patient_id === pid && !c.revoked).map((c) => ({ doctor_id: c.doctor_id, doctor_name: users.find((x) => x.id === c.doctor_id).name, granted_at: c.granted_at }));
      if (m === "POST") { consents.push({ patient_id: pid, doctor_id: p[3], granted_at: iso(), revoked: false }); return { id: nid() }; }
      if (m === "DELETE") { consents.forEach((c) => { if (c.patient_id === pid && c.doctor_id === p[3]) c.revoked = true; }); return; }
    }
    if (what === "medication-safety") {
      authorize(pid); const act = db.prescriptions.filter((r) => r.patient_id === pid && !r.superseded_at), al = db.allergies.filter((r) => r.patient_id === pid && !r.superseded_at).map((r) => r.substance);
      const res: any = check(b.drug_id ? DRUGS.find((x) => x.id === b.drug_id)?.ingredients[0].name || "" : b.medication, al, act.filter((r) => !r.end_date).map((r) => r.medication), act.filter((r) => r.side_effects).map((r) => r.medication));
      res.inputs_considered = { allergies_on_file: al.length, active_medications: act.filter((r) => !r.end_date).length };
      if (!al.length) res.warnings.push({ type: "no_allergy_data", severity: "unknown", match: "uncertain", reason: "No allergies recorded. This may mean none OR that none were entered.", source: "patient record" }); return res;
    }
    if (what === "symptom-assessment") {
      authorize(pid, true); const flags = RULES.filter(([, rx]) => rx.test([b.main_symptom, ...(b.associated || [])].join(" ").toLowerCase())).map(([l]) => l); const dis = "This is not a diagnosis. It is general information to help you decide on next steps.";
      if (flags.length) return { emergency: true, red_flags: flags, guidance: "Your symptoms may be an emergency. Call your local emergency number or go to the nearest emergency department now. Do not wait for further analysis.", disclaimer: dis };
      return { emergency: false, summary: `Reported: ${b.main_symptom}${b.duration ? ` for ${b.duration}` : ""}`, missing_information: ["duration", "severity"].filter((k) => b[k] == null), warning_signs: ["Seek urgent care if symptoms rapidly worsen, or if you develop chest pain, trouble breathing, confusion, or severe bleeding."],
        care_pathway: (b.severity || 0) < 7 ? "Consider a routine appointment with a primary-care clinician." : "Severity is high; seek prompt medical review.", suggested_specialty: null, rules_applied: [{ id: "SG-GENERIC-SEVERITY-7", description: "Self-reported severity of 7 or more -> prompt review; otherwise routine appointment.", triggered: true }, { id: "SG-EMERGENCY-REDFLAGS", description: "Emergency red-flag keyword rules; none matched.", triggered: false }], content_status: { reviewed: false, reviewer: null, last_reviewed: null, source: null, note: "This guidance text was written by the developers and has not been clinically reviewed. No questionnaire or condition-specific pathway exists yet." }, disclaimer: dis };
    }
  }
  if (p[0] === "similar-cases") { const s = q.get("symptom"), d = q.get("diagnosis"), a = q.get("age_band"); const lim = ["Informational only; similar cases do not show the same treatment will work for you.", "Cases are not matched on severity or full clinical context.", "Outcomes may be self-reported or incomplete."];
    const r = cases.filter((c) => (!s || like(c.symptoms, s)) && (!d || like(c.diagnosis, d))).map((c, i) => ({ case_ref: `case-${i + 1}`, summary: `${c.age_band}-year-old presenting with ${c.symptoms}${c.diagnosis ? `; diagnosis: ${c.diagnosis}` : ""}`, history: c.history, treatment_used: c.treatment, recorded_outcome: c.outcome, followup_months: c.followup_months,
      similarities: [s && "symptom", d && "diagnosis", a && a === c.age_band && `age band (${c.age_band})`].filter(Boolean), differences: a && a !== c.age_band ? [`age band (${c.age_band})`] : [], provenance: c.provenance, limitations: lim })); return { count: r.length, disclaimer: lim[0], results: r }; }
  if (p[0] === "doctors-ranking") {
    const cond = q.get("condition"), W = { specialty_match: 40, verified_credentials: 25, accepting_patients: 10, outcome_lower_bound: 25 };
    const results = profiles.filter((x) => x.specialty.toLowerCase() === (q.get("specialty") || "").toLowerCase()).map((x) => { const comp: any = { specialty_match: 40, verified_credentials: x.credentials_verified ? 25 : 0, accepting_patients: x.accepting_patients ? 10 : 0, outcome_lower_bound: 0 };
      const st = cond && stats.find((s) => s.doctor_id === x.user_id && like(s.condition, cond)); const ov: any = st ? outcome(st) : null; if (ov?.sufficient_data) comp.outcome_lower_bound = Math.round(25 * ov.ci95[0] * 100) / 100;
      return { ...pview(x), score: Math.round((Object.values(comp) as number[]).reduce((a, c) => a + c, 0) * 100) / 100, score_components: comp, outcome: ov, outcome_used_in_score: !!ov?.sufficient_data }; }).sort((a, c) => c.score - a.score);
    return { weights: W, method: "Weighted sum; outcome term uses the lower 95% Wilson bound so small samples cannot outrank large ones. Not severity-adjusted.", synthetic_demo_data: true, results };
  }
  if (p[0] === "doctors") {
    if (p[1] === "me" && p[2] === "profile") { if (cur?.role !== "doctor") fail("Doctors only"); let x = profiles.find((y) => y.user_id === cur.id); if (x) Object.assign(x, b); else { x = { user_id: cur.id, accepting_patients: true, credentials_verified: false, is_synthetic: false, ...b }; profiles.push(x); } return pview(x); }
    if (p[1] === "me" && p[2] === "patients") { if (cur?.role !== "doctor") fail("Doctors only"); return consents.filter((c) => c.doctor_id === cur.id && !c.revoked).map((c) => ({ patient_id: c.patient_id, name: users.find((x) => x.id === c.patient_id).name, shared_since: c.granted_at })); }
    if (p[1]) { const x = profiles.find((y) => y.user_id === p[1]); if (!x) fail("Not found"); return { ...pview(x), outcomes: stats.filter((s) => s.doctor_id === p[1]).map(outcome) }; }
    const s = q.get("specialty"), l = q.get("location"), a = q.get("accepting"), e = q.get("min_experience");
    return profiles.filter((x) => (!s || like(x.specialty, s)) && (!l || like(x.location, l)) && (a == null || String(x.accepting_patients) === a) && (e == null || (x.years_experience ?? 0) >= Number(e))).map(pview);
  }
  if (p[0] === "admin") { if (cur?.role !== "admin") fail("Admins only"); const x = profiles.find((y) => y.user_id === p[2]); if (!x) fail("Not found"); x.credentials_verified = q.get("verified") !== "false"; return { doctor_id: p[2], credentials_verified: x.credentials_verified }; }
  return fail("Not found");
}
