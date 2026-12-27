"""Traitement d'un job : fichiers ou zip -> conversion -> zip de sortie + rapport."""
import json
import time
import zipfile
from pathlib import Path

from .archive import safe_extract
from .modules import dxf  # noqa: F401  (enregistre les convertisseurs)
from .modules.base import ConversionError, get_converter


def run_job(src: Path, input_format: str, output_format: str, work: Path) -> dict:
    """Convertit src (fichier ou .zip) et renvoie {output_path, report}."""
    converter = get_converter(input_format, output_format)
    in_dir, out_dir = work / "in", work / "out"
    in_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    if src.suffix.lower() == ".zip":
        files = safe_extract(src, in_dir)
    else:
        files = [src]

    ext = f".{input_format.lower()}"
    report: list[dict] = []
    outputs: list[Path] = []
    for f in files:
        started = time.monotonic()
        relative_path = f.relative_to(in_dir) if src.suffix.lower() == ".zip" else Path(f.name)
        entry = {"file": relative_path.as_posix(), "status": "ok"}
        if f.suffix.lower() != ext:
            entry.update(status="ignored", error=f"extension attendue {ext}")
        else:
            try:
                target_dir = out_dir / relative_path.parent
                target_dir.mkdir(parents=True, exist_ok=True)
                res = converter.convert(f, target_dir)
                outputs.append(res.output_path)
                entry["metadata"] = res.metadata
            except ConversionError as exc:
                entry.update(status="error", error=str(exc))
        entry["duration_ms"] = int((time.monotonic() - started) * 1000)
        report.append(entry)

    if not outputs:
        raise ConversionError("Aucun fichier converti")

    if len(outputs) == 1 and src.suffix.lower() != ".zip":
        final = outputs[0]
    else:
        final = work / "result.zip"
        with zipfile.ZipFile(final, "w", zipfile.ZIP_DEFLATED) as zf:
            for o in outputs:
                zf.write(o, o.relative_to(out_dir).as_posix())
            zf.writestr("report.json", json.dumps(report, indent=2, ensure_ascii=False))
    return {"output_path": final, "report": report}
