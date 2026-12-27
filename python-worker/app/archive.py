"""Extraction sécurisée de zip (zip-slip, zip bomb, nombre de fichiers)."""
import zipfile
from pathlib import Path
from shutil import copyfileobj

from .config import settings
from .modules.base import ConversionError


def safe_extract(zip_path: Path, dest: Path) -> list[Path]:
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    with zipfile.ZipFile(zip_path) as zf:
        infos = [i for i in zf.infolist() if not i.is_dir()]
        if len(infos) > settings.max_zip_entries:
            raise ConversionError("Archive : trop de fichiers")
        if sum(i.file_size for i in infos) > settings.max_zip_uncompressed_bytes:
            raise ConversionError("Archive : taille décompressée trop grande")
        for info in infos:
            target = (dest / info.filename).resolve()
            if dest not in target.parents:
                raise ConversionError(f"Archive : chemin interdit ({info.filename})")
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as out:
                copyfileobj(src, out, length=1024 * 1024)
            extracted.append(target)
    return extracted
