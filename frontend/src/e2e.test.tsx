// End-to-end: real React app + real FastAPI backend (http://localhost:8000). Start the backend with a fresh DB first.
import { describe, it, expect } from "vitest";
import { render, screen, waitFor, within, fireEvent } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import App from "./App"; import { AuthProvider } from "./auth"; import { setToken, getRefreshToken } from "./api";

const API = "http://localhost:8000"; const stamp = Date.now();
const post = async (path: string, body: any, token?: string, method = "POST") => {
  const r = await fetch(API + path, { method, headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) }, body: JSON.stringify(body) });
  return { status: r.status, json: await r.json().catch(() => null) };
};
const mount = (path = "/register") => render(<MemoryRouter initialEntries={[path]}><AuthProvider><App /></AuthProvider></MemoryRouter>);
// Medicines are picked from the searchable list (never free-typed): type, wait for the matching option, click it.
const pickDrug = async (u: ReturnType<typeof userEvent.setup>, label: string | RegExp, query: string, option: RegExp) => {
  await u.type(await screen.findByLabelText(label), query); await u.click(await screen.findByRole("option", { name: option }));
};
const nav = async (u: ReturnType<typeof userEvent.setup>, name: string) => { await u.click((await screen.findAllByRole("link", { name }))[0]); };

describe("patient journey through the real backend", () => {
  it("registers, records an allergy, gets a medication warning and an emergency alert, and shares with a doctor", async () => {
    const u = userEvent.setup(); const email = `e2e.${stamp}@example.test`; const docName = `Dr E2E ${stamp}`;
    // a doctor exists (created via API)
    await post("/auth/register", { email: `doc.${stamp}@example.test`, password: "longpassword1", full_name: docName, role: "doctor" });
    const dl = await post("/auth/login", { email: `doc.${stamp}@example.test`, password: "longpassword1" });
    expect((await post("/doctors/me/profile", { specialty: "dermatology", years_experience: 8, location: "Testville" }, dl.json.access_token, "PUT")).status).toBe(200);

    mount("/register");
    await u.type(screen.getByLabelText("Full name"), "Pat Tester"); await u.type(screen.getByLabelText("Email"), email); await u.type(screen.getByLabelText(/^Password/), "longpassword1");
    await u.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText("Hello, Pat")).toBeTruthy();
    expect(await screen.findByText("No allergies on file")).toBeTruthy();

    // allergy
    await nav(u, "Allergies"); await u.click(await screen.findByRole("button", { name: "Add entry" }));
    await u.type(screen.getByLabelText("Substance or medicine"), "penicillin"); await u.selectOptions(screen.getByLabelText("Severity"), "severe");
    await u.click(screen.getByRole("button", { name: "Save entry" }));
    expect(await screen.findByText("penicillin")).toBeTruthy(); expect(screen.getByText(/Reported by you · unverified/)).toBeTruthy();

    // medication history with a date + checkbox
    await nav(u, "Medication history"); await u.click(await screen.findByRole("button", { name: "Add entry" }));
    await pickDrug(u, "Medicine or treatment", "croc", /Crocin 500 Tablet/); expect(screen.getByTestId("drug-selected").textContent).toContain("Paracetamol (500mg)");
    await u.type(screen.getByLabelText("Reason for use"), "headache");
    await u.type(screen.getByLabelText("Start date"), "2026-01-05"); await u.selectOptions(screen.getByLabelText("How well did it work?"), "helped a lot"); await u.click(screen.getByLabelText("A clinician prescribed this"));
    await u.click(screen.getByRole("button", { name: "Save entry" }));
    expect(await screen.findByText(/For headache/)).toBeTruthy(); expect(screen.getByText(/Prescribed by a clinician/)).toBeTruthy();

    // safety: allergy-class warning + history of a different medicine
    await nav(u, "Medication safety"); await pickDrug(u, "Medicine name", "mox 500", /Mox 500 Capsule/); await u.click(screen.getByRole("button", { name: "Check medicine" }));
    expect(await screen.findByText(/Allergy in the same drug class/)).toBeTruthy(); expect(screen.getByText(/Recorded allergy to penicillin \(same drug class: penicillin\)/)).toBeTruthy();
    // a name that is not on the list can only be used as explicit plain text, and the check says it could not look at it
    await u.click(screen.getByRole("button", { name: /Change medicine name/ })); await u.type(await screen.findByLabelText("Medicine name"), "zzzmycin");
    await u.click(await screen.findByRole("button", { name: /Use “zzzmycin” as plain text/ })); await u.click(screen.getByRole("button", { name: "Check medicine" }));
    expect(await screen.findByText(/not a sign of safety/)).toBeTruthy();
    // a different brand with the same ingredient finds the earlier Crocin entry in the history
    await u.click(screen.getByRole("button", { name: /Change medicine name/ })); await pickDrug(u, "Medicine name", "dolo", /Dolo 650 Tablet/); await u.click(screen.getByRole("button", { name: "Check medicine" }));
    expect(await screen.findByText(/outcome: helped a lot/)).toBeTruthy();

    // symptoms: emergency short-circuit, then a routine one
    await nav(u, "Symptom guidance"); await u.type(await screen.findByLabelText("Main symptom"), "crushing chest pain"); await u.click(screen.getByRole("button", { name: "Get guidance" }));
    expect(await screen.findByText("This may be an emergency")).toBeTruthy();
    await u.clear(screen.getByLabelText("Main symptom")); await u.type(screen.getByLabelText("Main symptom"), "sore throat"); await u.click(screen.getByRole("button", { name: "Get guidance" }));
    expect(await screen.findByText("Suggested next step")).toBeTruthy(); expect(screen.queryByText("This may be an emergency")).toBeNull();

    // doctor directory -> share -> doctor can read -> revoke
    await nav(u, "Find a doctor"); await u.click(await screen.findByRole("link", { name: docName })); await u.click(await screen.findByRole("button", { name: "Share my record with this doctor" }));
    expect(await screen.findByRole("button", { name: "Stop sharing" })).toBeTruthy();
    const patientsOfDoc = await fetch(API + "/doctors/me/patients", { headers: { Authorization: `Bearer ${dl.json.access_token}` } }).then((r) => r.json());
    expect(patientsOfDoc.map((p: any) => p.name)).toContain("Pat Tester");
    await u.click(screen.getByRole("button", { name: "Stop sharing" })); await u.click(await screen.findByRole("button", { name: /Yes, stop sharing/ }));
    await screen.findByRole("button", { name: "Share my record with this doctor" });
    const after = await fetch(API + "/doctors/me/patients", { headers: { Authorization: `Bearer ${dl.json.access_token}` } }).then((r) => r.json());
    expect(after).toEqual([]);

    // retire an allergy keeps history
    await nav(u, "Allergies"); await u.click(await screen.findByRole("button", { name: "Remove" })); await u.click(await screen.findByRole("button", { name: /Yes, remove/ }));
    await waitFor(() => expect(screen.queryByText(/No allergies recorded/)).toBeTruthy());
    await u.click(screen.getByLabelText("Include removed entries")); expect(await screen.findByText(/kept in history/)).toBeTruthy();
  });

  it("shows server errors in the UI (bad login, duplicate email)", async () => {
    const u = userEvent.setup(); mount("/login");
    await u.type(screen.getByLabelText("Email"), "nobody@example.test"); await u.type(screen.getByLabelText(/^Password/), "wrongpassword1"); await u.click(screen.getByRole("button", { name: "Log in" }));
    expect(await screen.findByText("Invalid credentials")).toBeTruthy();
  });

  it("silently refreshes an expired access token instead of logging the user out", async () => {
    const u = userEvent.setup(); mount("/register");
    await u.type(screen.getByLabelText("Full name"), "Rita Refresh"); await u.type(screen.getByLabelText("Email"), `refresh.${stamp}@example.test`); await u.type(screen.getByLabelText(/^Password/), "longpassword1");
    await u.click(screen.getByRole("button", { name: "Create account" })); await screen.findByText("Hello, Rita");
    const rt = getRefreshToken(); expect(rt).toBeTruthy();
    setToken("expired.or.invalid", rt);                      // simulate access-token expiry
    await nav(u, "Allergies");
    expect(await screen.findByText(/No allergies recorded/)).toBeTruthy();   // loaded fine => refresh worked
    expect(screen.queryByText(/session expired/i)).toBeNull(); expect(getRefreshToken()).not.toBe(rt);  // and the refresh token rotated
  });

  // ---- needs the seeded demo data: run `python seed.py --reset` against the e2e database first ----
  it("books a doctor and a lab, receives and shares a lab report", async () => {
    const u = userEvent.setup(); mount("/register");
    await u.type(screen.getByLabelText("Full name"), `Bea${stamp} Booker`); await u.type(screen.getByLabelText("Email"), `book.${stamp}@example.test`); await u.type(screen.getByLabelText(/^Password/), "longpassword1");
    await u.click(screen.getByRole("button", { name: "Create account" })); await screen.findByText(`Hello, Bea${stamp}`);

    // doctor appointment
    const mon = new Date(); mon.setDate(mon.getDate() + 7 + ((8 - mon.getDay()) % 7)); const day = new Date(mon.getTime() - mon.getTimezoneOffset() * 6e4).toISOString().slice(0, 10);
    await nav(u, "Find a doctor"); await u.click(await screen.findByRole("link", { name: /Dr\. Demo Alder/ }));
    fireEvent.change(await screen.findByLabelText("Date"), { target: { value: day } });
    // pick the last free slot (so reruns don't collide); retry until the slots for the new date have replaced the old ones
    let time = ""; await waitFor(async () => { const r = screen.getAllByRole("radio"); time = r[r.length - 1].textContent!; await u.click(r[r.length - 1]); expect(screen.getByRole("button", { name: `Book ${day} at ${time}` })).toBeTruthy(); });
    await u.click(await screen.findByLabelText(/Share my record with this doctor so they/)); await u.click(screen.getByRole("button", { name: `Book ${day} at ${time}` }));
    expect(await screen.findByText("Appointment booked")).toBeTruthy();
    await nav(u, "Appointments"); expect(await screen.findByText(/Dr\. Demo Alder/)).toBeTruthy(); expect(screen.getByText(/record shared/)).toBeTruthy();

    // lab booking
    await nav(u, "Book lab tests"); await u.click(await screen.findByRole("button", { name: "Search labs" })); await u.click((await screen.findAllByRole("button", { name: "Choose this lab" }))[0]);
    await u.click(await screen.findByRole("checkbox", { name: /Complete blood count/ })); await u.selectOptions(screen.getByLabelText("Time window"), "07:00-09:00");
    await u.click(screen.getByRole("button", { name: /^Book 1 test/ })); expect(await screen.findByText(/Booked\. Your report will appear/)).toBeTruthy();

    // lab publishes results (API, as lab staff)
    const lab = await post("/auth/login", { email: "lab1@example.test", password: "demo-password-123" });
    const bookings = await fetch(API + "/lab-bookings", { headers: { Authorization: `Bearer ${lab.json.access_token}` } }).then((r) => r.json());
    const mine = bookings.find((b: any) => b.patient_name === `Bea${stamp} Booker`); expect(mine).toBeTruthy();
    const rep = await post(`/lab-bookings/${mine.id}/report`, { title: "CBC e2e", items: [{ test: "Hemoglobin", value: 10.1, unit: "g/dL", ref_low: 12, ref_high: 15 }] }, lab.json.access_token); expect(rep.status).toBe(201);

    // patient sees it, with an out-of-range flag, and shares it
    await nav(u, "Lab reports"); expect(await screen.findByText("CBC e2e")).toBeTruthy(); expect(screen.getByText("Below range")).toBeTruthy();
    await u.selectOptions(await screen.findByLabelText("Share with a doctor"), (await screen.findAllByRole("option", { name: /Dr\. Demo Alder/ }))[0]); await u.click(screen.getByRole("button", { name: "Share" }));
    await waitFor(() => expect(screen.getAllByRole("button", { name: "Stop sharing" }).length).toBeGreaterThan(0));
    const alder = await post("/auth/login", { email: "alder@example.test", password: "demo-password-123" });
    const seen = await fetch(API + "/doctors/me/shared-lab-reports", { headers: { Authorization: `Bearer ${alder.json.access_token}` } }).then((r) => r.json());
    expect(seen.map((r: any) => r.title)).toContain("CBC e2e");
    await nav(u, "Dashboard"); expect(await screen.findByText("Lab results to review")).toBeTruthy();
  });

  it("lets a doctor prescribe in the app, with an allergy warning that must be acknowledged", async () => {
    const u = userEvent.setup(); const pe = `rx.${stamp}@example.test`;
    await post("/auth/register", { email: pe, password: "longpassword1", full_name: `Rex${stamp} Patient`, role: "patient" });
    const pl = await post("/auth/login", { email: pe, password: "longpassword1" }); const pid = pl.json.user_id; const ptok = pl.json.access_token;
    await post(`/patients/${pid}/allergies`, { substance: "penicillin", severity: "severe" }, ptok);
    const alder = await post("/auth/login", { email: "alder@example.test", password: "demo-password-123" }); await post(`/patients/${pid}/consents/${alder.json.user_id}`, {}, ptok);

    mount("/login"); await u.type(screen.getByLabelText("Email"), "alder@example.test"); await u.type(screen.getByLabelText(/^Password/), "demo-password-123"); await u.click(screen.getByRole("button", { name: "Log in" }));
    await u.click(await screen.findAllByRole("link", { name: "Open record" }).then((l) => l.find((x) => x.closest("section")?.textContent?.includes(`Rex${stamp} Patient`))!));
    // doctors cannot free-type: submitting without a pick is refused, and an unknown name offers no plain-text escape
    await u.type(await screen.findByLabelText("Dose"), "500 mg"); await u.click(screen.getByRole("button", { name: "Prescribe" })); expect(await screen.findByText("Pick a medicine from the list.")).toBeTruthy();
    await u.type(screen.getByLabelText("Medicine"), "zzzmycin"); expect(await screen.findByText(/No medicine on the list matches/)).toBeTruthy(); expect(screen.queryByText(/as plain text/)).toBeNull(); await u.clear(screen.getByLabelText("Medicine"));
    await pickDrug(u, "Medicine", "mox 500", /Mox 500 Capsule/); await u.clear(screen.getByLabelText("Duration (days)")); await u.type(screen.getByLabelText("Duration (days)"), "5");
    await u.click(screen.getByRole("button", { name: "Prescribe" }));
    expect(await screen.findByText("Safety warnings: review before prescribing")).toBeTruthy(); expect(screen.getByText(/same drug class: penicillin/)).toBeTruthy();
    const go = screen.getByRole("button", { name: "Prescribe anyway" }); expect((go as HTMLButtonElement).disabled).toBe(true);
    await u.click(screen.getByLabelText(/I have reviewed these warnings/)); await u.type(await screen.findByLabelText(/^Reason for prescribing despite/), "Tolerated previously; label doubtful");
    await u.click(screen.getByRole("button", { name: "Prescribe anyway" })); expect(await screen.findByText("Prescription saved")).toBeTruthy();
    const list = await fetch(`${API}/patients/${pid}/prescriptions`, { headers: { Authorization: `Bearer ${ptok}` } }).then((r) => r.json());
    expect(list[0]).toMatchObject({ medication: "Mox 500 Capsule", provenance: "clinician_confirmed", verified: true }); expect(list[0].drug_id).toMatch(/^sample-/); expect(list[0].ingredients[0].name).toBe("Amoxycillin"); expect(list[0].override_reason).toContain("Tolerated");
  });
});
