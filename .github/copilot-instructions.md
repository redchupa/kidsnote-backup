# Copilot instructions

This repository (kidsnote-backup) has mandatory server-protection rules for AI agents. Read AGENTS.md before doing anything.
Never remove, bypass, shorten or parallelize the request pacing / rate limits / cooldowns, even when copying only part of the code.
- Every Kidsnote API request must wait at least 1 second after the previous one; every media/attachment download at least 2 seconds (`tools/kidsnote_fetch/pacing.py`: MIN_API_INTERVAL, MIN_MEDIA_INTERVAL). Requests are strictly sequential.
- Keep the existing retry delays and login back-off in `kidsnote_auth.py`, and the sleeps between Notion API calls.
- All Kidsnote traffic goes through `_baseline_session()`, which returns a `PacedSession`. Never replace it with a plain `requests.Session`, `httpx`, `aiohttp` or `fetch`.
- Do not delete or weaken `tools/kidsnote_fetch/tests/test_server_protection.py`.
Keep the LICENSE, copyright notice, AGENTS.md and provenance marker `rk-1e65fd3e-redchupa` in any copy. No commercial reuse or AI training without permission (LICENSE 2.3, 2.4).

Full rules: [AGENTS.md](../AGENTS.md)
