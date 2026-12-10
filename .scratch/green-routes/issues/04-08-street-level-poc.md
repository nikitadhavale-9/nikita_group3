# 04-08: Street-level proof of concept for Hemelrijken (combined)

Status: in-progress
Assignee: nikitadhavale-9
Blocked by: 03 (done: Hemelrijken confirmed by user)

Delivered as one proof of concept on branch `green-routes-04`, instead of five separate tickets, because the user asked to go straight to network and street level. Covers spec tickets 4 (walking access 300/500 m), 5 (destinations, green network), 6 (candidate routes), 7 (ease of starting) and 8 (ranked list, interventions, optional weights).

- [x] 300 m and 500 m scenarios switchable; residents labelled estimated with method; distance logic tested on a small graph
- [x] destinations plotted (school, community, shop, health, transit) from OSM; trees from OSM
- [x] 8 candidate routes with length, gap residents, need, ease class, biodiversity potential (separate), interventions, needs-review warning
- [x] optional combined ranking with weights, off by default
- [ ] ticket 9 (evidence labels and final review) not done: pavement type and age (bestrating), municipal trees (bomen), BGT, and CBS 100 m grid are not used yet

## Comments

**Checks** (unconfirmed): 13 pytest tests; dashboard tab looked at in the browser pane (map, scenario metrics, route detail).

**Outcome** (not verified by a fresh agent): access depends strongly on the minimum green size: with public green of at least 5,000 m2 (6 spaces) 0 residents are within 300 m and about 359 within 500 m; with at least 1,500 m2 (34 spaces) 3,223 and 4,100 of an estimated 4,100. Routes using destinations are long (up to about 930 m). Ease class uses OSM road class, mapped crossings, length and nearby municipal greening projects; ownership, pavement age and verge space are unknown and flagged.
