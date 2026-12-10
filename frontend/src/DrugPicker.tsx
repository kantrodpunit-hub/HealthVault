import { useEffect, useId, useRef, useState } from "react";
import { Search, X } from "lucide-react";
import { api } from "./api";
import { Banner, Button } from "./ui";

/** One product from the medicine list (GET /drugs/search). */
export type Drug = { id: string; name: string; composition: string; ingredients: { name: string; strength: string | null }[]; manufacturer: string | null; pack: string | null; discontinued: boolean };
/** What the form holds: a picked product, or (patients only, opt-in) plain text that the safety check will report as "not checked". */
export type DrugChoice = { drug: Drug | null; custom: string };
export const NO_DRUG: DrugChoice = { drug: null, custom: "" };
export const hasChoice = (c: DrugChoice | undefined) => !!c && (!!c.drug || !!c.custom.trim());
/** Request body fields for a choice: a pick sends only its id (the server supplies name and ingredients). */
export const choiceBody = (c: DrugChoice) => (c.drug ? { drug_id: c.drug.id } : { medication: c.custom.trim() });

let metaCache: any = null;
function useListInfo() {
  const [meta, setMeta] = useState<any>(metaCache);
  useEffect(() => { if (!metaCache) api("/drugs/meta").then((m) => { metaCache = m; setMeta(m); }).catch(() => {}); }, []);
  return meta;
}

type Props = {
  label: string; value: DrugChoice; onChange: (c: DrugChoice) => void;
  /** Patients may add a medicine that is not on the list as plain text. Doctors may not. */
  allowCustom?: boolean;
  /** Past medicines may be discontinued; new prescriptions should not be. */
  includeDiscontinued?: boolean;
  hint?: string;
};

export function DrugPicker({ label, value, onChange, allowCustom = false, includeDiscontinued = false, hint }: Props) {
  const uid = useId(); const inputId = `${uid}-in`, listId = `${uid}-list`;
  const [text, setText] = useState(""); const [results, setResults] = useState<Drug[] | null>(null); const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1); const [busy, setBusy] = useState(false); const [err, setErr] = useState<string | null>(null);
  const latest = useRef(0); const meta = useListInfo();

  // Debounced search; only the newest request may update the list (a slow older response must not overwrite a newer one).
  useEffect(() => {
    const q = text.trim();
    if (q.length < 2) { latest.current++; setResults(null); setBusy(false); setErr(null); return; }
    const id = ++latest.current; setBusy(true);
    const t = setTimeout(() => {
      api<{ results: Drug[] }>(`/drugs/search?q=${encodeURIComponent(q)}&limit=10${includeDiscontinued ? "&include_discontinued=true" : ""}`)
        .then((r) => { if (id === latest.current) { setResults(r.results); setActive(r.results.length ? 0 : -1); setErr(null); } })
        .catch((e) => { if (id === latest.current) { setResults(null); setErr(e.message); } })
        .finally(() => { if (id === latest.current) setBusy(false); });
    }, 200);
    return () => clearTimeout(t);
  }, [text, includeDiscontinued]);

  const pick = (d: Drug) => { onChange({ drug: d, custom: "" }); setText(""); setResults(null); setOpen(false); };
  const useCustom = () => { onChange({ drug: null, custom: text.trim() }); setText(""); setResults(null); setOpen(false); };
  const clear = () => onChange(NO_DRUG);

  function onKey(e: React.KeyboardEvent) {
    if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); if (results?.length) setActive((a) => (a + 1) % results.length); }
    else if (e.key === "ArrowUp") { e.preventDefault(); if (results?.length) setActive((a) => (a <= 0 ? results.length - 1 : a - 1)); }
    else if (e.key === "Enter") { if (open && results && active >= 0 && results[active]) { e.preventDefault(); pick(results[active]); } else if (open) e.preventDefault(); }
    else if (e.key === "Escape") { if (open) { e.preventDefault(); setOpen(false); } }
  }

  // ----- a choice has been made: show it, with a way to change it
  if (value.drug || value.custom) {
    const d = value.drug;
    return <div><span className="block text-sm font-medium">{label}</span>
      <div className="mt-1 flex items-start justify-between gap-3 rounded-md border border-brand-100 bg-brand-50 p-3 text-sm" data-testid="drug-selected">
        <div>
          <p className="font-semibold">{d ? d.name : value.custom}{d?.discontinued && <span className="ml-2 rounded bg-slate-200 px-1.5 py-0.5 text-xs font-normal">discontinued</span>}</p>
          {d ? <p className="text-slate-700">{d.composition || "Ingredients not listed"}{d.pack ? ` · ${d.pack}` : ""}{d.manufacturer ? ` · ${d.manufacturer}` : ""}</p>
             : <p className="text-amber-900">Entered as plain text. It is not on the medicine list, so the safety check cannot look at its ingredients.</p>}
        </div>
        <Button type="button" variant="secondary" className="shrink-0" onClick={clear} aria-label={`Change ${label.toLowerCase()}`}><X className="h-4 w-4" aria-hidden />Change</Button>
      </div></div>;
  }

  const q = text.trim(); const showList = open && q.length >= 2;
  return <div className="relative">
    <label htmlFor={inputId} className="block text-sm font-medium">{label}</label>
    <div className="relative mt-1">
      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" aria-hidden />
      <input id={inputId} role="combobox" aria-expanded={showList} aria-controls={listId} aria-autocomplete="list" autoComplete="off" spellCheck={false}
        aria-activedescendant={showList && active >= 0 ? `${listId}-${active}` : undefined}
        className="min-h-[44px] w-full rounded-md border border-slate-300 bg-white py-2.5 pl-9 pr-3 text-base md:text-sm" placeholder="Start typing a brand or generic name"
        value={text} onChange={(e) => { setText(e.target.value); setOpen(true); }} onFocus={() => setOpen(true)} onBlur={() => setOpen(false)} onKeyDown={onKey} />
    </div>
    <span className="block text-xs text-slate-500">{hint || "Choose a medicine from the list. Type at least 2 letters."}</span>
    <div role="status" aria-live="polite" className="sr-only">{busy ? "Searching" : showList && results ? `${results.length} matches` : ""}</div>
    {showList && <ul id={listId} role="listbox" aria-label={`${label} matches`} className="absolute z-20 mt-1 max-h-72 w-full overflow-auto rounded-md border border-line bg-white shadow-lg">
      {err ? <li className="p-3 text-sm text-red-800">{err}</li>
        : busy && !results ? <li className="p-3 text-sm text-slate-600">Searching…</li>
        : results && results.length === 0 ? <li className="space-y-2 p-3 text-sm text-slate-700">
            <p>No medicine on the list matches “{q}”. Check the spelling, or try the generic (salt) name.</p>
            {allowCustom && <button type="button" className="min-h-[44px] rounded-md border border-line px-3 text-left hover:bg-mist" onMouseDown={(e) => e.preventDefault()} onClick={useCustom}>
              Use “{q}” as plain text <span className="block text-xs text-slate-600">It will not be checked for safety.</span></button>}</li>
        : (results || []).map((d, i) => <li key={d.id} id={`${listId}-${i}`} role="option" aria-selected={i === active}
            onMouseDown={(e) => e.preventDefault()} onClick={() => pick(d)} onMouseEnter={() => setActive(i)}
            className={`cursor-pointer border-b border-line px-3 py-2 text-sm last:border-b-0 ${i === active ? "bg-brand-50" : ""}`}>
            <span className="font-medium">{d.name}</span>{d.discontinued && <span className="ml-2 rounded bg-slate-200 px-1.5 py-0.5 text-xs">discontinued</span>}
            <span className="block text-xs text-slate-600">{d.composition || "Ingredients not listed"}{d.pack ? ` · ${d.pack}` : ""}</span></li>)}
      {!err && results && results.length > 0 && allowCustom && <li className="border-t border-line p-2 text-xs text-slate-600">Not here? Keep typing, or <button type="button" className="underline" onMouseDown={(e) => e.preventDefault()} onClick={useCustom}>use “{q}” as plain text</button> (not safety-checked).</li>}
    </ul>}
    {meta && (!meta.loaded
      ? <div className="mt-2"><Banner tone="warn" title="No medicine list is loaded">An administrator needs to import it (see the README). Until then medicines cannot be picked.</Banner></div>
      : meta.is_sample ? <p className="mt-1 text-xs text-amber-800">Demo list: only {meta.count} sample medicines are loaded. Import the full dataset for real use.</p>
      : <p className="mt-1 text-xs text-slate-500">{meta.count.toLocaleString()} medicines · {meta.label}. Names and ingredients only; not clinically reviewed.</p>)}
  </div>;
}
