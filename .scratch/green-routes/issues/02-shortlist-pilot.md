# 02: Shortlist, comparison and pilot recommendation

Status: in-progress
Assignee: nikitadhavale-9
Blocked by: 01 (built and verified, PR not yet merged; user asked to continue)

**What to build:** fetch script; map of the nine green-poor neighbourhoods; comparison table; one recommended pilot with reasons. Spec: `.scratch/green-routes/spec.md`.

- [x] script rebuilds processed files (`green_routes.fetch`, `green_routes.analysis`); map shows 9 shortlisted areas = source count (test `test_processed_shortlist_has_nine_official_areas`)
- [x] table shows fragmentation proxy, CBS data years and measured/proxy per column (dashboard tab "Pilot comparison")
- [x] one named recommendation with reasons: Hemelrijken

## Comments

**Checks** (unconfirmed, user asked to proceed without review): 9 pytest tests incl. clip/patch count, need ordering, ranking, nine-area check; browser look at map (judged by a person).

**Outcome** (not yet verified by a fresh agent): income per resident is missing for 6 of 9 shortlisted areas (CBS suppresses small areas); need score then uses the other three indicators. Income and dwellings are 2024, boundaries and age 2025. "Public green" is a proxy: municipal-owned vegetated land from openbaar-groen0; all 9 shortlisted areas fall under 75 m2 per dwelling by this proxy (53 of 116 city areas do).
