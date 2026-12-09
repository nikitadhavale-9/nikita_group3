# 01: App, register and audit

Status: in-progress
Assignee: nikitadhavale-9
Blocked by: None (can start immediately)

**What to build:** a Streamlit app (Python 3.12, uv) with a data register page that lists every candidate layer with source, date, license, coverage and format, plus a verdict on downloadable footfall/traffic counts. Spec: `.scratch/green-routes/spec.md`.

- [ ] `uv run streamlit run` shows a register page; `pytest` and `ruff` pass
- [ ] every layer has source, date, license, coverage and format, or "unknown"
- [ ] footfall/traffic verdict names the source checked

## Comments

**Checks** (proposed, awaiting user yes)
1. Test: smoke test with Streamlit `AppTest` loads the register page without exception; `uv run pytest` and `uv run ruff check` exit 0 (judged by a person: page opens in browser).
2. Test: every register row has source, date, license, coverage, format non-empty ("unknown" allowed); one row per layer in the brief (9 layers + OSM).
3. Outcome check: register page row "Footfall/traffic counts" shows verdict yes/no and the URL checked, verified against the live portal (judged by a person).

**Verify** (commit 5f64fb2, branch green-routes-01)
1. `uv run streamlit run` shows register page; pytest and ruff pass. Check: AppTest smoke test (`tests/test_app.py`), `uv run pytest` (4 passed), `uv run ruff check` (all passed). Result: pass. Page opening in a real browser is judged by a person and was not looked at.
2. Every layer has source, date, license, coverage, format or "unknown". Check: `tests/test_register.py` (all required ids present, all 7 fields non-empty for every row). Result: pass. Spot-check against the live API for `bomen` (modified 2026-12-07, Publiek domein, 127,861 records), `vergroenen-groenarme-buurten` (modified 2026-12-06, license null so "unknown", 70 records) and `openbaar-groen0` (2026-12-07, Publiek domein, 60,503): all match the register.
3. Footfall/traffic verdict names source checked. Check: `test_footfall_verdict_names_source_and_answer` plus AppTest asserting "available: no" is rendered. Result: pass; the catalogue URL is named.

Standards findings: code follows AGENTS.md (code in `src/`, branch per issue). Not in the ticket: `.claude/skills/*` symlink-to-folder conversion, README and `.gitignore` edits (appear in the diff against main; likely harness or setup, noted for the user). Minor: the register's "date" field is the portal modified date, not a coverage period. The ticket's Checks entry still says "awaiting user yes". Criteria are not yet ticked (`close` does that).

Not checked: rendering in a browser, facts for the PDOK, CBS and OSM rows, and a re-run of the footfall catalogue search.

Verdict: **ready to merge**
