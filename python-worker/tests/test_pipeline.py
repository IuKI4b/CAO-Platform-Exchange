import zipfile

import pytest

from app.archive import safe_extract
from app.modules.base import ConversionError
from app.pipeline import run_job


def test_single_file(sample_dxf, tmp_path):
    work = tmp_path / "w"
    work.mkdir()
    res = run_job(sample_dxf, "dxf", "json", work)
    assert res["output_path"].suffix == ".json"
    assert res["report"][0]["status"] == "ok"


def test_zip_with_folders_and_junk(sample_dxf, tmp_path):
    z = tmp_path / "lot.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(sample_dxf, "dossier/a.dxf")
        zf.write(sample_dxf, "b.dxf")
        zf.writestr("notes.txt", "hello")
    work = tmp_path / "w"
    work.mkdir()
    res = run_job(z, "dxf", "json", work)
    with zipfile.ZipFile(res["output_path"]) as zf:
        names = zf.namelist()
    assert "report.json" in names and len([n for n in names if n.endswith(".json")]) == 3
    statuses = {r["file"]: r["status"] for r in res["report"]}
    assert statuses["notes.txt"] == "ignored"


def test_zip_preserves_paths_for_duplicate_filenames(sample_dxf, tmp_path):
    z = tmp_path / "duplicate-names.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(sample_dxf, "front/a.dxf")
        zf.write(sample_dxf, "back/a.dxf")

    res = run_job(z, "dxf", "json", tmp_path / "work")

    with zipfile.ZipFile(res["output_path"]) as zf:
        assert "front/a.json" in zf.namelist()
        assert "back/a.json" in zf.namelist()
    assert {item["file"] for item in res["report"]} == {"front/a.dxf", "back/a.dxf"}


def test_zip_slip_blocked(tmp_path):
    z = tmp_path / "evil.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("../../evil.txt", "x")
    with pytest.raises(ConversionError):
        safe_extract(z, tmp_path / "dest")
    assert not (tmp_path.parent / "evil.txt").exists()


def test_no_valid_file(tmp_path):
    f = tmp_path / "x.txt"
    f.write_text("x")
    work = tmp_path / "w"
    work.mkdir()
    with pytest.raises(ConversionError):
        run_job(f, "dxf", "json", work)
