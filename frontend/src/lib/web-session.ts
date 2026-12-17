import { randomBytes } from "node:crypto";
import { createClient } from "redis";
import { cookies } from "next/headers";
import * as oidc from "openid-client";

export const sessionCookie = "__Host-nova-session";
export const companyCookie = "__Host-nova-company";
export async function selectedCompany() {
  const id = (await cookies()).get(companyCookie)?.value;
  return id && /^[1-9][0-9]{0,17}$/.test(id) ? id : undefined;
}
export const flowCookie = "__Host-nova-flow";
export const secureCookie = { httpOnly: true, secure: true, sameSite: "lax" as const, path: "/" };
export const enabled = () => process.env.NEXT_PUBLIC_NOVA_PROTECTED === "true" || process.env.APP_ENV === "production" || Boolean(process.env.OIDC_ISSUER) || process.env.NODE_ENV === "production" && process.env.APP_ENV !== "development";

export function required(name: string) {
  const value = process.env[name];
  if (!value) throw new Error("Incomplete sign-in configuration");
  return value;
}
export function httpsUrl(name: string) {
  const value = new URL(required(name));
  if (value.protocol !== "https:" || value.username || value.password || value.search || value.hash) throw new Error("Invalid service URL");
  return value;
}
export const webOrigin = () => httpsUrl("OIDC_WEB_ORIGIN").origin;
export const callback = () => new URL("/auth/callback", webOrigin()).href;
export const key = () => randomBytes(32).toString("hex");
export async function provider() {
  const config = await oidc.discovery(httpsUrl("OIDC_ISSUER"), required("OIDC_CLIENT_ID"), required("OIDC_CLIENT_SECRET"));
  oidc.enableNonRepudiationChecks(config);
  return config;
}

function connectStore() {
  const url = required("OIDC_SESSION_REDIS_URL");
  if (!url.startsWith("rediss://")) throw new Error("Session storage requires TLS");
  const client = createClient({ url, disableOfflineQueue: true, socket: { reconnectStrategy: false, connectTimeout: 4000 } });
  client.on("error", () => console.error("Session store unavailable"));
  return client.connect();
}
let connection: ReturnType<typeof connectStore> | undefined;
export async function store() {
  connection ??= connectStore();
  try {
    const client = await connection;
    if (client.isReady) return client;
    throw new Error("Session store unavailable");
  } catch (error) {
    connection = undefined;
    throw error;
  }
}
export async function cookieId(name: string) {
  const value = (await cookies()).get(name)?.value;
  return value && /^[a-f0-9]{64}$/.test(value) ? value : undefined;
}
export async function sessionToken() {
  const id = await cookieId(sessionCookie);
  return id ? (await store()).get("nova:session:" + id) : null;
}