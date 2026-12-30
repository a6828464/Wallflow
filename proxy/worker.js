// Wallflow proxy: custom-domain Unsplash API + image proxy for China networks.
// - wallflow-api.shunan.fun/* -> api.unsplash.com (uses client's Access Key if present;
//   otherwise falls back to the original Irvuewin proxy so the app works out of the box).
// - wallflow-img.shunan.fun/* -> images.unsplash.com (streamed + edge cached).
// No arbitrary URLs are fetched; only the fixed Unsplash origins above.

const API_DIRECT = "https://api.unsplash.com";
const API_LEGACY = "https://unsplash-api-proxy.wangy325.workers.dev";
const IMAGE_ORIGIN = "https://images.unsplash.com";
const API_PREFIX = /^\/(photos|collections|users|search|topics)(\/|$)/;

function corsHeaders() {
  return {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, HEAD, OPTIONS",
    "Access-Control-Allow-Headers": "Authorization, Accept, Accept-Version",
    "Access-Control-Max-Age": "86400",
  };
}

function json(data, status = 200, extra = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      ...corsHeaders(),
      ...extra,
    },
  });
}

function copyHeaders(source, names) {
  const out = new Headers();
  for (const name of names) {
    const v = source.get(name);
    if (v) out.set(name, v);
  }
  return out;
}

async function handleApi(request, url, env) {
  if (!API_PREFIX.test(url.pathname)) return json({ error: "not_found" }, 404);

  const headers = new Headers();
  const accept = request.headers.get("Accept");
  if (accept) headers.set("Accept", accept);
  headers.set("Accept-Version", request.headers.get("Accept-Version") || "v1");
  headers.set("User-Agent", "Wallflow-Proxy/1.0");

  const clientAuth = request.headers.get("Authorization");
  let base;
  let upstreamLabel;
  if (clientAuth) {
    headers.set("Authorization", clientAuth);
    base = API_DIRECT;
    upstreamLabel = "direct";
  } else if (env.UNSPLASH_ACCESS_KEY) {
    headers.set("Authorization", "Client-ID " + env.UNSPLASH_ACCESS_KEY);
    base = API_DIRECT;
    upstreamLabel = "direct";
  } else {
    base = API_LEGACY;
    upstreamLabel = "legacy";
  }

  const isDownload = /^\/photos\/[^/]+\/download$/.test(url.pathname);
  let resp;
  try {
    resp = await fetch(base + url.pathname + url.search, {
      method: request.method,
      headers,
      redirect: isDownload ? "manual" : "follow",
      cf: { cacheEverything: false, cacheTtl: 0 },
      signal: AbortSignal.timeout(25000),
    });
  } catch (err) {
    return json({ error: "upstream_unreachable", detail: String(err?.message || err) }, 502, { "x-wallflow-upstream": upstreamLabel });
  }

  if (isDownload && [301, 302, 303, 307, 308].includes(resp.status)) {
    return json({ url: resp.headers.get("Location") || "" }, 200, { "x-wallflow-upstream": upstreamLabel });
  }

  const outHeaders = copyHeaders(resp.headers, ["content-type", "cache-control", "link", "x-ratelimit-limit", "x-ratelimit-remaining"]);
  for (const [k, v] of Object.entries(corsHeaders())) outHeaders.set(k, v);
  outHeaders.set("x-wallflow-upstream", upstreamLabel);
  if (!outHeaders.has("cache-control")) outHeaders.set("cache-control", "no-store");

  const body = request.method === "HEAD" ? null : resp.body;
  return new Response(body, { status: resp.status, headers: outHeaders });
}

async function handleImage(request, url) {
  let resp;
  try {
    resp = await fetch(IMAGE_ORIGIN + url.pathname + url.search, {
      method: request.method,
      headers: { Accept: request.headers.get("Accept") || "image/*,*/*;q=0.8" },
      cf: { cacheEverything: true, cacheTtl: 86400 },
      signal: AbortSignal.timeout(60000),
    });
  } catch (err) {
    return json({ error: "image_upstream_unreachable", detail: String(err?.message || err) }, 502);
  }

  const outHeaders = copyHeaders(resp.headers, ["content-type", "etag", "last-modified", "content-length"]);
  outHeaders.set("Cache-Control", "public, max-age=86400");
  outHeaders.set("Access-Control-Allow-Origin", "*");
  outHeaders.set("X-Wallflow-Image", "1");
  const body = request.method === "HEAD" ? null : resp.body;
  return new Response(body, { status: resp.status, headers: outHeaders });
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: corsHeaders() });
    if (request.method !== "GET" && request.method !== "HEAD") return json({ error: "method_not_allowed" }, 405);

    const url = new URL(request.url);
    const host = url.hostname.toLowerCase();

    if (url.pathname === "/healthz") {
      return json({ ok: true, service: "wallflow-proxy", host });
    }

    if (host.startsWith("wallflow-api")) return handleApi(request, url, env);
    if (host.startsWith("wallflow-img")) return handleImage(request, url);

    // Path-based routing for workers.dev / local testing.
    if (API_PREFIX.test(url.pathname)) return handleApi(request, url, env);
    if (url.pathname.startsWith("/photo-") || url.pathname.startsWith("/premium_photo-")) return handleImage(request, url);

    return json({
      service: "wallflow-proxy",
      ok: true,
      usage: {
        api: "https://wallflow-api.shunan.fun/<unsplash-api-path>",
        image: "https://wallflow-img.shunan.fun/<unsplash-image-path>",
      },
    });
  },
};
