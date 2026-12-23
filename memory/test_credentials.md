# Test Credentials
# Agent writes here when creating/modifying auth credentials (admin accounts, test users).
# Testing agent reads this before auth tests. Fork/continuation agents read on startup.

## Kiosk POS logins (from repo PRD; POS now = production manage.mygenie.online)
- Hyatt (has tables): manager@hyattcandolim.com / Qplazm@10
- Kunafa Mahal (no tables): owner@kunafamahal.com / Qplazm@10
- Kiosk table selector: click table "1" then "Continue with Table 1"; post-login Menu Settings screen: click "Skip".
- Do NOT place real orders against the POS during automated tests.
