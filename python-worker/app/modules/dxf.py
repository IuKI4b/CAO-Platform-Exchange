import json
from pathlib import Path

import ezdxf
from ezdxf import recover
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend

from .base import ConversionError, ConversionResult, Converter, register


def _load(src: Path):
    try:
        doc, _auditor = recover.readfile(str(src))
    except (IOError, ezdxf.DXFStructureError) as exc:
        raise ConversionError(f"Fichier DXF illisible : {exc}") from exc
    return doc


def dxf_summary(doc) -> dict:
    msp = doc.modelspace()
    counts: dict[str, int] = {}
    for e in msp:
        counts[e.dxftype()] = counts.get(e.dxftype(), 0) + 1
    return {
        "dxf_version": doc.dxfversion,
        "layers": sorted(layer.dxf.name for layer in doc.layers),
        "entities": counts,
        "units": doc.units,
    }


@register
class DxfToJson(Converter):
    """Extrait la structure du fichier (calques, entités) : base des stats et de l'aperçu."""

    input_format = "dxf"
    output_format = "json"

    def convert(self, src: Path, dst_dir: Path) -> ConversionResult:
        doc = _load(src)
        summary = dxf_summary(doc)
        out = dst_dir / f"{src.stem}.json"
        out.write_text(json.dumps(summary, indent=2, ensure_ascii=False))
        return ConversionResult(out, summary)


@register
class DxfToSvg(Converter):
    input_format = "dxf"
    output_format = "svg"

    def convert(self, src: Path, dst_dir: Path) -> ConversionResult:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        doc = _load(src)
        fig = plt.figure()
        ax = fig.add_axes([0, 0, 1, 1])
        ctx = RenderContext(doc)
        Frontend(ctx, MatplotlibBackend(ax)).draw_layout(doc.modelspace(), finalize=True)
        out = dst_dir / f"{src.stem}.svg"
        fig.savefig(out, format="svg")
        plt.close(fig)
        return ConversionResult(out, dxf_summary(doc))


@register
class DxfToDxfR2010(Converter):
    """Réécrit un DXF en version R2010 (compatibilité large)."""

    input_format = "dxf"
    output_format = "dxf-r2010"

    def convert(self, src: Path, dst_dir: Path) -> ConversionResult:
        doc = _load(src)
        doc.dxfversion = "AC1024"
        out = dst_dir / f"{src.stem}_r2010.dxf"
        doc.saveas(out)
        return ConversionResult(out, dxf_summary(doc))
