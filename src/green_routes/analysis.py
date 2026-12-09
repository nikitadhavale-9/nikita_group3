"""Compare Eindhoven neighbourhoods on green access and need; recommend a pilot area.

Run: uv run python -m green_routes.analysis   (needs data/raw/ from green_routes.fetch)

Labels used in the dashboard: measured = taken directly from a source; proxy = derived by us.
"""

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
RD = "EPSG:28992"  # Dutch metric CRS

SHORTLIST = [
    "Bloemenplein",
    "Gildebuurt",
    "Hemelrijken",
    "Joriskwartier",
    "Lakerlopen",
    "Limbeek-Noord",
    "Limbeek-Zuid",
    "Rochusbuurt",
    "Tivoli",
]
# Proxy for "public green": municipal-owned land with vegetation (assumption, see register).
PUBLIC_OWNERS = {
    "BOR",
    "BOR Stedelijk",
    "Grond en Vastgoed",
    "Overige gemeentelijke dienst",
    "Andere overheidsdienst",
    "Waterschap",
}
NOT_GREEN = {"Onbeplant", "Verharding", "Zand", "Braak", "Overig"}
GREEN_POOR_LIMIT = 75  # m2 public green per dwelling, the municipality's own threshold


def public_green(green: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    keep = green["eigenaar"].isin(PUBLIC_OWNERS) & ~green["hoofd_categorie"].isin(NOT_GREEN)
    return green.loc[keep, ["hoofd_categorie", "eigenaar", "geometry"]].to_crs(RD)


def load_buurten() -> gpd.GeoDataFrame:
    b = gpd.read_file(RAW / "cbs_buurten_2025.geojson", encoding="utf-8").to_crs(RD)
    stat = json.loads((RAW / "cbs_statline_85984NED.json").read_text("utf-8"))
    rows = pd.DataFrame(stat["rows"])
    rows["buurtcode"] = rows["WijkenEnBuurten"].str.strip()
    cols = {
        "Woningvoorraad_35": "dwellings",
        "GemiddeldInkomenPerInwoner_78": "income_per_resident_k_eur",
        "k_40PersonenMetLaagsteInkomen_79": "pct_lowest_40_income",
    }
    rows = rows[["buurtcode", *cols]].rename(columns=cols)
    b = b.merge(rows, on="buurtcode", how="left")
    b["is_shortlist"] = b["buurtnaam"].isin(SHORTLIST)
    return b


def green_metrics(buurten: gpd.GeoDataFrame, green: gpd.GeoDataFrame) -> pd.DataFrame:
    """Public green area and fragmentation proxy per neighbourhood (clipped to its boundary)."""
    out = []
    sindex = green.sindex
    for _, row in buurten.iterrows():
        idx = list(sindex.intersection(row.geometry.bounds))
        part = green.iloc[idx].clip(row.geometry)
        part = part[~part.is_empty]
        if part.empty:
            out.append((row["buurtcode"], 0.0, 0, 0.0, 0.0))
            continue
        merged = part.geometry.union_all()
        patches = gpd.GeoSeries([merged], crs=RD).explode(index_parts=False)
        areas = patches.area
        out.append(
            (
                row["buurtcode"],
                float(areas.sum()),
                len(patches),
                float(areas.median()),
                float(areas.max() / areas.sum()),
            )
        )
    return pd.DataFrame(
        out,
        columns=["buurtcode", "green_m2", "n_patches", "median_patch_m2", "largest_patch_share"],
    )


def compare(buurten: gpd.GeoDataFrame, metrics: pd.DataFrame) -> pd.DataFrame:
    df = buurten.drop(columns="geometry").merge(metrics, on="buurtcode")
    df["green_m2_per_dwelling"] = df["green_m2"] / df["dwellings"].where(df["dwellings"] > 0)
    area_ha = df["oppervlakte_land_in_ha"].where(df["oppervlakte_land_in_ha"] > 0)
    df["patches_per_ha_land"] = df["n_patches"] / area_ha
    df["pct_age_0_15_65plus"] = (
        df["percentage_personen_0_tot_15_jaar"] + df["percentage_personen_65_jaar_en_ouder"]
    )
    df["is_green_poor_by_proxy"] = df["green_m2_per_dwelling"] < GREEN_POOR_LIMIT
    return df


def _pct_rank(s: pd.Series, higher_is_worse: bool) -> pd.Series:
    r = s.rank(pct=True)
    return r if higher_is_worse else 1 - r


def need_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Need = mean percentile rank across the whole city: 1.0 is the most in need (proxy)."""
    parts = pd.concat(
        [
            _pct_rank(df["green_m2_per_dwelling"], higher_is_worse=False),
            _pct_rank(df["income_per_resident_k_eur"], higher_is_worse=False),
            _pct_rank(df["pct_lowest_40_income"], higher_is_worse=True),
            _pct_rank(df["pct_age_0_15_65plus"], higher_is_worse=True),
        ],
        axis=1,
    )
    df = df.copy()
    df["need_score"] = parts.mean(axis=1).round(3)
    df["fragmentation_score"] = _pct_rank(df["patches_per_ha_land"], True).round(3)
    return df


def shortlist_neighbours(buurten: gpd.GeoDataFrame) -> dict[str, int]:
    """For each shortlisted area: how many other shortlisted areas touch it (compactness)."""
    s = buurten[buurten["is_shortlist"]].set_index("buurtnaam")
    buffered = s.geometry.buffer(25)  # tolerate small boundary gaps
    return {
        n: int(sum(buffered[n].intersects(g) for m, g in s.geometry.items() if m != n))
        for n in s.index
    }


def recommend(short: pd.DataFrame) -> pd.DataFrame:
    """Pilot suitability = need plus fragmentation, plus a small bonus for shortlisted neighbours."""
    short = short.copy()
    short["pilot_score"] = (
        0.6 * short["need_score"]
        + 0.25 * short["fragmentation_score"]
        + 0.15 * (short["shortlist_neighbours"] / max(short["shortlist_neighbours"].max(), 1))
    ).round(3)
    return short.sort_values("pilot_score", ascending=False)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    buurten = load_buurten()
    green = public_green(gpd.read_file(RAW / "openbaar-groen0.geojson"))
    metrics = green_metrics(buurten, green)
    df = need_scores(compare(buurten, metrics))
    nb = shortlist_neighbours(buurten)
    df["shortlist_neighbours"] = df["buurtnaam"].map(nb)
    short = recommend(df[df["is_shortlist"]])
    short.to_csv(OUT / "shortlist_comparison.csv", index=False)
    df.to_csv(OUT / "city_comparison.csv", index=False)
    sb = buurten[buurten["is_shortlist"]][["buurtcode", "buurtnaam", "geometry"]]
    sb.to_crs(4326).to_file(OUT / "shortlist_buurten.geojson", driver="GeoJSON")
    zone = sb.geometry.union_all().buffer(300)
    near = green[green.intersects(zone)].copy()
    near["geometry"] = near.geometry.simplify(1)
    near.to_crs(4326).to_file(OUT / "green_near_shortlist.geojson", driver="GeoJSON")
    print(short[["buurtnaam", "green_m2_per_dwelling", "need_score", "pilot_score"]].to_string())


if __name__ == "__main__":
    main()
