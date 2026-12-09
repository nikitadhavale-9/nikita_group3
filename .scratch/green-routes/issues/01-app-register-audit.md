# 01: App, register and audit

Status: in-progress
Assignee: nikitadhavale-9
Blocked by: None (can start immediately)

**What to build:** a Streamlit app (Python 3.12, uv) with a data register page that lists every candidate layer with source, date, license, coverage and format, plus a verdict on downloadable footfall/traffic counts. Spec: `.scratch/green-routes/spec.md`.

- [ ] `uv run streamlit run` shows a register page; `pytest` and `ruff` pass
- [ ] every layer has source, date, license, coverage and format, or "unknown"
- [ ] footfall/traffic verdict names the source checked

## Comments
