# SESSION HANDOVER — Kiosk (14march line) — 2026-12-23

Read this first. Detailed reports are in `/app/memory/investigations/`. Product background is in `PRD.md`, security notes in `SECURITY_AUDIT.md`.

## 1. What this app is
React (CRA/craco) web kiosk for self-ordering at a Hyatt Centric breakfast buffet + FastAPI backend that is a thin proxy to the MyGenie POS API. **No database is used** (Mongo lines are commented out in `backend/server.py`; `MONGO_URL`/`DB_NAME` in `.env` are platform defaults and unused). Native Android port lives in `kiosk-native/` (unbuilt, not touched this session).

## 2. Environment (names only — never commit values of secrets)
`/app/frontend/.env`: `REACT_APP_BACKEND_URL`, `WDS_SOCKET_PORT`, `ENABLE_HEALTH_CHECK`.
`/app/backend/.env`: `MONGO_URL`, `DB_NAME`, `CORS_ORIGINS="*"`, `POS_API_BASE_URL`, `POS_API_V2_URL`, `POS_RESTAURANT_ID=401`, `POS_RESTAURANT_NAME=Hyatt`.
Currently pointed at **PRODUCTION POS**: `https://manage.mygenie.online/api/v1` and `/api/v2` (user switched from preprod `https://preprod.mygenie.online/...` on 2026-12-23; user said they will test themselves — **no write operations (orders) were performed by the agent**).
Optional: `IMAGE_ALLOWED_HOSTS` (comma list) extends the image host allow-list (built-in: `manage.mygenie.online`, `preprod.mygenie.online`).
`.env` files are NOT in git. A `GITHUB_PAT` secret exists in the platform secret store (used only for pushing).
Test logins: see `/app/memory/test_credentials.md` (Hyatt manager has tables; Kunafa Mahal has none).

## 3. Timeline of this session
1. **Deploy as-is**: cloned `https://github.com/Abhi-mygenie/Kiosk.git` branch `14march` into `/app` (platform `.emergent/`, `.env` files and `memory/test_credentials.md` preserved), `yarn install` in `frontend/` (repo had no lockfile → `frontend/yarn.lock` generated), backend requirements installed, supervisor runs `yarn start` (craco) on 3000 and uvicorn on 8001. Verified compile + hot reload. No code edits at that stage.
2. Pushed snapshot to new branch `20261223-120932` (timestamp branch) using the PAT secret.
3. Investigations (no code edits): MongoDB necessity, branch `30-may` comparison, flicker/reload of menu images (incl. analysis of user's screen-recording GIF), full impact analysis. See `investigations/`.
4. User approved implementation → **image optimisation feature built and tested** (section 4).
5. Env switched to production POS URLs (section 2).
6. Added failed-fetch memory (10 min) to `/api/img`.
7. Backed up `14march` (branch + tag) and pushed this work to `14march` (section 7).

## 4. What was FIXED / BUILT (image flicker)
**Problem**: menu card images flashed/reloaded on category change and after an order. Root causes (measured on production data): POS photos are 1–4.5 MB phone PNGs (51 distinct images, 127 MB total, 39 over 1 MB, e.g. 3024x4032), served by `manage.mygenie.online` (nginx) with **no Cache-Control/Expires**; cards were unmounted/remounted on every category tap (`KioskPage` rendered only the filtered list) with a plain `<img>`, so images were re-fetched/re-decoded (~49 MB decoded each). See `investigations/01_IMAGE_FLICKER_INVESTIGATION.md`.

**Backend (`backend/server.py`, `backend/requirements.txt`, `.gitignore`)**
- `GET /api/img?u=<url>`: allow-listed host + https + no userinfo + port 443 only → downloads (25 MB cap, 30 s timeout, no redirect following), EXIF-transpose, resize to max 800 px wide (no upscaling), WebP q80, stored in `backend/image_cache/<sha1[:24]>.webp` (gitignored, regenerated on demand after redeploys), served with `Cache-Control: public, max-age=31536000, immutable`. On failure → 307 redirect to the original with `no-store`. Bad URL → 400.
- Concurrency: semaphore of 3 resizes, resize runs in `asyncio.to_thread`, per-image lock so concurrent requests share one download.
- **Failed-fetch memory**: failed URLs are remembered 10 min (`IMAGE_FAILURE_TTL=600`, `_image_failures`, max 2000 entries then cleared) so broken links don't hit the POS repeatedly (verified: 1st failure 1.6 s, repeats ~0.2 s with no new POS call).
- `GET /api/img/status` → `{total, done, running}` for the background warm-up that starts after `POST /api/auth/login` (FastAPI `BackgroundTasks`, login not delayed). Warm-up state is a single global (skips if one is already running).
- `GET /api/menu/items` now returns image links as `<public base>/api/img?u=<urlencoded original>` for real photos (`food-default-image.png` placeholders keep the original link). `public_base()` builds the base from `x-forwarded-proto/host`.
- Changed a pre-existing bare `except:` to `except Exception:` (lint gate) in `send_order_to_pos`.
- Added `pillow>=10.0.0` to `requirements.txt` (Pillow was already installed in the env but not listed).

**Frontend**
- `src/utils/imageStore.js` (new): Cache Storage `kiosk-images-v1`, in-memory blob-URL map, 4 parallel fetches, `pruneImageCache`, `useCachedImage` hook.
- `src/components/kiosk/MenuItemImage.js` (new): grey placeholder box + 300 ms fade-in, shows blob URL.
- `LandscapeMenuCard.js`, `PortraitMenuCard.js`: use `MenuItemImage`.
- `src/pages/KioskPage.js`: all cards stay mounted; wrapper `div` toggles `contents` vs `hidden` per active category (portrait list = categories.flatMap order; landscape = menuItems order); prune effect; removed unused `filteredItems`.
- `src/contexts/AuthContext.js`: if a saved session's menu still has old direct `/storage/` image links, blank those images immediately, silently refetch categories+items, replace saved menu; on failure restore the saved menu. (Prevents downloading the 127 MB originals on first start after deploy.)

**Tests**: testing agent `test_reports/iteration_5.json` — 20/20 backend pytest (`backend/tests/test_image_optimisation.py`) and frontend flows passed (landscape/portrait, 10 category taps → 0 img nodes created/removed and 0 new requests, reload served from Cache Storage, add-to-cart, Admin Settings, logout). The one real issue it found (stale-link refresh downloading originals) was fixed afterwards and self-verified (0 direct original downloads). The failed-fetch memory was verified with curl only.

## 5. Known limitations / NOT verified
- **No real order was placed** in any test (preprod/prod POS). Order flow after the change is only verified up to the Place Order button.
- Preview ingress overrides `Cache-Control` to `no-store` (platform behaviour) — long-cache header untested in production; on-device Cache Storage is what guarantees caching.
- Preview was pointed at preprod POS where only 3/53 items have real photos; full-volume checks used production image URLs directly against `/api/img`.
- Production is now configured but the agent has NOT logged in / loaded the menu against production after the env switch (user will test).
- `image_cache/` has no size limit/cleanup; wiped on redeploy (first load after deploy re-resizes in background, ~1–2 min for 51 images, ~0.3 s CPU and ~133 MB peak RAM per large image, max 3 at once).
- `/api/img` is public (no auth) but host-allow-listed; consider token requirement or rate limit.
- Admin Settings thumbnails still use plain `<img>` (direct link, now small via `/api/img`).
- Logout buttons lack `data-testid`.
- `kiosk-native` app still reads `item.image` directly (works with the new absolute links; untested).
- Frontend orientation/fullscreen flips (`useOrientation`) still rebuild the whole layout (images then come from memory/Cache Storage, so far less visible).

## 6. Backlog (suggested next steps, none started)
1. Per-restaurant warm-up state (currently one global flag); `/api/img/status` per restaurant.
2. Disk cleanup + size cap for `backend/image_cache/`; optional Emergent Object Storage so resized images survive redeploys.
3. Require auth token / rate-limit `/api/img`; env-based public base URL instead of trusting forwarded headers.
4. Load Admin thumbnails through `imageStore`; add `data-testid` to Logout buttons; revoke old blob URLs on menu change.
5. Optional: show real dish photos on the order success screen.
6. Decide what to do with branch `30-may` (Refactor CR P1: ErrorBoundary + safeRead + axios JSON guard; unrelated history, see `investigations/03_BRANCH_30MAY_ANALYSIS.md`). User decided to **stay on `14march`**.

## 7. Git state / branches
- Remote `origin` = `https://github.com/Abhi-mygenie/Kiosk.git`. Work branch for this session: `14march` (user asked to stay on it).
- Snapshot branch from earlier push: `20261223-120932`.
- Before pushing this session's work to `14march`, the previous remote `14march` (commit `b667ab5`, 2026-03-17) was backed up as branch `backup/14march-b667ab5` and tag `backup-14march-b667ab5-20261223`. To restore: `git checkout -b restore backup/14march-b667ab5` or reset `14march` to that tag (fast-forward history was preserved; the push to `14march` was a normal fast-forward, no force).
- Remote `main` (89a82bf, 2026-02-20) has an unrelated history (no common ancestor) — never force-push to it.

## 8. Operating notes for the next agent
- Use supervisor: frontend `yarn start` (craco) port 3000, backend uvicorn 8001 (`--reload`). Restart backend only after `.env` changes.
- Backend routes must be prefixed `/api`; frontend uses `REACT_APP_BACKEND_URL`.
- Don't place real orders on the POS; the user tests orders themselves.
- Don't edit `.env` with `create_file`; use `search_replace` per key.
- The user prefers: investigate first, show impact analysis, ask before code changes, no testing-agent calls unless implementing/fixing (tests were used for the image feature).
