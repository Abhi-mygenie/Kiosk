# 04 — Backend replies (samples captured this session)

Tokens are redacted. All paths are prefixed `/api`. Captured against the preview deployment (POS = preprod at the time) and the production kiosk (`kiosk-app.mygenie.online`, read-only GETs).

## POST /api/auth/login
Request `{"email": "...", "password": "..."}` → 200
```json
{"token": "<redacted ~120 chars>", "role_name": "Manager", "role": ["Manager","food","pos","order","order_cancel","employee","restaurant_setup","coupon","menu","restaurant_settings","transfer_table","merge_..."], "firebase_token": "...", "first_login": "..."}
```
401 → `{"detail":"Invalid email or password"}`. After success the backend schedules `warm_images(token)` in the background.

## GET /api/config/branding → 200
`{"restaurant_name":"Hotel Lumiere","logo_url":null,"primary_color":"#177DAA","secondary_color":"#62B5E5","accent_color":"#62B5E5","text_color":"#06293F","background_color":"#F9F8F6","heading_font":"Big Shoulders Display","body_font":"Montserrat","font_url":"https://fonts.googleapis.com/css2?...", ...}` (static defaults; real logo is hard-coded in `KioskPage.js`).

## GET /api/menu/items (Bearer token) → 200, array of 53 items (production Hyatt)
Item shape (before this session's change the `image` was the raw POS link; now it is the `/api/img` link for real photos):
```json
{"id":"135970","name":"Plain Paratha","description":"Plain Griddled Flat Bread","price":1.0,"base_price":1.0,"is_complementary":false,"discount":0,"tax_percent":0.0,"tax_amount":0.0,
 "image":"https://<public host>/api/img?u=https%3A%2F%2Fmanage.mygenie.online%2Fstorage%2Frestaurant_panel%2Faggregater_img%2F2026-05-30-6a1b10cc060f3.png",
 "category":"4450","category_name":"Parathas","available":true,"variations":[],"variation_groups":[],"calories":240,"portion_size":"120 gm ","allergens":["gluten"]}
```
Items still using the placeholder keep `https://<pos host>/public/assets/admin/img/100x100/food-default-image.png`.
Categories (production): Parathas 23 items, Dosa 17, Egg Preparation 13 (menu-settings view showed Dosa 16, Egg 13, Pancakes 1, Parathas 22, Waffle 1 for the preview/preprod data).

## GET /api/img?u=<url-encoded POS image>
- 200 `content-type: image/webp`, body 80–150 KB, `etag` present, backend sets `cache-control: public, max-age=31536000, immutable` (the preview ingress rewrites it to `no-store, no-cache, must-revalidate`).
- Examples: `2026-05-30-6a1b10cc060f3.png` 3.1 MB → 150,182 B (800x800); `2026-05-30-6a1a7f8ae859e.png` 4.3 MB → 133,386 B (800x1067). First request ≈ 2.3–3.4 s, cached ≈ 0.17 s.
- 400 `{"detail":"Image source not allowed"}` for other host / http / `user@host` trick / port / garbage.
- 307 redirect to the original (with `Cache-Control: no-store`) when download/resize fails; failure remembered 10 min.
- `HEAD` returns 405 (GET only).

## GET /api/img/status → `{"total":3,"done":3,"running":false}`
(preview/preprod data: 3 real photos).

## Other endpoints (unchanged): `GET /api/menu/categories`, `GET /api/tables` (`{"tables":[{"id","table_no","title","waiter"}],"source":"pos"}`; Hyatt has ~80 tables), `POST /api/orders` (NOT exercised by the agent), `GET /api/` → `{"message":"Kiosk API Ready"}`.

## Testing agent report (iteration 5) key outputs
See `/app/test_reports/iteration_5.json`: 20/20 backend tests; frontend flows passed; one issue (stale-link originals download) fixed afterwards; minor items listed in HANDOVER §5/§6.
