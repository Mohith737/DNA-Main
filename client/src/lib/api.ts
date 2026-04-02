type HttpMethod = "GET" | "HEAD" | "POST" | "PUT" | "PATCH" | "DELETE";

const CSRF_STORAGE_KEY = "ts_csrf";
const CSRF_COOKIE_NAME = "ts_csrf";

const readCookie = (name: string): string | undefined => {
  if (typeof document === "undefined") return undefined;
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : undefined;
};

const readCsrfToken = (): string | undefined => {
  if (typeof window === "undefined") return undefined;
  const stored = sessionStorage.getItem(CSRF_STORAGE_KEY);
  if (stored) return stored;
  const fromCookie = readCookie(CSRF_COOKIE_NAME);
  if (fromCookie) {
    sessionStorage.setItem(CSRF_STORAGE_KEY, fromCookie);
    return fromCookie;
  }
  return undefined;
};

export const writeCsrfToken = (token: string) => {
  if (typeof window === "undefined") return;
  sessionStorage.setItem(CSRF_STORAGE_KEY, token);
};

export const clearCsrfToken = () => {
  if (typeof window === "undefined") return;
  sessionStorage.removeItem(CSRF_STORAGE_KEY);
};

const ensureCsrfToken = async (): Promise<string | undefined> => readCsrfToken();

export async function api<T>(
  input: string,
  init: RequestInit = {},
  method: HttpMethod = "GET",
): Promise<T> {
  const headers = new Headers(init.headers);

  if (method !== "GET" && method !== "HEAD") {
    const csrf = await ensureCsrfToken();
    if (csrf) {
      headers.set("X-CSRF-Token", csrf);
    }
    if (!headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
  }

  const response = await fetch(input, {
    ...init,
    method,
    headers,
    credentials: "include",
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || response.statusText);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export type User = {
  id: number;
  email: string;
  full_name: string;
};

export type Client = {
  id: number;
  name: string;
  is_active: boolean;
};

export type Project = {
  id: number;
  client_id: number;
  name: string;
  is_active: boolean;
};

export type TimesheetEntry = {
  id: number;
  user_id: number;
  project_id: number;
  work_date: string;
  minutes: number;
  description?: string | null;
};

export type TimesheetWeek = {
  id: number;
  user_id: number;
  week_start: string;
  status: string;
};
