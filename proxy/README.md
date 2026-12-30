# Wallflow proxy

Cloudflare Worker that keeps Wallflow working on networks where `api.unsplash.com` / `images.unsplash.com` are slow or blocked.

- `https://wallflow-api.shunan.fun/<path>` → `https://api.unsplash.com/<path>`
  - If the app sends `Authorization: Client-ID <key>`, the key is forwarded.
  - Otherwise the Worker falls back to the original Irvuewin Unsplash proxy so no key setup is needed.
  - Or set an `UNSPLASH_ACCESS_KEY` Worker secret to use your own key server-side.
- `https://wallflow-img.shunan.fun/<path>` → `https://images.unsplash.com/<path>` (edge-cached image stream).

## Deploy

```bash
CLOUDFLARE_API_TOKEN=... npx wrangler deploy --config proxy/wrangler.jsonc
```

Only fixed Unsplash origins are proxied; arbitrary URLs are rejected.
