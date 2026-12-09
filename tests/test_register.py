from green_routes.register import FIELDS, LAYERS, REQUIRED_LAYER_IDS, footfall_verdict


def test_every_required_layer_has_a_row():
    ids = {layer["id"] for layer in LAYERS}
    assert REQUIRED_LAYER_IDS <= ids


def test_every_row_fills_all_fields():
    for layer in LAYERS:
        for field in FIELDS:
            assert str(layer.get(field, "")).strip(), f"{layer['id']} lacks {field}"


def test_footfall_verdict_names_source_and_answer():
    verdict = footfall_verdict()
    assert verdict["answer"] in {"yes", "no"}
    assert verdict["source_checked"].startswith("https://")
