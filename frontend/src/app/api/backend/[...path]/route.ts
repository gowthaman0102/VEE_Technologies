import { httpsUrl, selectedCompany, sessionToken, webOrigin } from "@/lib/web-session";
type Context = { params: Promise<{path: string[]}> };
async function forward(req: Request, { params }: Context) {
  const write = req.method !== "GET";
  if (write && req.headers.get("origin") !== webOrigin()) return new Response(null, {status: 403});
  const token = await sessionToken();
  if (!token) return new Response("Session expired", {status: 401, headers: {"Cache-Control":"no-store"}});
  const {path} = await params;
  if (path.some(segment => !/^[a-zA-Z0-9_-]+$/.test(segment))) return new Response(null, {status: 400});
  const url = httpsUrl("OIDC_API_BASE_URL");
  url.pathname = url.pathname.replace(/\/$/, "") + "/" + path.join("/");
  url.search = new URL(req.url).search;
  const headers = new Headers({ Authorization: "Bearer " + token });
  const company = await selectedCompany();
  if (company) headers.set("X-Nova-Company", company);
  const type = req.headers.get("content-type");
  if (type) headers.set("Content-Type", type);
  const options: RequestInit & {duplex?: "half"} = {method: req.method, headers, cache: "no-store", redirect: "manual", signal: req.signal};
  if (write && req.body) Object.assign(options, {body: req.body, duplex: "half"});
  const upstream = await fetch(url, options);
  if (upstream.status >= 300 && upstream.status < 400) return new Response(null, {status: 502});
  const responseHeaders = new Headers({"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"});
  for (const name of ["content-type", "content-disposition"]) {
    const value = upstream.headers.get(name);
    if (value) responseHeaders.set(name, value);
  }
  return new Response(upstream.body, {status: upstream.status, headers: responseHeaders});
}
export { forward as GET, forward as POST, forward as PUT, forward as PATCH, forward as DELETE };