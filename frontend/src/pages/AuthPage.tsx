import { useState, FormEvent } from "react"; import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth"; import { Button, Input, Select, ErrorMsg, Card, Banner } from "../ui";
export default function AuthPage({ mode }: { mode: "login" | "register" }) {
  const { login, register } = useAuth(); const nav = useNavigate();
  const [f, setF] = useState({ email: "", password: "", full_name: "", role: "patient" }); const [err, setErr] = useState<string | null>(null); const [busy, setBusy] = useState(false);
  const set = (k: string) => (e: any) => setF({ ...f, [k]: e.target.value });
  async function submit(e: FormEvent) {
    e.preventDefault(); setErr(null); setBusy(true);
    try { if (mode === "register") await register(f); await login(f.email, f.password); nav("/app"); } catch (x: any) { setErr(x.message); } finally { setBusy(false); }
  }
  return <div className="flex min-h-screen items-center justify-center bg-mist p-4"><Card className="w-full max-w-md">
    <h1 className="mb-1 text-3xl font-semibold">{mode === "login" ? "Log in" : "Create your account"}</h1>
    <p className="mb-5 text-sm text-slate-600">{mode === "login" ? "Welcome back." : "Your record stays private unless you choose to share it."}</p>
    <form onSubmit={submit} className="space-y-4">
      {mode === "register" && <><Input label="Full name" required value={f.full_name} onChange={set("full_name")} />
        <Select label="I am a" value={f.role} onChange={set("role")}><option value="patient">Patient</option><option value="doctor">Doctor</option></Select></>}
      <Input label="Email" type="email" required autoComplete="email" value={f.email} onChange={set("email")} />
      <Input label="Password" type="password" required minLength={mode === "register" ? 10 : 1} autoComplete={mode === "login" ? "current-password" : "new-password"} hint={mode === "register" ? "At least 10 characters." : undefined} value={f.password} onChange={set("password")} />
      <ErrorMsg msg={err} />
      <Button type="submit" disabled={busy} className="w-full">{busy ? "Please wait…" : mode === "login" ? "Log in" : "Create account"}</Button>
    </form>
    <p className="mt-4 text-sm">{mode === "login" ? <>New here? <Link className="text-brand-700 underline" to="/register">Create an account</Link></> : <>Have an account? <Link className="text-brand-700 underline" to="/login">Log in</Link></>}</p>
    {import.meta.env.VITE_MOCK && <div className="mt-4 border-t border-line pt-4"><p className="mb-2 text-sm font-medium">Preview the app as</p><div className="flex flex-wrap gap-2">
      {[["Patient", "demo.patient@example.test"], ["Doctor", "alder@example.test"], ["Admin", "demo.admin@example.test"]].map(([l, em]) =>
        <Button key={l} type="button" variant="secondary" onClick={async () => { try { await login(em, "demo-password-123"); nav("/app"); } catch (x: any) { setErr(x.message); } }}>{l}</Button>)}</div></div>}
    <div className="mt-4"><Banner>Password reset isn’t available yet in this prototype.</Banner></div>
  </Card></div>;
}
