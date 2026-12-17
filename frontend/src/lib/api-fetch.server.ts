import { enabled, httpsUrl, selectedCompany, sessionToken } from "./web-session";
export async function apiFetch(input: string, init?: RequestInit) {
  if (!enabled()) return fetch(input, init);
  if (!input.startsWith("/api/backend/")) throw new Error("Protected API address required");
  const url = httpsUrl("OIDC_API_BASE_URL");
  const local = new URL(input, "https://local.invalid");
  if (!local.pathname.startsWith("/api/backend/")) throw new Error("Invalid API path");
  url.pathname = url.pathname.replace(/\/$/, "") + local.pathname.slice("/api/backend".length);
  url.search = local.search;
  const token = await sessionToken();
  if (!token) return new Response(null, {status: 401});
  const headers = new Headers(init?.headers);
  const company = await selectedCompany();
  if (company) headers.set("X-Nova-Company", company);
  headers.set("Authorization", "Bearer " + token);
  return fetch(url, {...init, headers, cache: "no-store", redirect: "error"});
}