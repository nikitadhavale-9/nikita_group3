import geopandas as gpd
import pandas as pd
from shapely.geometry import box

from green_routes import analysis as a


def _green(owner, cat, geom):
    return gpd.GeoDataFrame(
        {"eigenaar": [owner], "hoofd_categorie": [cat]}, geometry=[geom], crs=a.RD
    )


def test_public_green_keeps_municipal_vegetation_only():
    g = pd.concat(
        [
            _green("BOR", "Gazon", box(0, 0, 1, 1)),
            _green("Particulier", "Gazon", box(0, 0, 1, 1)),
            _green("BOR", "Verharding", box(0, 0, 1, 1)),
        ],
        ignore_index=True,
    )
    assert len(a.public_green(gpd.GeoDataFrame(g, crs=a.RD))) == 1


def test_green_metrics_clips_and_counts_patches():
    buurten = gpd.GeoDataFrame({"buurtcode": ["X"]}, geometry=[box(0, 0, 100, 100)], crs=a.RD)
    green = gpd.GeoDataFrame(
        geometry=[box(0, 0, 10, 10), box(50, 50, 60, 60), box(90, 90, 130, 130)], crs=a.RD
    )
    m = a.green_metrics(buurten, green).iloc[0]
    assert m.n_patches == 3
    assert abs(m.green_m2 - (100 + 100 + 100)) < 1e-6  # third patch clipped to 10 x 10


def test_need_score_orders_poorer_greener_lower():
    df = pd.DataFrame(
        {
            "green_m2_per_dwelling": [5.0, 200.0],
            "income_per_resident_k_eur": [25.0, 45.0],
            "pct_lowest_40_income": [55.0, 30.0],
            "pct_age_0_15_65plus": [40.0, 25.0],
            "patches_per_ha_land": [3.0, 0.5],
        }
    )
    out = a.need_scores(df)
    assert out.need_score[0] > out.need_score[1]
    assert out.fragmentation_score[0] > out.fragmentation_score[1]


def test_recommend_ranks_by_pilot_score():
    short = pd.DataFrame(
        {
            "buurtnaam": ["A", "B"],
            "need_score": [0.9, 0.5],
            "fragmentation_score": [0.5, 0.5],
            "shortlist_neighbours": [0, 2],
        }
    )
    assert a.recommend(short).iloc[0].buurtnaam == "A"


def test_processed_shortlist_has_nine_official_areas():
    t = pd.read_csv(a.OUT / "shortlist_comparison.csv")
    assert sorted(t.buurtnaam) == sorted(a.SHORTLIST)
    assert (t.green_m2_per_dwelling < a.GREEN_POOR_LIMIT).all()
