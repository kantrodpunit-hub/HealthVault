import { useState, useEffect } from "react";
import { Routes, Route, Navigate, NavLink, Outlet, Link, useLocation } from "react-router-dom";
import { Home, ShieldAlert, Pill, Stethoscope, Activity, Users, Search, Settings, LogOut, HeartPulse, ClipboardList, FlaskConical, ShieldCheck, UserCog, Menu, X, CalendarDays, TestTube2, FileText, BookOpen } from "lucide-react";
import { useAuth } from "./auth"; import { Banner } from "./ui";
import Landing from "./pages/Landing"; import AuthPage from "./pages/AuthPage"; import Dashboard from "./pages/Dashboard";
import { Allergies, Diagnoses, Medications } from "./pages/Records"; import Safety from "./pages/Safety"; import Symptoms from "./pages/Symptoms";
import Emergency from "./pages/Emergency"; import { DoctorDirectory, DoctorProfile } from "./pages/Doctors"; import SettingsPage from "./pages/SettingsPage";
import { DoctorHome, PatientView } from "./pages/DoctorHome"; import Admin from "./pages/Admin";
import Guide from "./pages/Guide"; import Appointments from "./pages/Appointments"; import Labs from "./pages/Labs"; import LabReports from "./pages/LabReports"; import LabStaff from "./pages/LabStaff";

const nav = {
  patient: [["/app", "Dashboard", Home], ["/app/allergies", "Allergies", ShieldAlert], ["/app/diagnoses", "Medical history", ClipboardList], ["/app/medications", "Medication history", Pill],
    ["/app/symptoms", "Symptom guidance", Activity], ["/app/safety", "Medication safety", ShieldCheck], ["/app/emergency", "Emergency card", HeartPulse], ["/app/doctors", "Find a doctor", Search], ["/app/appointments", "Appointments", CalendarDays], ["/app/labs", "Book lab tests", TestTube2], ["/app/lab-reports", "Lab reports", FileText], ["/app/guide", "Health guide", BookOpen], ["/app/settings", "Privacy & sharing", Settings]],
  doctor: [["/app", "My patients", Users], ["/app/appointments", "Appointments", CalendarDays], ["/app/guide", "Health guide", BookOpen], ["/app/profile", "My profile", UserCog], ["/app/doctors", "Doctor directory", Search]],
  admin: [["/app", "Credential review", UserCog]],
  lab: [["/app", "Lab bookings", TestTube2]],
} as const;

const short: Record<string, string> = { "/app": "Home", "/app/medications": "Medicines", "/app/symptoms": "Symptoms", "/app/safety": "Safety" };
function Shell() {
  const { user, logout } = useAuth(); const [open, setOpen] = useState(false); const loc = useLocation();
  useEffect(() => setOpen(false), [loc.pathname]);
  useEffect(() => { window.scrollTo(0, 0); }, [loc.pathname]);
  if (!user) return <Navigate to="/login" replace />;
  const items = nav[user.role];
  const primary = user.role === "patient" ? items.filter(([to]) => to in short) : items;
  const row = ({ isActive }: { isActive: boolean }) => `flex min-h-[44px] shrink-0 items-center gap-3 rounded-md px-3 py-2 text-sm ${isActive ? "bg-brand-50 font-semibold text-brand-700" : "text-slate-700 hover:bg-mist"}`;
  return <div className="min-h-screen md:flex">
    <aside className="hidden border-line bg-white md:block md:min-h-screen md:w-64 md:border-r">
      <div className="p-4"><Link to="/" className="flex items-center gap-2 font-display text-xl font-semibold text-brand-700"><HeartPulse className="h-6 w-6 text-teal-600" aria-hidden />HealthVault</Link>
        <p className="pt-1 text-xs text-slate-500">Prototype · not clinically validated</p></div>
      <nav aria-label="Main" className="flex flex-col gap-1 px-3 pb-3">
        {items.map(([to, label, Icon]) => <NavLink key={to} to={to} end={to === "/app"} className={row}><Icon className="h-4 w-4" aria-hidden />{label}</NavLink>)}
        <button onClick={logout} className="mt-4 flex min-h-[44px] items-center gap-3 rounded-md px-3 py-2 text-sm text-slate-700 hover:bg-mist"><LogOut className="h-4 w-4" aria-hidden />Log out</button></nav>
    </aside>
    <header className="sticky top-[env(safe-area-inset-top,0px)] z-40 flex h-14 items-center justify-between border-b border-line bg-white px-4 md:hidden">
      <Link to="/app" className="flex items-center gap-2 font-display text-lg font-semibold text-brand-700"><HeartPulse className="h-5 w-5 text-teal-600" aria-hidden />HealthVault</Link>
      <button onClick={() => setOpen(!open)} aria-expanded={open} aria-label={open ? "Close menu" : "Open menu"} className="flex h-11 w-11 items-center justify-center rounded-md hover:bg-mist">{open ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}</button>
    </header>
    {open && <nav aria-label="All pages" className="fixed inset-x-0 bottom-[calc(4rem+env(safe-area-inset-bottom,0px))] top-[calc(3.5rem+env(safe-area-inset-top,0px))] z-30 flex flex-col gap-1 overflow-y-auto bg-white p-3 md:hidden">
      {items.map(([to, label, Icon]) => <NavLink key={to} to={to} end={to === "/app"} className={row}><Icon className="h-5 w-5" aria-hidden />{label}</NavLink>)}
      <button onClick={logout} className="mt-3 flex min-h-[44px] items-center gap-3 rounded-md border border-line px-3 py-2 text-sm"><LogOut className="h-5 w-5" aria-hidden />Log out</button>
      <p className="px-3 pt-3 text-xs text-slate-500">Prototype · not clinically validated</p></nav>}
    <main className="min-w-0 flex-1 p-4 pb-28 md:p-8 md:pb-8"><div className="mx-auto max-w-5xl">{import.meta.env.VITE_MOCK && <div className="mb-5"><Banner>Preview mode: sample data lives in this tab and resets when you reload. Nothing is saved or sent anywhere.</Banner></div>}<Outlet /></div></main>
    <nav aria-label="Quick access" className="fixed inset-x-0 bottom-0 z-40 flex border-t border-line bg-white pb-[env(safe-area-inset-bottom,0px)] md:hidden">
      {primary.map(([to, label, Icon]) => <NavLink key={to} to={to} end={to === "/app"} className={({ isActive }) => `flex h-16 flex-1 flex-col items-center justify-center gap-1 text-[11px] ${isActive ? "font-semibold text-brand-700" : "text-slate-600"}`}><Icon className="h-5 w-5" aria-hidden />{short[to] || label}</NavLink>)}
      {user.role === "patient" && <button onClick={() => setOpen(!open)} className={`flex h-16 flex-1 flex-col items-center justify-center gap-1 text-[11px] ${open ? "font-semibold text-brand-700" : "text-slate-600"}`}><Menu className="h-5 w-5" aria-hidden />More</button>}
    </nav>
  </div>;
}
const Home_ = () => { const { user } = useAuth(); return user?.role === "doctor" ? <DoctorHome /> : user?.role === "admin" ? <Admin /> : user?.role === "lab" ? <LabStaff /> : <Dashboard />; };
export default function App() {
  return <Routes>
    <Route path="/" element={<Landing />} /><Route path="/login" element={<AuthPage mode="login" />} /><Route path="/register" element={<AuthPage mode="register" />} />
    <Route path="/app" element={<Shell />}>
      <Route index element={<Home_ />} />
      <Route path="allergies" element={<Allergies />} /><Route path="diagnoses" element={<Diagnoses />} /><Route path="medications" element={<Medications />} />
      <Route path="symptoms" element={<Symptoms />} /><Route path="safety" element={<Safety />} /><Route path="emergency" element={<Emergency />} />
      <Route path="doctors" element={<DoctorDirectory />} /><Route path="doctors/:id" element={<DoctorProfile />} /><Route path="settings" element={<SettingsPage />} /><Route path="guide" element={<Guide />} /><Route path="appointments" element={<Appointments />} /><Route path="labs" element={<Labs />} /><Route path="lab-reports" element={<LabReports />} />
      <Route path="profile" element={<DoctorHome profileOnly />} /><Route path="patients/:id" element={<PatientView />} />
    </Route>
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>;
}
