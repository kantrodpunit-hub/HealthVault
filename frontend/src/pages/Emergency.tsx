import { useEffect, useState } from "react"; import QRCode from "qrcode";
import { useAuth } from "../auth"; import { api } from "../api"; import { todayIso } from "../catalog";
import { PageHeader, Card, H2, Button, Input, Banner, ErrorMsg, Spinner, useAsync } from "../ui";
export default function Emergency() {
  const { user } = useAuth(); const key = `hv-emergency-${user!.id}`;
  const { data, error, loading } = useAsync(() => Promise.all(["allergies", "prescriptions"].map((p) => api<any[]>(`/patients/${user!.id}/${p}`))), []);
  const [s, setS] = useState<{ name: string; contact: string; phone: string; show: string[] }>(() => {
    const empty = { name: "", contact: "", phone: "", show: [] };
    try { return { ...empty, ...JSON.parse(localStorage.getItem(key) || "{}") }; } catch { return empty; } });
  const [qr, setQr] = useState(""); const [err, setErr] = useState<string | null>(null);
  useEffect(() => { try { localStorage.setItem(key, JSON.stringify(s)); } catch { /* storage blocked */ } }, [s]);
  const live = (x: any) => !x.superseded_at;
  const allergies = (data?.[0] || []).filter(live).map((a) => ({ id: a.id, text: `${a.substance} (${a.severity})` }));
  const meds = (data?.[1] || []).filter((p) => live(p) && (!p.end_date || p.end_date >= todayIso())).map((p) => ({ id: p.id, text: [p.medication, p.dosage, p.frequency].filter(Boolean).join(" ") }));
  const picked = (l: { id: string; text: string }[]) => l.filter((x) => s.show.includes(x.id)).map((x) => "- " + x.text);
  const a = picked(allergies), md = picked(meds);
  const lines = [s.name && `Name: ${s.name}`, a.length && ["ALLERGIES:", ...a].join("\n"), md.length && ["CURRENT MEDICINES:", ...md].join("\n"), (s.contact || s.phone) && `EMERGENCY CONTACT: ${s.contact} ${s.phone}`].filter(Boolean);
  const text = lines.length && data ? ["EMERGENCY CARD", ...lines, `Selected items only, may be incomplete. Made ${todayIso()}.`].join("\n") : "";
  useEffect(() => { let stale = false; setQr(""); setErr(null);
    if (text) QRCode.toDataURL(text, { width: 320, margin: 4 }).then((u) => !stale && setQr(u)).catch(() => !stale && setErr("Too much to fit in one QR code. Untick some items."));
    return () => { stale = true; }; }, [text]);
  const toggle = (id: string) => setS({ ...s, show: s.show.includes(id) ? s.show.filter((x) => x !== id) : [...s.show, id] });
  const group = (title: string, list: { id: string; text: string }[]) => <fieldset className="mt-4"><legend className="font-semibold">{title}</legend>
    {list.length ? list.map((x) => <label key={x.id} className="flex gap-2 py-1 text-sm"><input type="checkbox" checked={s.show.includes(x.id)} onChange={() => toggle(x.id)} />{x.text}</label>) : <p className="text-sm text-slate-600">None recorded.</p>}</fieldset>;
  if (loading) return <Spinner />;
  return <>
    <PageHeader title="Emergency card" sub="Choose what to reveal. Only filled or ticked items go into the QR code." />
    <ErrorMsg msg={error || err} />
    <div className="mb-5 print:hidden"><Banner tone="warn" title="Anyone who scans this can read it">A printed or saved copy cannot be recalled. Make a new one when your allergies or medicines change.</Banner></div>
    <div className="grid gap-5 md:grid-cols-2">
      <div className="print:hidden"><Card><H2>What to show</H2><div className="space-y-3">
        <Input label="Your name" value={s.name} onChange={(e) => setS({ ...s, name: e.target.value })} />
        <Input label="Emergency contact" value={s.contact} onChange={(e) => setS({ ...s, contact: e.target.value })} />
        <Input label="Contact phone" type="tel" value={s.phone} onChange={(e) => setS({ ...s, phone: e.target.value })} hint="Contact and choices are saved in this browser only." /></div>
        {group("Allergies", allergies)}{group("Current medicines", meds)}</Card></div>
      <Card><H2>Your card</H2>{qr ? <><img src={qr} alt="Emergency card QR code" className="mx-auto w-64" /><pre className="whitespace-pre-wrap text-sm">{text}</pre>
        <div className="mt-3 flex gap-3 print:hidden"><Button onClick={() => window.print()}>Print</Button><a className="self-center underline" href={qr} download="emergency-card.png">Download QR</a></div></> : <p className="text-sm text-slate-600">Add a detail or tick an item to create the code.</p>}</Card>
    </div>
  </>;
}
