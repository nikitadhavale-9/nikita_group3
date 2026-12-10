"""Street-level tab: walking access scenarios, candidate routes, ranked list and route detail."""

import json
from pathlib import Path

import geopandas as gpd
import pydeck as pdk
import streamlit as st

PROCESSED = Path(__file__).resolve().parents[2] / "data" / "processed"
KIND_COLOUR = {
    "school": [230, 120, 20],
    "community": [140, 80, 200],
    "shop": [200, 40, 120],
    "health": [20, 140, 200],
    "transit": [90, 90, 90],
}
FEAS_COLOUR = {"high": [30, 150, 60], "medium": [235, 170, 20], "low": [200, 50, 40]}


def _as_list(v) -> list:
    return json.loads(v) if isinstance(v, str) else list(v)


def processed_areas() -> list[str]:
    return sorted(p.parent.name for p in PROCESSED.glob("*/routes.geojson"))


@st.cache_data
def load(area: str):
    d = PROCESSED / area
    g = {n: gpd.read_file(d / f"{n}.geojson") for n in
         ("routes", "network", "green", "destinations", "residents", "boundary")}  # fmt: skip
    for c in ("destinations", "interventions", "planned_projects", "surface_tags"):
        g["routes"][c] = g["routes"][c].map(_as_list)
    access = json.loads((d / "access.json").read_text("utf-8"))
    return g, access


def _geo(gdf: gpd.GeoDataFrame) -> dict:
    return json.loads(gdf.to_json())


def render(area: str) -> None:
    g, access = load(area)
    routes: gpd.GeoDataFrame = g["routes"]
    name = area.replace("-", " ").title()
    st.subheader(f"Street level: {name} (proof of concept)")
    st.caption(
        "Walking distance over the OpenStreetMap network to the entrance of public green. "
        "Residents are an estimate: CBS population spread over residential buildings by floor "
        "area, not counted people."
    )

    c1, c2 = st.columns(2)
    scenario = c1.radio(
        "Walking distance scenario", [300, 500], horizontal=True, format_func=lambda s: f"{s} m"
    )
    size = c2.radio(
        "What counts as a park or green space",
        [5000, 1500],
        horizontal=True,
        format_func=lambda s: f"public green of at least {s:,} m2",
    )
    total = access["total_residents"]
    if size == access["min_green_m2"]:
        within = access[f"within_{scenario}m"]
        col = "dist_green_m"
    else:
        within = access["sensitivity"][f"min_green_{size}m2"][f"within_{scenario}m"]
        col = "dist_green_small_m"
    m1, m2, m3 = st.columns(3)
    m1.metric(f"Residents within {scenario} m (estimated)", f"{within:,}", f"{within / total:.0%}")
    m2.metric("Residents outside (estimated)", f"{total - within:,}")
    m3.metric("Neighbourhood need score (proxy)", f"{access['need_score_neighbourhood']:.2f}")
    st.caption(
        "The size threshold changes the answer a lot, so treat access results as a range: "
        f"{access['green_patches']} green spaces at 5,000 m2 or more, "
        f"{access['sensitivity']['min_green_1500m2']['green_patches']} at 1,500 m2 or more."
    )

    layers_on = st.multiselect(
        "Map layers",
        ["Walking network", "Public green", "Residents", "Destinations", "Routes"],
        default=["Public green", "Residents", "Destinations", "Routes"],
    )
    sel = st.session_state.get("route_pick", int(routes.route_id.iloc[0]) if len(routes) else 0)

    res = g["residents"].copy()
    res["inside"] = res[col] <= scenario
    res["colour"] = res["inside"].map(lambda i: [40, 120, 220, 170] if i else [220, 60, 50, 200])
    dest = g["destinations"].copy()
    dest["colour"] = dest["kind"].map(lambda k: KIND_COLOUR.get(k, [0, 0, 0]) + [230])
    rt = routes.copy()
    rt["colour"] = rt["feasibility_class"].map(lambda c: FEAS_COLOUR[c] + [235])
    rt["width"] = rt["route_id"].map(lambda i: 9 if i == sel else 4)

    layers = []
    if "Walking network" in layers_on:
        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                _geo(g["network"]),
                get_line_color=[160, 160, 160, 120],
                line_width_min_pixels=1,
            )
        )
    if "Public green" in layers_on:
        layers.append(
            pdk.Layer(
                "GeoJsonLayer", _geo(g["green"]), get_fill_color=[60, 160, 80, 110], stroked=False
            )
        )
    layers.append(
        pdk.Layer(
            "GeoJsonLayer",
            _geo(g["boundary"]),
            get_line_color=[30, 30, 30],
            filled=False,
            line_width_min_pixels=2,
        )
    )
    if "Residents" in layers_on:
        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                _geo(res),
                get_fill_color="properties.colour",
                point_radius_min_pixels=2,
                pickable=True,
            )
        )
    if "Destinations" in layers_on:
        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                _geo(dest),
                get_fill_color="properties.colour",
                get_point_radius=14,
                point_radius_min_pixels=6,
                pickable=True,
            )
        )
    if "Routes" in layers_on:
        layers.append(
            pdk.Layer(
                "GeoJsonLayer",
                _geo(rt),
                get_line_color="properties.colour",
                get_line_width="properties.width",
                line_width_min_pixels=3,
                pickable=True,
            )
        )
    cx, cy = g["boundary"].geometry.iloc[0].centroid.coords[0]
    st.pydeck_chart(
        pdk.Deck(
            layers=layers,
            initial_view_state=pdk.ViewState(latitude=cy, longitude=cx, zoom=14.2),
            map_style="light",
            tooltip={
                "text": "{label}\n{name} {kind}\nroute {route_id}: feasibility {feasibility_class}"
            },
        )
    )
    st.caption(
        "Blue dots: residents inside the chosen distance. Red dots: outside, the access gap. "
        "Routes are coloured by feasibility class (green high, amber medium, red low). "
        "Destination dots: orange school, purple community, pink shop, light blue health, grey transit."
    )

    st.markdown("### Candidate routes")
    st.caption(
        "Need, ease of starting and biodiversity potential are separate. All three are proxies."
    )
    combined = st.checkbox("Show optional combined ranking (off by default)")
    table = routes.drop(columns="geometry").copy()
    ease = {"low": 0.0, "medium": 0.5, "high": 1.0}
    if combined:
        w1, w2, w3 = st.columns(3)
        wn = w1.slider("Weight: community need", 0.0, 1.0, 0.4)
        we = w2.slider("Weight: ease of starting", 0.0, 1.0, 0.4)
        wb = w3.slider("Weight: biodiversity potential", 0.0, 1.0, 0.2)
        s = (wn + we + wb) or 1.0
        table["combined"] = (
            wn * table.need_score
            + we * table.feasibility_class.map(ease)
            + wb * table.biodiversity_score
        ) / s
        table = table.sort_values("combined", ascending=False)
    else:
        table = table.sort_values("need_score", ascending=False)
    show = table[
        ["route_id", "label", "length_m", "gap_residents_served", "need_score",
         "feasibility_class", "biodiversity_score"] + (["combined"] if combined else [])
    ].rename(columns={
        "route_id": "Route", "label": "Route", "length_m": "Length m",
        "gap_residents_served": "Gap residents within 100 m (est.)",
        "need_score": "Need (proxy)", "feasibility_class": "Ease of starting (proxy)",
        "biodiversity_score": "Biodiversity potential (proxy)", "combined": "Combined (optional)",
    })  # fmt: skip
    show = show.loc[:, ~show.columns.duplicated(keep="last")]
    st.dataframe(show, hide_index=True, width="stretch")

    ids = [int(i) for i in table.route_id]
    pick = st.selectbox(
        "Route detail (highlighted on the map)",
        ids,
        key="route_pick",
        format_func=lambda i: f"{i}: {routes.set_index('route_id').loc[i, 'label']}",
    )
    r = routes.set_index("route_id").loc[pick]
    st.markdown(f"**Why it ranks this way: {r['label']}**")
    a, b = st.columns(2)
    a.markdown(
        f"- Length {r.length_m} m (measured on the OSM network)\n"
        f"- Residents within 100 m in the access gap: {r.gap_residents_served} (estimate)\n"
        f"- Destinations on or near it: {', '.join(r.destinations) or 'none'} (proxy for likely use, "
        "not observed footfall)\n"
        f"- Green spaces it touches: {r.green_patches_touched}; trees mapped per 100 m: "
        f"{r.trees_per_100m} (OSM, proxy)"
    )
    b.markdown(
        f"- Busy-road share of route {r.busy_road_share:.0%} (proxy for traffic level)\n"
        f"- Mapped crossings: {r.crossings_mapped} (OSM)\n"
        f"- Surface: {', '.join(r.surface_tags)} (OSM tags where mapped)\n"
        f"- Greening projects or wishes within 40 m: {r.n_planned_projects} (municipal data)"
    )
    st.markdown("**Possible interventions:** " + "; ".join(r.interventions))
    st.warning(
        "Needs municipal or on-site review: who owns and manages the space, pavement age and "
        "condition, verge width, underground cables and pipes, planned works beyond the greening "
        "projects layer, and whether routes across private or semi-public land are open to the public."
    )
