import json
from pathlib import Path

import pandas as pd
import pydeck as pdk
import streamlit as st

from green_routes import street_view
from green_routes.register import FIELDS, LAYERS, footfall_verdict

PROCESSED = Path(__file__).resolve().parents[2] / "data" / "processed"

st.set_page_config(page_title="Green routes, Eindhoven", layout="wide")
st.title("Green routes, Eindhoven")
st.caption(
    "Screening tool to choose where to investigate first. Scores built from proxies are not "
    "measured footfall, confirmed public access, construction costs or proven ecological benefit."
)

COLUMNS = {
    "buurtnaam": "Neighbourhood",
    "pilot_score": "Pilot score (proxy)",
    "need_score": "Need (proxy)",
    "fragmentation_score": "Green fragmentation (proxy)",
    "shortlist_neighbours": "Shortlisted neighbours",
    "green_m2_per_dwelling": "Public green m2 per dwelling (proxy)",
    "n_patches": "Green patches (proxy)",
    "aantal_inwoners": "Residents 2025 (measured)",
    "income_per_resident_k_eur": "Income per resident, k EUR 2024 (measured)",
    "pct_lowest_40_income": "% persons in lowest-40% income 2024 (measured)",
    "pct_age_0_15_65plus": "% aged 0-15 or 65+ 2025 (measured)",
}


@st.cache_data
def load():
    table = pd.read_csv(PROCESSED / "shortlist_comparison.csv")
    areas = json.loads((PROCESSED / "shortlist_buurten.geojson").read_text("utf-8"))
    green = json.loads((PROCESSED / "green_near_shortlist.geojson").read_text("utf-8"))
    return table, areas, green


def reasons(row: pd.Series) -> str:
    bits = [
        f"{row.green_m2_per_dwelling:.0f} m2 public green per dwelling (proxy; limit 75)",
        f"{int(row.n_patches)} separate green patches (proxy for fragmentation)",
        (
            f"{int(row.shortlist_neighbours)} other shortlisted neighbourhoods touch it, so a "
            "connected pilot area is possible"
        ),
        f"{row.pct_lowest_40_income:.0f}% of persons in the lowest-40% income group (2024)",
    ]
    if pd.notna(row.income_per_resident_k_eur):
        bits.append(f"average income {row.income_per_resident_k_eur * 1000:,.0f} EUR per resident")
    else:
        bits.append("income per resident not published by CBS for this area")
    return "; ".join(bits)


tab_pilot, tab_street, tab_register = st.tabs(
    ["1. Choose neighbourhood", "2. Street level", "Data register"]
)

with tab_street:
    areas_done = street_view.processed_areas()
    if not areas_done:
        st.warning("Run `uv run python -m green_routes.street Hemelrijken` first.")
    else:
        area_pick = st.selectbox(
            "Neighbourhood (street-level analysis exists for these)",
            areas_done,
            format_func=lambda a: a.replace("-", " ").title(),
        )
        street_view.render(area_pick)

with tab_pilot:
    if not (PROCESSED / "shortlist_comparison.csv").exists():
        st.warning(
            "Run `uv run python -m green_routes.fetch` then `python -m green_routes.analysis`."
        )
    else:
        table, areas, green = load()
        best = table.iloc[0]
        st.subheader(f"Recommended pilot: {best.buurtnaam}")
        st.write(reasons(best))
        st.info(
            "Recommendation is a screening result from proxies. A person confirms the pilot "
            "neighbourhood and key parks or destinations before route analysis (ticket 3)."
        )

        scores = dict(zip(table.buurtcode, table.pilot_score, strict=True))
        for f in areas["features"]:
            s = scores[f["properties"]["buurtcode"]]
            f["properties"]["pilot_score"] = s
            f["properties"]["fill"] = [int(255 - 200 * s), int(90 + 80 * s), 60, 150]
        layers = [
            pdk.Layer(
                "GeoJsonLayer",
                green,
                get_fill_color=[60, 160, 80, 120],
                stroked=False,
                pickable=False,
            ),
            pdk.Layer(
                "GeoJsonLayer",
                areas,
                get_fill_color="properties.fill",
                get_line_color=[40, 40, 40],
                line_width_min_pixels=2,
                pickable=True,
                opacity=0.5,
            ),
        ]
        view = pdk.ViewState(latitude=51.443, longitude=5.485, zoom=12)
        st.pydeck_chart(
            pdk.Deck(
                layers=layers,
                initial_view_state=view,
                map_style="light",
                tooltip={"text": "{buurtnaam}\npilot score {pilot_score}"},
            )
        )
        st.caption(
            "Outlined areas: the nine officially identified green-poor neighbourhoods, shaded by "
            "pilot score (greener = higher). Green polygons: municipal-owned vegetated land "
            "within 300 m (proxy for public green; ownership not checked on site)."
        )
        st.dataframe(table[list(COLUMNS)].rename(columns=COLUMNS), hide_index=True, width="stretch")
        st.markdown(
            "**Sources and dates.** Boundaries, residents and age: CBS Wijk- en Buurtkaart 2025. "
            "Income and dwellings: CBS Kerncijfers wijken en buurten 2024 (table 85984NED); "
            "income is missing for small areas. Public green: Eindhoven Open Data `openbaar-groen0`, "
            "modified 2026-12-07. Need = mean city-wide percentile rank of low green per dwelling, "
            "low income, high lowest-40% share and high 0-15/65+ share. Pilot score = 0.6 need + "
            "0.25 fragmentation + 0.15 shortlisted neighbours. Weights are an assumption."
        )

with tab_register:
    st.subheader("Layers")
    st.dataframe(pd.DataFrame(LAYERS)[["id", *FIELDS]], hide_index=True, width="stretch")
    st.subheader("Footfall and traffic counts")
    verdict = footfall_verdict()
    st.markdown(f"**Downloadable counts available: {verdict['answer']}.** {verdict['detail']}")
    st.markdown(f"Source checked: {verdict['source_checked']}")
