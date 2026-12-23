# 01 — Menu image flicker / reload investigation (read-only, 2026-12-23)

## Report
User: images in category pages (Dosa, Egg preparation …) flash/reload when changing category and when coming back after taking an order. User sent screenshots (menu with grey burger/fries placeholder) and a screen-recording GIF from `kiosk-app.mygenie.online`.

## Code findings
- Menu data loaded once (`AuthContext`), stored in `localStorage` (`kiosk_menu_data`), no re-fetch after an order.
- Cards rendered from `filteredItems` keyed by item id in `KioskPage.js` → switching category unmounts all old cards and mounts new ones (new `<img>` elements; also replays the framer-motion entrance animation `initial {opacity:0,y:10}`).
- `LandscapeMenuCard.js`/`PortraitMenuCard.js`: plain `<img src={item.image}>`; no lazy loading, placeholder, preload.
- `useOrientation` flips the entire layout on `resize` (kiosk fullscreen toggling in `kioskLock.js` can trigger it) → full rebuild of images.
- Leaving to Menu Settings / Timing unmounts `KioskPage` (App.js view swap) → rebuilt on return.
- Not a PWA: no `manifest.json`, no service worker; caching relies solely on the browser HTTP cache.

## Measurements (real browser session via Playwright, preview + production API)
- 10 category taps: 90 `<img>` created / 142 removed, 0 network requests (served from cache), images "complete" within 50 ms in a warm cache → flash only appears when cache is cold/evicted/revalidating.
- Preview/preprod menu: all 53 items use `https://preprod.mygenie.online/public/assets/admin/img/100x100/food-default-image.png` (14 KB, no Cache-Control, ETag+Last-Modified only).

## GIF analysis (user's production kiosk, 400x225, 60 frames, 4 s)
Tapping *Parathas*: whole grid goes blank (text only), then photos pop in one by one over ~2 s, bottom rows last; revisiting *Egg Preparation* also shows rows loading late. Real dish photos exist in production (different from preview). Browser URL `kiosk-app.mygenie.online`.

## Production data (logged in to `kiosk-app.mygenie.online` with the Hyatt test login, read-only GETs)
- 53 items: Parathas 23, Dosa 17, Egg Preparation 13; 51 distinct image URLs, 3 items use `food-default-image.png`.
- Image host `https://manage.mygenie.online/storage/restaurant_panel/aggregater_img/*.png` (nginx/1.18, no Cloudflare in front, no `Cache-Control`/`Expires`, only `ETag` + `Last-Modified`).
- 51 distinct images total **126.9 MB**; 39 are > 1 MB; largest 4.5 MB. Sample dims 3024x4032 (≈49 MB decoded RGBA). Conditional GET → 304 in ≈1 s; full download 2–3.4 s each.
- Card display size: landscape h-28 (112 px) wide card (2–4 cols); portrait square cards, 5 columns (≈200–420 px) → 800 px wide is ≥2x.

## Conclusion
Heavy, uncached images + remounting cards (+ occasional layout rebuilds) = flash. Fix = shrink images server-side, keep them on the device, stop rebuilding cards → implemented (see HANDOVER §4).

## Other answers given this session
- MongoDB not needed (commented out). Backend is needed (frontend calls `/api/auth/login`, `/api/config/branding`, `/api/menu/categories`, `/api/menu/items`, `/api/tables`, `/api/orders`).
- `localStorage` (~5 MB, text only) cannot hold images → Cache Storage/IndexedDB.
