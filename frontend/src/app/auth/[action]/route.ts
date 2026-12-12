import * as oidc from "openid-client";
import { NextResponse } from "next/server";
import { callback, companyCookie, cookieId, httpsUrl, sessionToken, flowCookie, key, provider, secureCookie, sessionCookie, store, webOrigin } from "@/lib/web-session";

const html = (content: string, status: number) => new Response(content, { status, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" } });
const signIn = () => html('<main><h1>Sign in to Media Intelligence</h1><p>Your session is missing or has expired.</p><a href="/auth/login">Continue with your organization</a></main>', 401);
type Context = { params: Promise<{ action: string }> };

export async function GET(req: Request, { params }: Context) {
  const { action } = await params;
  if (action === "signin") return signIn();
  if (!["login", "callback"].includes(action)) return new Response(null, { status: 404 });
  try {
    const config = await provider();
    const db = await store();
    if (action === "login") {
      const verifier = oidc.randomPKCECodeVerifier();
      const state = oidc.randomState();
      const nonce = oidc.randomNonce();
      const id = key();
      const parameters = { redirect_uri: callback(), response_type: "code", scope: process.env.OIDC_SCOPE || "openid", nonce, state,
        code_challenge_method: "S256", code_challenge: await oidc.calculatePKCECodeChallenge(verifier) };
      const url = oidc.buildAuthorizationUrl(config, parameters);
      if (process.env.OIDC_RESOURCE) url.searchParams.set("resource", process.env.OIDC_RESOURCE);
      await db.set("nova:flow:" + id, JSON.stringify({ verifier, state, nonce }), { EX: 300 });
      const res = NextResponse.redirect(url);
      res.cookies.set(flowCookie, id, { ...secureCookie, maxAge: 300 });
      res.headers.set("Cache-Control", "no-store");
      return res;
    }
    const id = await cookieId(flowCookie);
    const transaction = id && await db.getDel("nova:flow:" + id);
    if (!transaction) return signIn();
    const { verifier, state, nonce } = JSON.parse(transaction);
    const url = new URL(callback());
    url.search = new URL(req.url).search;
    const tokens = await oidc.authorizationCodeGrant(config, url, { pkceCodeVerifier: verifier, expectedState: state, expectedNonce: nonce });
    const lifetime = Math.floor(Math.min(tokens.expires_in ?? 0, 3600));
    if (!lifetime || lifetime < 1 || tokens.token_type.toLowerCase() !== "bearer") return signIn();
    const session = key();
    const previous = await cookieId(sessionCookie);
    if (previous) await db.del("nova:session:" + previous);
    await db.set("nova:session:" + session, tokens.access_token, { EX: lifetime });
    const res = NextResponse.redirect(new URL("/", webOrigin()));
    res.headers.set("Cache-Control", "no-store");
    res.headers.set("Referrer-Policy", "no-referrer");
    res.cookies.set(companyCookie, "", { ...secureCookie, maxAge: 0 });
    res.cookies.set(flowCookie, "", { ...secureCookie, maxAge: 0 });
    res.cookies.set(sessionCookie, session, { ...secureCookie, maxAge: lifetime });
    return res;
  } catch {
    return html('<main><h1>Sign-in unavailable</h1><a href="/auth/login">Retry sign-in</a></main>', 503);
  }
}
export async function POST(req: Request, { params }: Context) {
  const { action } = await params;
  if (!["company", "logout"].includes(action)) return new Response(null, { status: 404 });
  if (req.headers.get("origin") !== webOrigin()) return new Response(null, { status: 403 });
  if (action === "company") {
    const token = await sessionToken();
    if (!token) return signIn();
    const company = (await req.formData()).get("company");
    if (typeof company !== "string" || !/^[1-9][0-9]{0,17}$/.test(company)) return new Response(null, { status: 400 });
    const url = httpsUrl("OIDC_API_BASE_URL");
    url.pathname = url.pathname.replace(/\/$/, "") + "/companies/active";
    const result = await fetch(url, { headers: { Authorization: "Bearer " + token, "X-Nova-Company": company }, redirect: "error", cache: "no-store" });
    if (!result.ok) return new Response("Company unavailable", { status: result.status });
    const res = NextResponse.redirect(new URL("/companies", webOrigin()), 303);
    res.cookies.set(companyCookie, company, secureCookie);
    res.headers.set("Cache-Control", "no-store");
    return res;
  }
  const id = await cookieId(sessionCookie);
  if (id) await (await store()).del("nova:session:" + id);
  const res = NextResponse.redirect(new URL("/auth/signin", webOrigin()), 303);
  res.cookies.set(sessionCookie, "", { ...secureCookie, maxAge: 0 });
  res.headers.set("Cache-Control", "no-store");
  return res;
}