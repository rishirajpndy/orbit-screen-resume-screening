const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem("orbit_token");
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem("orbit_token", token);
  } else {
    window.localStorage.removeItem("orbit_token");
  }
}

export class ApiError extends Error {
  status: number;
  requestId?: string;

  constructor(message: string, status: number, requestId?: string) {
    super(message);
    this.status = status;
    this.requestId = requestId;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers);
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
    cache: "no-store",
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    let requestId: string | undefined;
    try {
      const data = await response.json();
      detail = data.detail || detail;
      requestId = data.request_id;
    } catch {
      // ignore non-json error bodies
    }
    throw new ApiError(detail, response.status, requestId);
  }

  return response.json() as Promise<T>;
}

export function getResumeDownloadUrl(candidateId: string): string {
  return `${API_BASE}/candidates/${candidateId}/resume`;
}
