import { ReactNode, useEffect, useState, useCallback, useRef, ButtonHTMLAttributes, InputHTMLAttributes, SelectHTMLAttributes } from "react";
import { Loader2, AlertTriangle, Info, CheckCircle2, Siren } from "lucide-react";

export function useAsync<T>(fn: () => Promise<T>, deps: any[] = []) {
  const [data, setData] = useState<T | null>(null); const [error, setError] = useState<string | null>(null); const [loading, setLoading] = useState(true);
  const latest = useRef(0);   // only the most recent request may update state, so a slow old response can't overwrite newer data
  const run = useCallback(() => { const id = ++latest.current; setLoading(true); setError(null); fn().then((d) => { if (id === latest.current) setData(d); }).catch((e) => { if (id === latest.current) setError(e.message); }).finally(() => { if (id === latest.current) setLoading(false); }); }, deps); // eslint-disable-line
  useEffect(run, [run]);
  return { data, error, loading, reload: run };
}
export const Spinner = () => <div role="status" className="flex items-center gap-2 text-sm text-slate-600 py-6"><Loader2 className="h-4 w-4 animate-spin" />Loading…</div>;
export function PageHeader({ title, sub, action }: { title: string; sub?: string; action?: ReactNode }) {
  return <div className="mb-6 flex flex-wrap items-end justify-between gap-3"><div><h1 className="text-2xl font-semibold md:text-3xl">{title}</h1>{sub && <p className="mt-1 max-w-2xl text-slate-600">{sub}</p>}</div>{action}</div>;
}
export const Card = ({ children, className = "" }: { children: ReactNode; className?: string }) =>
  <section className={`rounded-lg border border-line bg-white p-4 md:p-5 ${className}`}>{children}</section>;
export const H2 = ({ children }: { children: ReactNode }) => <h2 className="mb-3 text-xl font-semibold">{children}</h2>;

const tones = {
  info: ["bg-brand-50 border-brand-100 text-brand-700", Info], warn: ["bg-amber-50 border-amber-200 text-amber-900", AlertTriangle],
  danger: ["bg-red-50 border-red-300 text-red-900", AlertTriangle], ok: ["bg-teal-50 border-teal-100 text-teal-700", CheckCircle2], emergency: ["bg-red-700 border-red-800 text-white", Siren],
} as const;
export function Banner({ tone = "info", children, title }: { tone?: keyof typeof tones; children: ReactNode; title?: string }) {
  const [cls, Icon] = tones[tone];
  return <div role={tone === "danger" || tone === "emergency" ? "alert" : "status"} className={`flex gap-3 rounded-lg border p-4 text-sm ${cls}`}>
    <Icon className="mt-0.5 h-5 w-5 shrink-0" aria-hidden /><div>{title && <p className="font-semibold">{title}</p>}<div>{children}</div></div></div>;
}
export const ErrorMsg = ({ msg }: { msg: string | null }) => msg ? <Banner tone="danger">{msg}</Banner> : null;
export const Empty = ({ children }: { children: ReactNode }) => <p className="rounded-lg border border-dashed border-line bg-mist p-6 text-center text-sm text-slate-600">{children}</p>;

export function Button({ variant = "primary", className = "", ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" }) {
  const v = { primary: "bg-brand-600 text-white hover:bg-brand-700", secondary: "border border-line bg-white hover:bg-mist", danger: "border border-red-300 text-red-800 bg-white hover:bg-red-50" }[variant];
  return <button {...p} className={`inline-flex items-center justify-center gap-2 min-h-[44px] rounded-md px-4 py-2.5 text-sm font-medium disabled:opacity-50 ${v} ${className}`} />;
}
export function ConfirmButton({ label, message, onConfirm }: { label: string; message: string; onConfirm: () => void }) {
  const [ask, setAsk] = useState(false);
  if (!ask) return <Button variant="danger" onClick={() => setAsk(true)}>{label}</Button>;
  return <span role="alertdialog" aria-label={message} className="flex flex-wrap items-center gap-2 text-sm"><span className="w-full sm:w-auto">{message}</span>
    <Button variant="danger" onClick={() => { setAsk(false); onConfirm(); }}>Yes, {label.toLowerCase()}</Button><Button variant="secondary" onClick={() => setAsk(false)}>Cancel</Button></span>;
}
const field = "mt-1 min-h-[44px] w-full rounded-md border border-slate-300 bg-white px-3 py-2.5 text-base md:text-sm";
export const Input = ({ label, hint, ...p }: InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) =>
  <label className="block text-sm font-medium">{label}<input {...p} className={field} />{hint && <span className="block text-xs font-normal text-slate-500">{hint}</span>}</label>;
export const Select = ({ label, children, ...p }: SelectHTMLAttributes<HTMLSelectElement> & { label: string }) =>
  <label className="block text-sm font-medium">{label}<select {...p} className={field}>{children}</select></label>;

const prov: Record<string, string> = { patient_reported: "Reported by you", clinician_confirmed: "Clinician confirmed", imported: "Imported" };
export const Provenance = ({ p, verified }: { p: string; verified?: boolean }) =>
  <span className={`rounded-full px-2 py-0.5 text-xs ${p === "clinician_confirmed" ? "bg-teal-50 text-teal-700" : "bg-slate-100 text-slate-700"}`}>{prov[p] || p}{verified ? " · verified" : " · unverified"}</span>;
export const fmt = (d?: string | null) => d ? new Date(d).toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" }) : "—";
export const fmtDT = (iso: string) => new Date(iso).toLocaleString(undefined, { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
export const Tabs = ({ tabs, value, onChange }: { tabs: [string, string][]; value: string; onChange: (v: string) => void }) =>
  <div role="tablist" className="mb-5 flex gap-1 overflow-x-auto border-b border-line">{tabs.map(([k, l]) => <button key={k} role="tab" aria-selected={value === k} onClick={() => onChange(k)}
    className={`min-h-[44px] shrink-0 border-b-2 px-4 text-sm ${value === k ? "border-brand-600 font-semibold text-brand-700" : "border-transparent text-slate-600"}`}>{l}</button>)}</div>;
