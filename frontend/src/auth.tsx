import { createContext, useContext, useState, useEffect, ReactNode } from "react";
import { api, setToken, getRefreshToken, setUnauthorizedHandler } from "./api";
export type User = { id: string; role: "patient" | "doctor" | "admin" | "lab"; name: string };
type Ctx = { user: User | null; login: (e: string, p: string) => Promise<User>; register: (b: any) => Promise<void>; logout: () => void };
const AuthCtx = createContext<Ctx>(null as any);
export const useAuth = () => useContext(AuthCtx);
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => { if (import.meta.env.VITE_MOCK) return null; try { return JSON.parse(sessionStorage.getItem("hv_user") || "null"); } catch { return null; } });
  const logout = () => { const rt = getRefreshToken(); if (rt && !import.meta.env.VITE_MOCK) api("/auth/logout", { method: "POST", body: { refresh_token: rt } }).catch(() => {}); setToken(null, null); try { sessionStorage.removeItem("hv_user"); } catch {} setUser(null); };
  useEffect(() => setUnauthorizedHandler(logout), []);
  const login = async (email: string, password: string) => {
    const r = await api("/auth/login", { method: "POST", body: { email, password } });
    setToken(r.access_token, r.refresh_token ?? null);
    const u: User = { id: r.user_id, role: r.role, name: r.full_name };
    try { sessionStorage.setItem("hv_user", JSON.stringify(u)); } catch {} setUser(u); return u;
  };
  const register = async (b: any) => { await api("/auth/register", { method: "POST", body: b }); };
  return <AuthCtx.Provider value={{ user, login, register, logout }}>{children}</AuthCtx.Provider>;
}
