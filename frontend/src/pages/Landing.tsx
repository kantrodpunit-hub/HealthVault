import { Link } from "react-router-dom";
import { HeartPulse } from "lucide-react";
export default function Landing() {
  return <div className="min-h-screen bg-white">
    <header className="mx-auto flex max-w-5xl items-center justify-between p-5">
      <span className="flex items-center gap-2 font-display text-xl font-semibold text-brand-700"><HeartPulse className="h-6 w-6 text-teal-600" aria-hidden />HealthVault</span>
      <nav className="flex gap-3 text-sm"><Link className="px-3 py-2" to="/login">Log in</Link><Link className="rounded-md bg-brand-600 px-4 py-2 font-medium text-white" to="/register">Create account</Link></nav>
    </header>
    <section className="mx-auto max-w-5xl px-5 py-10 md:py-16">
      <h1 className="max-w-3xl text-3xl font-semibold leading-tight sm:text-4xl md:text-5xl">One medical record that remembers what you and your doctors have tried.</h1>
      <p className="mt-5 max-w-2xl text-lg text-slate-600">Keep allergies, medicines and past treatments in one place. Check a medicine against what’s on file before you ask your doctor about it. Share with a clinician only when you choose to, and take that access back whenever you like.</p>
      <div className="mt-8 flex flex-col gap-3 sm:flex-row"><Link className="rounded-md bg-brand-600 px-5 py-3 text-center font-medium text-white" to="/register">Start your record</Link><Link className="rounded-md border border-line px-5 py-3 text-center font-medium" to="/login">Log in</Link></div>
    </section>
    <section className="border-t border-line bg-mist">
      <div className="mx-auto grid max-w-5xl gap-8 p-5 py-12 md:grid-cols-3">
        {[["Medication checks that show their work", "Every warning names its reason and source. A medicine we can’t recognise is reported as unchecked, never as safe."],
          ["Urgent symptoms come first", "If what you describe could be an emergency, you see that straight away, before any other analysis."],
          ["Honest about uncertainty", "Doctor comparisons hide outcome statistics when there isn’t enough data, and show sample sizes when there is."]].map(([t, d]) =>
          <div key={t}><h2 className="text-xl font-semibold">{t}</h2><p className="mt-2 text-slate-600">{d}</p></div>)}
      </div>
    </section>
    <footer className="mx-auto max-w-5xl p-5 text-sm text-slate-600">HealthVault is a rule-based decision-support prototype. It uses no AI. It does not diagnose, prescribe or replace professional care, and it has not been clinically validated. In an emergency, call your local emergency number.</footer>
  </div>;
}
