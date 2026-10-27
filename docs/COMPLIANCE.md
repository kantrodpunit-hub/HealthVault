# Compliance: open questions for counsel (India)

**This document does not say HealthVault is compliant with anything.** It lists laws and rules that *may* apply, what the code does today, and what is missing. Every legal point below is a question for a lawyer and, for device rules, a regulatory consultant. Names below come from general knowledge and were **not verified against current text**; they may be amended or replaced.

## Areas to ask about
1. **Digital Personal Data Protection Act, 2023 and its Rules.** Is health data covered, who is the "data fiduciary", what consent/notice is required, children's data, breach notification, data-principal rights (access, correction, erasure), cross-border transfer. Check which provisions and Rules are in force today.
2. **Information Technology Act, 2000 and the 2011 SPDI Rules** (sensitive personal data such as health data): consent, privacy policy, security practices, grievance officer.
3. **CERT-In directions (2022):** incident reporting timelines and log retention. Does the audit/logging design meet them?
4. **Telemedicine Practice Guidelines (2020):** the app has no video/chat consultation today, only appointments and shared records. If tele-consults are added: who may practise, consent, record-keeping, prescribing limits.
5. **Medical professional conduct rules (NMC) and medical record retention:** how long must clinicians keep records; do they conflict with patient deletion (see RETENTION.md)?
6. **Prescriptions in law:** are in-app prescriptions valid anywhere? Currently **no**: they are records only. A legally valid e-prescription path (Drugs and Cosmetics Act/Rules, Schedule H/H1/X handling, signature requirements) is not implemented.
7. **Medical-device software classification (Medical Devices Rules, 2017; CDSCO):** does the medication-safety checker or symptom guidance count as software as a medical device, and in which class? This decides whether registration is needed before real use.
8. **Clinical Establishments Act and state rules** for any lab or clinic listed or onboarded.
9. **ABDM / Health Data Management Policy:** whether and how to integrate; not integrated.
10. **Consumer protection and advertising rules** for doctor ranking, outcome statistics and any "verified" badge.
11. **Hosting and data localisation:** where data may be stored, vendor agreements.

## What the product does today (facts about the code, not legal conclusions)
Role-based access with owner-only default; patient-controlled, revocable read-only sharing; audit log with a patient-facing access log; password change, session list, log out everywhere; JSON data export; account deletion with a documented retention split; rate limiting and lockout; security headers; no AI/LLM; no real patient data in seed; every unverified claim labelled in the UI.

## What is missing
Email verification, password reset, two-factor authentication; consent text reviewed by a lawyer; privacy policy and terms (not written); data-breach procedure; grievance officer; formal retention schedule; credential-verification workflow with evidence; encrypted backups; HTTPS deployment config; penetration test; DPIA-style risk assessment; any device-regulation assessment.

## Questions to put to a lawyer
- Are we a data fiduciary, a processor, or something else, if clinics use the product?
- What consent wording is valid for sharing a record with a doctor, and how is withdrawal recorded?
- Which records must survive a deletion request, and for how long?
- Can the app show doctor "outcome" statistics at all, and with what disclaimers?
- What, if anything, must we do before a pilot with real patients?
