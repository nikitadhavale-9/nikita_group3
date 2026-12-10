import json

import geopandas as gpd
import networkx as nx
import pandas as pd
from shapely.geometry import box

from green_routes import analysis as an
from green_routes import street as st


def test_residents_within_uses_network_distance():
    G = nx.path_graph(4)  # nodes 0-1-2-3
    nx.set_edge_attributes(G, 200, "length")
    res = pd.Series([10.0, 10.0, 10.0, 10.0], index=[0, 1, 2, 3])
    assert st.residents_within(G, [0], res, 300) == 20.0  # nodes 0 and 1
    assert st.residents_within(G, [0], res, 500) == 30.0  # nodes 0, 1, 2


def test_allocate_residents_sums_to_population():
    b = gpd.GeoDataFrame(
        {"building": ["house", "apartments", "shed"]},
        geometry=[box(0, 0, 10, 10), box(20, 0, 30, 10), box(40, 0, 50, 10)],
        crs=an.RD,
    )
    out = st.allocate_residents(b, 400.0)
    assert len(out) == 2
    assert abs(out.residents.sum() - 400.0) < 1e-6
    assert out.residents.max() > out.residents.min()  # apartments weigh more than a house


def test_feasibility_classes_and_no_money():
    easy = {"length_m": 100, "busy_road_share": 0, "crossings_mapped": 0, "n_planned_projects": 1}
    hard = {"length_m": 1000, "busy_road_share": 1, "crossings_mapped": 3, "n_planned_projects": 0}
    assert st.feasibility(easy)[1] == "high"
    assert st.feasibility(hard)[1] == "low"


def test_processed_routes_for_pilot_are_plausible():
    d = an.OUT / "hemelrijken"
    routes = gpd.read_file(d / "routes.geojson")
    assert 5 <= len(routes) <= 10
    assert {"need_score", "feasibility_class", "biodiversity_score", "length_m"} <= set(routes)
    assert set(routes.feasibility_class) <= {"low", "medium", "high"}
    access = json.loads((d / "access.json").read_text("utf-8"))
    assert access["within_300m"] <= access["within_500m"] <= access["total_residents"]
