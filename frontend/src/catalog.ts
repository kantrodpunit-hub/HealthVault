import { useEffect, useState } from "react"; import { api } from "./api";
let cache: any[] | null = null;
export function useMedicineNames() {
  const [meds, setMeds] = useState<any[]>(cache || []);
  useEffect(() => { if (!cache) api("/catalog/medicines?limit=100").then((r) => { cache = r.results; setMeds(r.results); }).catch(() => {}); }, []);
  return meds;
}
// "Today" must be the CLINIC's date (the server rejects earlier dates on the clinic clock), not the browser's. Keep VITE_CLINIC_TZ equal to the backend CLINIC_TZ.
const CLINIC_TZ = (import.meta as any).env?.VITE_CLINIC_TZ || "Asia/Kolkata";
export const todayIso = () => new Intl.DateTimeFormat("en-CA", { timeZone: CLINIC_TZ, year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
// Current clinic wall-clock time as "YYYY-MM-DDTHH:MM", comparable with appointment start times (which are clinic-local).
export const nowClinicIso = () => todayIso() + "T" + new Intl.DateTimeFormat("en-GB", { timeZone: CLINIC_TZ, hour: "2-digit", minute: "2-digit", hour12: false }).format(new Date());
