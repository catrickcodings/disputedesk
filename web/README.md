# DisputeDesk · web

Next.js 16 reviewer console for the DisputeDesk API (`../app`). Light, calm UI: paste a
complaint, watch the agent work, review the cited draft, approve or reject.

## How it's put together

| Concern | Approach |
|---|---|
| **Secrets** | The browser never talks to the API. Server Components (reads) and Server Actions (writes) call FastAPI from the server with `APP_API_KEY`. `src/lib/api.ts` imports `server-only`, so it can't end up in client code. |
| **Access** | `src/proxy.ts` puts the whole app (pages *and* Server Actions) behind HTTP Basic auth when `WEB_BASIC_AUTH` is set. In a bank, replace this with SSO. |
| **Input** | Every Server Action validates its input (customer id format, lengths, reviewer, reason). |
| **XSS** | Plain React rendering (auto-escaped), no `dangerouslySetInnerHTML`; external links only if `https:`. |
| **Headers** | Frame-deny, nosniff, strict referrer, permissions policy, HSTS; no `X-Powered-By`. |
| **Rendering** | Cache Components: static shell renders instantly, case data streams in via `<Suspense>`. |
| **Fonts** | Self-hosted by `next/font` (no request to Google from the browser). |
| **Accessibility** | Labelled controls, live regions for progress and errors, focus rings, skip link, reduced motion. |

Routes: `/` (new complaint) · `/cases` (queue, `?status=` filter) · `/cases/[id]` (case + review) · `/api/health`.

## Run locally

```bash
cp .env.example .env.local      # API_URL, APP_API_KEY (if the API has one), WEB_BASIC_AUTH (optional)
npm install
npm run dev                      # http://localhost:3000
```

## Checks

```bash
npm run check                    # eslint + typecheck + production build
BASE_URL=http://localhost:3000 npm run e2e   # real-browser smoke test (needs API + app running; ~$0.002)
```

## Deploy

- **Vercel:** import the repo, set root directory `web/`, add `API_URL`, `APP_API_KEY`, `WEB_BASIC_AUTH`.
- **Docker:** `docker build -t disputedesk-web . && docker run -p 3000:3000 --env-file .env.local disputedesk-web`
