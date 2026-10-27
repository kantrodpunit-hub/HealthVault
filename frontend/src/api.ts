const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";
const MOCK = !!import.meta.env.VITE_MOCK;
const store = { get: (k: string) => { try { return sessionStorage.getItem(k); } catch { return null; } }, set: (k: string, v: string) => { try { sessionStorage.setItem(k, v); } catch {} }, del: (k: string) => { try { sessionStorage.removeItem(k); } catch {} } };
let token: string | null = MOCK ? null : store.get("hv_token");
let refreshToken: string | null = MOCK ? null : store.get("hv_refresh");
let onUnauthorized: () => void = () => {};
export const setToken = (t: string | null, r?: string | null) => {
  token = t; if (r !== undefined) refreshToken = r;
  t ? store.set("hv_token", t) : store.del("hv_token"); refreshToken ? store.set("hv_refresh", refreshToken) : store.del("hv_refresh");
};
export const getRefreshToken = () => refreshToken;
export const setUnauthorizedHandler = (f: () => void) => { onUnauthorized = f; };

function message(d: any): string {
  if (!d) return "Something went wrong. Try again.";
  if (typeof d.detail === "string") return d.detail;
  if (d.detail && typeof d.detail.message === "string") return d.detail.message;
  if (Array.isArray(d.detail)) return d.detail.map((e: any) => `${(e.loc || []).slice(1).join(".")}: ${e.msg}`).join("; ");
  return "Something went wrong. Try again.";
}
let refreshing: Promise<boolean> | null = null;  // single flight: parallel requests share one refresh
function tryRefresh(): Promise<boolean> {
  if (!refreshToken) return Promise.resolve(false);
  refreshing ??= fetch(BASE + "/auth/refresh", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh_token: refreshToken }) })
    .then(async (r) => { if (!r.ok) return false; const d = await r.json(); setToken(d.access_token, d.refresh_token); return true; })
    .catch(() => false).finally(() => { refreshing = null; });
  return refreshing;
}
export async function api<T = any>(path: string, opts: { method?: string; body?: unknown } = {}, retried = false): Promise<T> {
  if (MOCK) { const { mock } = await import("./mock"); return mock(path, opts) as Promise<T>; }
  let res: Response;
  try {
    res = await fetch(BASE + path, { method: opts.method || "GET",
      headers: { "Content-Type": "application/json", ...(token ? { Authorization: `Bearer ${token}` } : {}) },
      body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined });
  } catch { throw new Error("Can’t reach the server. Check that the backend is running."); }
  if (res.status === 401 && token && !path.startsWith("/auth/")) {
    if (!retried && (await tryRefresh())) return api<T>(path, opts, true);
    onUnauthorized(); throw new Error("Your session expired. Log in again.");
  }
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) { const e: any = new Error(message(data)); e.status = res.status; e.data = data; throw e; }
  return data as T;
}
