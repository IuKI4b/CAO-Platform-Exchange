import json

import pytest

from app.modules import dxf  # noqa: F401
from app.modules.base import ConversionError, get_converter, supported_formats


def test_dxf_to_json(sample_dxf, tmp_path):
    res = get_converter("dxf", "json").convert(sample_dxf, tmp_path)
    data = json.loads(res.output_path.read_text())
    assert "PATRON" in data["layers"]
    assert data["entities"]["LWPOLYLINE"] == 1
    assert data["entities"]["CIRCLE"] == 1


def test_dxf_to_svg(sample_dxf, tmp_path):
    res = get_converter("dxf", "svg").convert(sample_dxf, tmp_path)
    assert res.output_path.read_text().lstrip().startswith(("<?xml", "<svg"))


def test_dxf_to_r2010(sample_dxf, tmp_path):
    res = get_converter("dxf", "dxf-r2010").convert(sample_dxf, tmp_path)
    assert res.metadata["dxf_version"] == "AC1024"


def test_corrupt_dxf(tmp_path):
    bad = tmp_path / "bad.dxf"
    bad.write_text("not a dxf")
    with pytest.raises(ConversionError):
        get_converter("dxf", "json").convert(bad, tmp_path)


def test_unsupported_pair():
    with pytest.raises(ConversionError):
        get_converter("dxf", "xyz")


def test_supported_formats_lists_dxf():
    assert {"input": "dxf", "output": "svg"} in supported_formats()
