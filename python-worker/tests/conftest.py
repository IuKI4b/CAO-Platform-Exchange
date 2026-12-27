import ezdxf
import pytest


@pytest.fixture
def sample_dxf(tmp_path):
    doc = ezdxf.new("R2018")
    doc.layers.add("PATRON")
    msp = doc.modelspace()
    msp.add_lwpolyline([(0, 0), (100, 0), (100, 50), (0, 50)], close=True, dxfattribs={"layer": "PATRON"})
    msp.add_circle((50, 25), 5, dxfattribs={"layer": "PATRON"})
    path = tmp_path / "patron.dxf"
    doc.saveas(path)
    return path
