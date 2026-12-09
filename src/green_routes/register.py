"""Data register: every candidate layer with source, date, license, coverage, format.

Audited 2026-12-09 from each source's metadata. "unknown" means the source did not
state it or it was not yet checked; later tickets refine these rows.
"""

FIELDS = ("name", "source", "date", "license", "coverage", "format", "notes")

_PORTAL = "https://data.eindhoven.nl/explore/dataset"

LAYERS = [
    {
        "id": "green_poor",
        "name": "Green-poor neighbourhoods and greening projects",
        "source": f"{_PORTAL}/vergroenen-groenarme-buurten/",
        "date": "modified 2026-12-06",
        "license": "unknown (not stated on portal)",
        "coverage": "70 project locations in 9 named neighbourhoods, Eindhoven",
        "format": "Opendatasoft API; GeoJSON/Shapefile export",
        "notes": (
            "Shortlist: Bloemenplein, Gildebuurt, Hemelrijken, Joriskwartier, Lakerlopen, "
            "Limbeek-Noord, Limbeek-Zuid, Rochusbuurt, Tivoli (under 75 m2 public green per "
            "dwelling). Holds project locations, not neighbourhood boundaries."
        ),
    },
    {
        "id": "greening_projects",
        "name": "Municipal greening projects and wish map",
        "source": f"{_PORTAL}/vergroeningsprojecten/",
        "date": "modified 2026-12-04",
        "license": "unknown (not stated on portal)",
        "coverage": "125 point locations, Eindhoven",
        "format": "Opendatasoft API; GeoJSON/Shapefile export",
        "notes": "Wishes and de-paving locations: use as planned or wished works, not as outcomes.",
    },
    {
        "id": "public_green",
        "name": "Public green",
        "source": f"{_PORTAL}/openbaar-groen0/",
        "date": "modified 2026-12-07",
        "license": "Publiek domein (public domain)",
        "coverage": "60,503 records, Eindhoven",
        "format": "Opendatasoft API; GeoJSON/Shapefile export",
        "notes": "Municipally managed green; may exclude private or other-owner green.",
    },
    {
        "id": "trees",
        "name": "Municipal trees",
        "source": f"{_PORTAL}/bomen/",
        "date": "modified 2026-12-07",
        "license": "Publiek domein (public domain)",
        "coverage": "127,861 records, Eindhoven",
        "format": "Opendatasoft API; GeoJSON/Shapefile export",
        "notes": "Municipal trees only; trees on other land are missing.",
    },
    {
        "id": "pavement",
        "name": "Pavement type and management",
        "source": f"{_PORTAL}/bestrating/",
        "date": "modified 2026-12-07",
        "license": "Publiek domein (public domain)",
        "coverage": "108,886 records, Eindhoven",
        "format": "Opendatasoft API; GeoJSON/Shapefile export",
        "notes": "Pavement age and management fields to be confirmed when the layer is used.",
    },
    {
        "id": "bgt",
        "name": "BGT detailed map (PDOK)",
        "source": "https://api.pdok.nl/lv/bgt/ogc/v1",
        "date": "unknown (continuously updated; not yet checked)",
        "license": "CC0 1.0 (public domain dedication)",
        "coverage": "Netherlands, filter to Eindhoven",
        "format": "OGC API Features (GeoJSON)",
        "notes": "Detailed surfaces, verges and paths; use to fill gaps in other layers.",
    },
    {
        "id": "cbs",
        "name": "CBS neighbourhood boundaries and statistics",
        "source": "https://api.pdok.nl/cbs/wijken-en-buurten-2025/ogc/v1",
        "date": "Wijk- en Buurtkaart 2025 (statistics year per indicator: to be shown)",
        "license": "CC BY 4.0",
        "coverage": "all Dutch neighbourhoods; neighbourhood level only",
        "format": "OGC API Features; GeoPackage download at cbs.nl",
        "notes": "Income, age groups and population stay at neighbourhood level.",
    },
    {
        "id": "osm",
        "name": "OpenStreetMap streets and paths",
        "source": "https://www.openstreetmap.org (via QuickOSM or osmnx)",
        "date": "unknown (date of download, not yet fetched)",
        "license": "ODbL 1.0, attribution required",
        "coverage": "Eindhoven walking network",
        "format": "Overpass API / OSM extract",
        "notes": "Fills gaps in streets and paths; crowd-sourced, quality varies.",
    },
    {
        "id": "traffic_counts",
        "name": "Footfall and traffic counts",
        "source": "https://data.eindhoven.nl/api/explore/v2.1/catalog/datasets",
        "date": "searched 2026-12-09",
        "license": "not applicable",
        "coverage": "none found",
        "format": "none",
        "notes": "No downloadable counts found; use road type and nearby destinations as proxies.",
    },
    {
        "id": "residents_grid",
        "name": "Resident locations (CBS 100 m grid, BAG addresses)",
        "source": "unknown (to be audited in the walking-access ticket)",
        "date": "unknown",
        "license": "unknown",
        "coverage": "unknown",
        "format": "unknown",
        "notes": "Falls back to an even spread over residential area; labelled estimated.",
    },
]

REQUIRED_LAYER_IDS = {
    "green_poor",
    "greening_projects",
    "public_green",
    "trees",
    "pavement",
    "bgt",
    "cbs",
    "osm",
    "traffic_counts",
}


def footfall_verdict() -> dict:
    """Verdict on downloadable pedestrian or traffic counts for Eindhoven."""
    return {
        "answer": "no",
        "source_checked": "https://data.eindhoven.nl/api/explore/v2.1/catalog/datasets",
        "detail": (
            "Searched the Eindhoven Open Data catalogue for voetgangers, telling, "
            "verkeersintensiteit, intensiteit and verkeer on 2026-12-09. Hits were traffic-light "
            "locations, traffic signs and parking data, not counts. Use nearby destinations and "
            "road type as a likely-use proxy, never as observed footfall."
        ),
    }
