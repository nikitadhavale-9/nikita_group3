"""Fetch raw layers into data/raw/ (gitignored). Run: uv run python -m green_routes.fetch"""

import json
from pathlib import Path

import requests

RAW = Path(__file__).resolve().parents[2] / "data" / "raw"
PORTAL = "https://data.eindhoven.nl/api/explore/v2.1/catalog/datasets"
CBS_GEO = "https://api.pdok.nl/cbs/wijken-en-buurten-2025/ogc/v1/collections/buurten/items"
CBS_STAT = "https://opendata.cbs.nl/ODataApi/odata/85984NED"
EINDHOVEN = "GM0772"


def _get(url: str, **kw) -> requests.Response:
    r = requests.get(url, timeout=180, **kw)
    r.raise_for_status()
    return r


def fetch_buurten() -> Path:
    r = _get(CBS_GEO, params={"f": "json", "limit": 300, "filter": f"gemeentecode='{EINDHOVEN}'"})
    out = RAW / "cbs_buurten_2025.geojson"
    out.write_bytes(r.content)
    return out


def fetch_statline() -> Path:
    """Income, dwellings and WOZ per buurt: absent from the PDOK feed, present in StatLine."""
    meta = _get(f"{CBS_STAT}/TableInfos", params={"$format": "json"}).json()["value"][0]
    rows = _get(
        f"{CBS_STAT}/TypedDataSet",
        params={"$filter": "startswith(WijkenEnBuurten,'BU0772')", "$format": "json"},
    ).json()["value"]
    out = RAW / "cbs_statline_85984NED.json"
    out.write_text(
        json.dumps({"title": meta["Title"], "period": meta["Period"], "rows": rows}), "utf-8"
    )
    return out


def fetch_dataset(dataset: str, name: str | None = None) -> Path:
    r = _get(f"{PORTAL}/{dataset}/exports/geojson", stream=True)
    out = RAW / f"{name or dataset}.geojson"
    with out.open("wb") as fh:
        for chunk in r.iter_content(1 << 20):
            fh.write(chunk)
    return out


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for step in (
        fetch_buurten,
        fetch_statline,
        lambda: fetch_dataset("openbaar-groen0"),
        lambda: fetch_dataset("vergroenen-groenarme-buurten"),
        lambda: fetch_dataset("vergroeningsprojecten"),
    ):
        path = step()
        print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
