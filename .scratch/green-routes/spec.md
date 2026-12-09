# Green routes screening dashboard (Eindhoven)

**Objective:** local Streamlit dashboard (Python 3.12, uv) that screens green-poor Eindhoven neighbourhoods and ranks 5-10 walking routes linking parks, green and destinations. Goal: revive and restore biodiversity by creating greener paths and better access to green spaces and the ecological corridors connecting them. Need, ease of starting and biodiversity potential are shown separately; combined ranking is optional. Every result is labelled measured / proxy / needs review. No footfall, cost or proven ecological-benefit claims: biodiversity potential is a proxy (habitat patch size, gaps between patches, tree/planting cover, corridor continuity), never measured species gains.

**Decisions:** English UI, Dutch data names kept. OSM walking network. Residents: CBS 100 m grid, then BAG, then even spread; labelled "estimated". CBS indicators stay neighbourhood-level with year. Raw data gitignored, fetched by script; only small processed outputs committed. Tickets go to Linear; the pilot confirmation is a manual task.

## Tickets (blocked by in brackets)

1. **App, register and audit** (none): app runs; data register lists each source with date, license, coverage, format; footfall/traffic verdict.
   - [ ] `uv run streamlit run` shows register page; `pytest` and `ruff` pass
   - [ ] every layer has all four fields or "unknown"; footfall verdict names the source checked
2. **Shortlist, comparison, pilot recommendation** (1): fetch script; map of shortlisted areas; comparison table incl. green-patch fragmentation; one recommended pilot with reasons.
   - [ ] script rebuilds processed files; map count equals source count
   - [ ] table shows a fragmentation proxy, CBS data year, measured/proxy per column; one named recommendation
3. **MANUAL: confirm pilot and key destinations** (2): person decides, no code.
   - [ ] task records neighbourhood and parks/destinations
4. **Walking access 300/500 m** (3): walking graph, park-entrance distance, two switchable scenarios.
   - [ ] scenarios separate; residents labelled estimated with method; test on small known graph
5. **Destinations, need and green network** (3): schools, shops, community, transport; CBS need score; green patches, trees and existing corridors with gaps between patches.
   - [ ] green patches and corridor gaps mapped with source
   - [ ] destinations show source; indicators show year; score inputs listed
6. **Candidate routes** (4, 5): 5-10 corridors with length, access gap, nearby residents; favour routes that bridge green-patch gaps (corridor links).
   - [ ] 5-10 routes on map with the three values and the patch gaps each bridges; test: routes join real park/destination points
7. **Ease of starting** (6): low/medium/high from length, verges, pavement, crossings, traffic proxy, planned works, management; each input tagged.
   - [ ] class plus inputs per route; nothing tagged measured without measurement; no cost figures
8. **Ranked list, explanations, interventions, optional weights** (6, 7): need, ease and biodiversity potential (proxy) separate; why-panel; intervention types (native planting, pocket habitats, rain gardens, tree links, park entrances); needs-checking flags; combined view off by default with sliders.
   - [ ] three separate columns, biodiversity potential labelled proxy; barriers and interventions per route; sliders reorder only the combined view
9. **Evidence labels and final review** (8): labels on every result, dates and sources visible, missing/outdated list.
   - [ ] no unlabelled result; list present; README alone lets a teammate run it
