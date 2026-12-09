from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "src" / "green_routes" / "app.py"


def test_register_page_loads_without_exception():
    at = AppTest.from_file(str(APP), default_timeout=30).run()
    assert not at.exception
    assert any("green routes" in t.value.lower() for t in at.title)
    assert any("recommended pilot" in s.value.lower() for s in at.subheader)
    assert any("footfall" in s.value.lower() for s in at.subheader)
    assert any("available: no" in m.value.lower() for m in at.markdown)
