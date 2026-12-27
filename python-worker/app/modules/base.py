"""Interface commune des modules de conversion.

Ajouter un outil = écrire une classe qui hérite de Converter et l'enregistrer
avec @register. Le reste de la plateforme ne change pas.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


class ConversionError(Exception):
    """Erreur lisible renvoyée au client."""


@dataclass
class ConversionResult:
    output_path: Path
    metadata: dict = field(default_factory=dict)


class Converter(ABC):
    input_format: str
    output_format: str

    @abstractmethod
    def convert(self, src: Path, dst_dir: Path) -> ConversionResult: ...


_REGISTRY: dict[tuple[str, str], type[Converter]] = {}


def register(cls: type[Converter]) -> type[Converter]:
    _REGISTRY[(cls.input_format, cls.output_format)] = cls
    return cls


def get_converter(input_format: str, output_format: str) -> Converter:
    try:
        return _REGISTRY[(input_format.lower(), output_format.lower())]()
    except KeyError:
        raise ConversionError(
            f"Conversion {input_format} -> {output_format} non supportée"
        ) from None


def supported_formats() -> list[dict[str, str]]:
    return [{"input": i, "output": o} for (i, o) in sorted(_REGISTRY)]
