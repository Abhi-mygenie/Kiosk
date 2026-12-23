# 02 — Impact analysis for the image optimisation change (approved plan, 2026-12-23)

## What was to change
Backend: new `GET /api/img` (download → 800 px WebP → disk cache → immutable cache header), `transform_pos_food_to_menu_item` returns resized links, `requirements.txt` adds Pillow, `.gitignore` adds `backend/image_cache/`, warm-up after login.
Frontend: `imageStore.js`, `MenuItemImage.js`, both cards, `KioskPage.js` (keep cards mounted), `AuthContext.js` (stale link refresh).

## Unchanged
POS calls, order payload, login, branding, tables, timing settings, menu ordering/hiding, original POS images, `.env`, database (none).

## Risks considered → mitigation
| Area | Risk | Mitigation |
|---|---|---|
| Saved sessions | old direct links in `localStorage` | AuthContext refresh (+ blank old links until refreshed) |
| Backend disk | wiped on redeploy | regenerated on demand + background warm-up (one-time cost) |
| First load | 51 originals ≈ 127 MB to fetch/resize | lazy + background warm-up, 3 parallel max |
| Security | SSRF through a URL-fetching route | host allow-list, https only, no userinfo, port 443 only, no redirects, size/time caps |
| Backend load | Pillow CPU on the single worker | `asyncio.to_thread`, semaphore(3), dedup per image |
| Admin Settings page | uses `item.image` | benefits automatically |
| Image quality | resize to 800 px WebP q80 | card boxes are ≤ ~420 px wide, so sharp; EXIF-transpose + same `object-cover` crop |
| Cache Storage | needs HTTPS, can be evicted under extreme pressure | falls back to network |
| Native app | also uses `item.image` | absolute links, benefits automatically (untested) |

## Decisions given by user
1. Image host allow-list: yes (also add `preprod.mygenie.online` → already present).
2. Card feel must stay good (800 px wide, same aspect).
3. Warm-up as background process at login.
4. One-time slow first run is acceptable (background).
5. Storage: server disk folder (recommended option; Emergent object storage not used).

## Resource/spike analysis (answer to "can any process spike the server?")
Measured: largest image resize ≈ 0.3 s CPU, ≈ 133 MB peak RSS (backend idle ≈ 25 MB). Whole warm-up of 51 images ≈ 15 s CPU total, ≤ ~400 MB transient with 3 concurrent. Residual gaps: single uvicorn worker, no disk cleanup, public `/api/img` route, one global warm-up flag. Failed-fetch memory (10 min) was added afterwards at the user's request; other safeguards (cleanup, auth/rate-limit, per-restaurant flag) are backlog.
