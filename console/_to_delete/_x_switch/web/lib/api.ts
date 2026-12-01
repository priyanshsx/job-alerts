// Talking to the API. Every call goes through here.
export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// The workspace picked in the sidebar switcher, sent with every call (the API answers for that one only)
const WS_KEY = "haim_workspace";
export function currentWorkspace(): string | null {
  if (typeof window === "undefined") return null;
  try { return window.localStorage.getItem(WS_KEY); } catch { return null; }
}
export function switchWorkspace(name: string) {
  try { window.localStorage.setItem(WS_KEY, name); } catch { /* private mode: this tab only */ }
  window.location.href = "/";                      // a clean start: nothing from the last workspace stays on screen
}

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(currentWorkspace() ? { "X-Workspace": currentWorkspace() as string } : {}),
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch { /* not JSON */ }
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export const fetcher = <T,>(path: string) => call<T>(path);
export const api = {
  get: <T,>(path: string) => call<T>(path),
  post: <T,>(path: string, body?: unknown) => call<T>(path, { method: "POST", body: JSON.stringify(body ?? {}) }),
  put: <T,>(path: string, body: unknown) => call<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  patch: <T,>(path: string, body: unknown) => call<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
  del: <T,>(path: string) => call<T>(path, { method: "DELETE" }),
};
