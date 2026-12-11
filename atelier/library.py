"""Scan a directory of model zip files (no Qt dependency).

Zip layout::

    Ivy01.zip
        contact1.jpg, contact2.jpg, ...   (thumbnail sheets, top level)
        Ivy001/Ivy001_1.jpg, ...          (one folder per pose)
        Ivy002/...
"""
from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


def natural_key(s: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]


def _is_image(name: str) -> bool:
    base = name.rsplit("/", 1)[-1]
    return (
        not base.startswith(".")
        and not name.startswith("__MACOSX/")
        and Path(base).suffix.lower() in IMAGE_EXTS
    )


@dataclass
class Pose:
    name: str
    images: List[str]  # member names inside the zip


@dataclass
class ZipEntry:
    path: Path
    poses: List[Pose] = field(default_factory=list)
    contact_sheets: List[str] = field(default_factory=list)

    @property
    def title(self) -> str:
        return self.path.stem

    @property
    def pose_count(self) -> int:
        return len(self.poses)

    @property
    def image_count(self) -> int:
        return sum(len(p.images) for p in self.poses)

    @property
    def thumbnail_member(self) -> Optional[str]:
        if self.contact_sheets:
            return self.contact_sheets[0]
        if self.poses and self.poses[0].images:
            return self.poses[0].images[0]
        return None

    def read(self, member: str) -> bytes:
        with zipfile.ZipFile(self.path) as zf:
            return zf.read(member)


def scan_zip(path: Path) -> ZipEntry:
    entry = ZipEntry(path=path)
    poses = {}
    with zipfile.ZipFile(path) as zf:
        for name in zf.namelist():
            if name.endswith("/") or not _is_image(name):
                continue
            parts = name.split("/")
            if len(parts) == 1:
                entry.contact_sheets.append(name)
            else:
                poses.setdefault(parts[0], []).append(name)
    entry.contact_sheets.sort(key=natural_key)
    entry.poses = [
        Pose(folder, sorted(imgs, key=natural_key))
        for folder, imgs in sorted(poses.items(), key=lambda kv: natural_key(kv[0]))
    ]
    return entry


def scan_directory(directory: Path) -> List[ZipEntry]:
    """Return entries for every readable .zip in directory, sorted by name."""
    entries = []
    for p in sorted(directory.glob("*.zip"), key=lambda p: natural_key(p.name)):
        if p.name.startswith("."):
            continue
        try:
            entries.append(scan_zip(p))
        except (zipfile.BadZipFile, OSError):
            continue  # skip unreadable archives
    return entries
