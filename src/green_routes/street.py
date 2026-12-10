"""Street-level analysis for one neighbourhood: walking access, destinations, candidate routes.

Run: uv run python -m green_routes.street Hemelrijken
Needs data/raw/ (green_routes.fetch) and data/processed/ (green_routes.analysis). Downloads the
walking network, buildings, destinations and trees from OpenStreetMap (ODbL) via osmnx.

Evidence labels: measured = read from a dataset attribute; proxy = derived by a rule we chose;
unknown = not in any layer yet, needs municipal or on-site review.
"""

import json
import re
import sys
from itertools import pairwise
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import osmnx as ox
import pandas as pd
from shapely.geometry import LineString, Point

from green_routes import analysis as an

ox.settings.cache_folder = str(an.ROOT / "cache")
ox.settings.useful_tags_way = [*ox.settings.useful_tags_way, "footway", "sidewalk", "surface"]

MIN_GREEN_M2 = 5000  # patches below this are shown as small green, not as access targets
SENSITIVITY_M2 = 1500  # reported as a sensitivity check
SCENARIOS = (300, 500)
MAX_ROUTES = 8
LOW_TRAFFIC = {"residential", "living_street", "service", "footway", "path", "pedestrian", "track"}
BUSY = {"primary", "secondary", "tertiary", "trunk"}
RESIDENTIAL_BUILDINGS = {
    "house", "apartments", "residential", "terrace", "detached", "semidetached_house",
    "bungalow", "dormitory",
}  # fmt: skip
DEST_TYPES = {
    "school": ("amenity", {"school", "kindergarten"}),
    "community": ("amenity", {"community_centre", "library", "place_of_worship"}),
    "shop": ("shop", {"supermarket", "convenience", "bakery"}),
    "health": ("amenity", {"doctors", "pharmacy"}),
    "transit": ("highway", {"bus_stop"}),
}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _first(v):
    return v[0] if isinstance(v, list) else v


def _edge(G, u, v) -> dict:
    return min(G.get_edge_data(u, v).values(), key=lambda d: d.get("length", 1e9))


def path_edges(G, path) -> list[dict]:
    return [_edge(G, u, v) for u, v in pairwise(path)]


def residents_within(G, sources, node_residents: pd.Series, cutoff: float) -> float:
    """Residents whose nearest network node is within `cutoff` metres (network) of any source."""
    if not sources:
        return 0.0
    dist = nx.multi_source_dijkstra_path_length(G, set(sources), cutoff=cutoff, weight="length")
    return float(node_residents[node_residents.index.isin(dist)].sum())


def allocate_residents(buildings: gpd.GeoDataFrame, population: float) -> gpd.GeoDataFrame:
    """Spread the CBS population over residential buildings by floor area (proxy: estimated)."""
    b = buildings[_first_col(buildings, "building").isin(RESIDENTIAL_BUILDINGS)].copy()
    b = b[b.geom_type.isin(["Polygon", "MultiPolygon"])]
    default = pd.Series(np.where(_first_col(b, "building") == "apartments", 3, 1), index=b.index)
    raw = b["building:levels"] if "building:levels" in b else pd.Series(np.nan, index=b.index)
    levels = pd.to_numeric(raw, errors="coerce").fillna(default)
    weight = b.geometry.area * levels
    b["residents"] = population * weight / weight.sum()
    b["geometry"] = b.geometry.centroid
    return b[["residents", "geometry"]]


def _first_col(df, col):
    return df[col].map(_first) if col in df else pd.Series("", index=df.index)


def tag_destinations(feats: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    rows = []
    for kind, (key, values) in DEST_TYPES.items():
        if key not in feats:
            continue
        sel = feats[feats[key].isin(values)]
        for _, r in sel.iterrows():
            name = r.get("name")
            rows.append((kind, name if isinstance(name, str) else kind, r.geometry.centroid))
    return gpd.GeoDataFrame(rows, columns=["kind", "name", "geometry"], crs=an.RD)


def entrance_nodes(nodes: gpd.GeoDataFrame, patches: gpd.GeoSeries, reach: float = 30) -> dict:
    out = {}
    for pid, geom in patches.items():
        near = nodes[nodes.distance(geom) <= reach]
        if len(near):
            out[pid] = list(near.index)
    return out


def route_metrics(G, path, ctx) -> dict:
    edges = path_edges(G, path)
    length = sum(e.get("length", 0) for e in edges)
    hw = [_first(e.get("highway", "")) for e in edges]
    lens = np.array([e.get("length", 0) for e in edges])
    busy_share = float(lens[[h in BUSY for h in hw]].sum() / length) if length else 0.0
    low_share = float(lens[[h in LOW_TRAFFIC for h in hw]].sum() / length) if length else 0.0
    footway_share = (
        float(lens[[h in {"footway", "path", "pedestrian"} for h in hw]].sum() / length)
        if length
        else 0.0
    )
    crossings = sum(1 for e in edges if _first(e.get("footway", "")) == "crossing")
    surfaces = [_first(e.get("surface")) for e in edges if e.get("surface") is not None]
    line = LineString([Point(G.nodes[n]["x"], G.nodes[n]["y"]) for n in path])
    nn = ctx["nodes_idx"]
    near_nodes = list(
        nx.multi_source_dijkstra_path_length(G, set(path), cutoff=100, weight="length")
    )
    gap_served = float(ctx["gap_res"][ctx["gap_res"].index.isin(near_nodes)].sum())
    all_served = float(ctx["node_res"][ctx["node_res"].index.isin(near_nodes)].sum())
    dests = ctx["dest_nodes"]
    on_route = sorted({k for n, k in dests if n in set(near_nodes[: len(near_nodes)])})
    trees = int(ctx["trees"].distance(line).lt(15).sum())
    planned = ctx["projects"][ctx["projects"].distance(line) < 40]
    big_b = int((ctx["big_buildings"].distance(line) < 20).sum())
    patches_near = int((ctx["patches"].distance(line) < 30).sum())
    del nn
    return {
        "length_m": round(length),
        "busy_road_share": round(busy_share, 2),
        "low_traffic_share": round(low_share, 2),
        "path_share": round(footway_share, 2),
        "crossings_mapped": crossings,
        "surface_tags": sorted({str(s) for s in surfaces}) or ["not mapped"],
        "gap_residents_served": round(gap_served),
        "residents_within_100m": round(all_served),
        "destinations": on_route,
        "trees_per_100m": round(trees / max(length, 1) * 100, 1),
        "planned_projects": [str(s) for s in planned.get("status", pd.Series(dtype=str))],
        "n_planned_projects": len(planned),
        "large_buildings_nearby": big_b,
        "green_patches_touched": patches_near,
    }


def feasibility(m: dict) -> tuple[float, str]:
    score = 1.0
    score -= min(m["length_m"] / 600, 1) * 0.3
    score -= m["busy_road_share"] * 0.3
    score -= min(m["crossings_mapped"], 3) / 3 * 0.1
    score += 0.15 if m["n_planned_projects"] else 0
    score = float(np.clip(score, 0, 1))
    return round(score, 2), "high" if score >= 0.7 else "medium" if score >= 0.45 else "low"


def interventions(m: dict) -> list[str]:
    out = []
    if m["low_traffic_share"] >= 0.4 and m["trees_per_100m"] < 3:
        out.append("Street trees or planting strips (check verge width, cables and pipes)")
    if m["path_share"] >= 0.2:
        out.append("Rain garden or planted edge along the path")
    if m["green_patches_touched"] >= 1:
        out.append("Park entrance or path link to the green space")
    if set(m["destinations"]) & {"school", "community", "shop"}:
        out.append("Pocket green space at the destination")
    if m["large_buildings_nearby"]:
        out.append("Green roof or wall on large nearby buildings (owner agreement needed)")
    if m["busy_road_share"] > 0.15 or m["crossings_mapped"]:
        out.append("Safer crossing or traffic calming before greening")
    return out or ["Planting along the route (ownership and space to be checked)"]


def build_area(name: str) -> Path:
    cities = pd.read_csv(an.OUT / "city_comparison.csv")
    row = cities[cities.buurtnaam == name].iloc[0]
    b = an.load_buurten()
    area = b[b.buurtnaam == name].geometry.iloc[0]
    zone = area.buffer(500)
    zone_ll = gpd.GeoSeries([zone], crs=an.RD).to_crs(4326).iloc[0]

    G = ox.project_graph(ox.graph_from_polygon(zone_ll, network_type="walk"), to_crs=an.RD)
    G = ox.convert.to_undirected(G)
    nodes = ox.graph_to_gdfs(G, edges=False)

    green_all = an.public_green(gpd.read_file(an.RAW / "openbaar-groen0.geojson"))
    green_all = green_all[green_all.intersects(zone.buffer(100))]
    merged = gpd.GeoSeries([green_all.geometry.union_all()], crs=an.RD).explode(index_parts=False)
    merged = merged.reset_index(drop=True)
    patches = merged[merged.area >= MIN_GREEN_M2]
    small = merged[merged.area < MIN_GREEN_M2]
    ent = entrance_nodes(nodes, patches)
    sources = sorted({n for ns in ent.values() for n in ns})

    bld = ox.features_from_polygon(zone_ll, {"building": True}).to_crs(an.RD)
    inside = bld[bld.geometry.centroid.within(area)]
    res = allocate_residents(inside, float(row.aantal_inwoners))
    res["node"] = ox.distance.nearest_nodes(G, res.geometry.x.values, res.geometry.y.values)
    node_res = res.groupby("node")["residents"].sum()
    d_all = nx.multi_source_dijkstra_path_length(G, set(sources), cutoff=500, weight="length")
    res["dist_green_m"] = res["node"].map(d_all).fillna(999).round()
    total = float(res.residents.sum())
    access = {
        f"within_{s}m": round(float(res[res.dist_green_m <= s].residents.sum())) for s in SCENARIOS
    }
    patches_s = merged[merged.area >= SENSITIVITY_M2]
    src_s = {n for ns in entrance_nodes(nodes, patches_s).values() for n in ns}
    d_s = nx.multi_source_dijkstra_path_length(G, src_s, cutoff=500, weight="length")
    res["dist_green_small_m"] = res["node"].map(d_s).fillna(999).round()
    access["sensitivity"] = {
        f"min_green_{SENSITIVITY_M2}m2": {
            f"within_{s}m": round(float(res[res.dist_green_small_m <= s].residents.sum()))
            for s in SCENARIOS
        }
        | {"green_patches": len(patches_s)}
    }
    access.update(
        total_residents=round(total),
        method="CBS 2025 population spread over residential OSM buildings by floor area (estimate)",
        green_patches=len(patches),
        min_green_m2=MIN_GREEN_M2,
    )
    gap_nodes = {n for n, d in d_all.items() if d <= 300}
    gap_res = node_res[~node_res.index.isin(gap_nodes)]

    feats = ox.features_from_polygon(
        zone_ll, {"amenity": True, "shop": True, "highway": ["bus_stop"]}
    )
    dest = tag_destinations(feats.to_crs(an.RD))
    dest["node"] = ox.distance.nearest_nodes(G, dest.geometry.x.values, dest.geometry.y.values)
    trees = ox.features_from_polygon(zone_ll, {"natural": "tree"}).to_crs(an.RD).geometry.centroid
    proj = gpd.read_file(an.RAW / "vergroeningsprojecten.geojson").to_crs(an.RD)
    proj = proj[proj.distance(area) < 500]
    big = inside[
        _first_col(inside, "building").isin({"apartments", "retail", "commercial", "school"})
    ].geometry

    ctx = {
        "nodes_idx": nodes, "gap_res": gap_res, "node_res": node_res, "trees": trees,
        "projects": proj,
        "big_buildings": big, "patches": patches,
        "dest_nodes": list(zip(dest.node, dest.kind, strict=True)),
    }  # fmt: skip

    # Candidate routes: destination -> nearest green entrance; green patch <-> green patch.
    cands = []
    for _, d in dest[dest.geometry.within(area.buffer(150))].iterrows():
        if d.node in d_all and d_all[d.node] == 0:
            continue
        try:
            _, path = nx.multi_source_dijkstra(G, set(sources), target=d.node, weight="length")
        except nx.NetworkXNoPath:
            continue
        cands.append((f"{d.kind}: {d['name']}", path[::-1], d.kind))
    pids = list(ent)
    for i, p in enumerate(pids):
        for q in pids[i + 1 :]:
            best = None
            for a in ent[p][:15]:
                dist, path = nx.single_source_dijkstra(G, a, cutoff=700, weight="length")
                for c in ent[q]:
                    if c in dist and (best is None or dist[c] < best[0]):
                        best = (dist[c], path[c])
            if best and best[0] > 40:
                cands.append((f"green link {p}-{q}", best[1], "link"))

    scored = []
    for label, path, kind in cands:
        if len(path) < 2:
            continue
        m = route_metrics(G, path, ctx)
        if m["length_m"] < 60 or m["length_m"] > 1200:
            continue
        m["label"], m["kind"], m["path"] = label, kind, path
        scored.append(m)
    gmax = max([m["gap_residents_served"] for m in scored] + [1])
    for m in scored:
        m["need_score"] = round(
            0.5 * float(row.need_score) + 0.5 * m["gap_residents_served"] / gmax, 3
        )
        m["feasibility_score"], m["feasibility_class"] = feasibility(m)
        conn = 1.0 if m["kind"] == "link" else 0.5 if m["green_patches_touched"] else 0.0
        opp = 1 - min(m["trees_per_100m"] / 5, 1)
        m["biodiversity_score"] = round(
            0.5 * conn + 0.3 * opp + 0.2 * (1 if m["n_planned_projects"] else 0), 3
        )
        m["interventions"] = interventions(m)
    scored.sort(key=lambda m: -(m["need_score"] + m["feasibility_score"] + m["biodiversity_score"]))
    chosen = []
    for m in scored:
        es = set(zip(m["path"][:-1], m["path"][1:], strict=False))
        if all(
            len(es & set(zip(c["path"][:-1], c["path"][1:], strict=False))) < 0.4 * len(es)
            for c in chosen
        ):
            chosen.append(m)
        if len(chosen) == MAX_ROUTES:
            break

    out = an.OUT / slug(name)
    out.mkdir(parents=True, exist_ok=True)
    feats_out = []
    for i, m in enumerate(chosen, 1):
        line = LineString([Point(G.nodes[n]["x"], G.nodes[n]["y"]) for n in m["path"]])
        props = {k: v for k, v in m.items() if k not in {"path"}}
        props["route_id"] = i
        feats_out.append(gpd.GeoDataFrame([props], geometry=[line], crs=an.RD))
    routes = pd.concat(feats_out) if feats_out else gpd.GeoDataFrame()
    routes = gpd.GeoDataFrame(routes, crs=an.RD).to_crs(4326)
    routes["interventions"] = routes["interventions"].map(json.dumps)
    for c in ("destinations", "planned_projects", "surface_tags"):
        routes[c] = routes[c].map(json.dumps)
    routes.to_file(out / "routes.geojson", driver="GeoJSON")
    edges = ox.graph_to_gdfs(G, nodes=False)[["highway", "length", "geometry"]]
    edges["highway"] = edges["highway"].map(lambda v: str(_first(v)))
    edges.to_crs(4326).to_file(out / "network.geojson", driver="GeoJSON")
    patches_out = gpd.GeoDataFrame(geometry=patches.simplify(1), crs=an.RD).to_crs(4326)
    patches_out["kind"] = "green space"
    small_out = gpd.GeoDataFrame(geometry=small.simplify(1), crs=an.RD).to_crs(4326)
    small_out["kind"] = "small green"
    pd.concat([patches_out, small_out]).to_file(out / "green.geojson", driver="GeoJSON")
    dest[["kind", "name", "geometry"]].to_crs(4326).to_file(
        out / "destinations.geojson", driver="GeoJSON"
    )
    res[["residents", "dist_green_m", "dist_green_small_m", "geometry"]].to_crs(4326).to_file(
        out / "residents.geojson", driver="GeoJSON"
    )
    gpd.GeoSeries([area], crs=an.RD).to_crs(4326).to_file(
        out / "boundary.geojson", driver="GeoJSON"
    )
    access["need_score_neighbourhood"] = float(row.need_score)
    (out / "access.json").write_text(json.dumps(access, indent=2), "utf-8")
    print(json.dumps(access, indent=2))
    print(
        routes[
            ["route_id", "label", "length_m", "need_score", "feasibility_class", "biodiversity_score",
             "gap_residents_served"]
        ].to_string()
    )  # fmt: skip
    return out


if __name__ == "__main__":
    build_area(sys.argv[1] if len(sys.argv) > 1 else "Hemelrijken")
