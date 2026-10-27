# Retention and deletion (DRAFT; legal basis is an open question, see COMPLIANCE.md)

What `DELETE /me` (patients only) does today. It is covered by `backend/tests/test_account.py`.

| Data | On account deletion |
|---|---|
| Account (email, name, password) | Anonymised: email becomes `deleted-<id>@deleted.invalid`, name "Deleted user", password destroyed |
| Sessions / refresh tokens | Deleted |
| Consents and lab-report shares | Deleted |
| Allergies, history, medications the patient entered | Erased |
| Records confirmed by a clinician (e.g. prescriptions written in-app) | **Retained**, attached to the anonymised account |
| Lab reports uploaded by the patient | Erased |
| Lab reports issued by a lab | **Retained** |
| Appointments / lab bookings still open | Cancelled; finished or cancelled ones are retained |
| Audit log | **Retained** (security and accountability) |

**Why retain anything:** clinicians and labs may have a legal duty to keep records. The periods that apply in India have **not been verified**; this table is a design decision awaiting review by counsel. Doctor, lab and admin accounts cannot self-delete; an administrator must close them (not built).
Backups are not yet implemented, so backup retention is undefined.
