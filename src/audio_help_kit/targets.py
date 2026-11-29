"""Load platform loudness targets from targets/platforms.yaml.

The values live in the YAML file, never in code, so they can be updated
without touching Python.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import yaml

REQUIRED_FIELDS = ("name", "lufs", "true_peak", "source_url", "checked_on")

LOUDER_MARGIN = 0.5
"""A file counts as louder than the target (for true_peak_if_louder) only above target + this many LU,
so measurement rounding doesn't flip the limit back and forth."""


class UnknownPlatformError(KeyError):
    """The requested platform is not in platforms.yaml."""

    def __init__(self, name: str, available: list[str]) -> None:
        listing = ", ".join(available)
        self.message_en = f"Unknown platform '{name}'. Available platforms: {listing}"
        self.message_de = f"Unbekannte Plattform '{name}'. Verfügbare Plattformen: {listing}"
        super().__init__(self.message_en)

    def __str__(self) -> str:  # KeyError would otherwise wrap the message in quotes
        return self.message_en


class TargetsFileError(ValueError):
    """platforms.yaml is missing or malformed."""


@dataclass(frozen=True)
class Target:
    """Loudness target of one platform."""

    key: str
    name: str
    lufs: float
    true_peak: float
    source_url: str
    checked_on: dt.date
    verified: bool = False
    lufs_tolerance: float | None = None
    true_peak_if_louder: float | None = None
    note: str = ""

    def true_peak_limit(self, integrated_lufs: float) -> float:
        """True peak limit for a file of this loudness (stricter for loud files, if the platform says so)."""
        if self.true_peak_if_louder is not None and self.louder_than_target(integrated_lufs):
            return self.true_peak_if_louder
        return self.true_peak

    def louder_than_target(self, integrated_lufs: float) -> bool:
        return integrated_lufs > self.lufs + LOUDER_MARGIN


def default_targets_path() -> Path:
    """targets/platforms.yaml in a source checkout, else the copy shipped inside the package."""
    repo_copy = Path(__file__).resolve().parents[2] / "targets" / "platforms.yaml"
    if repo_copy.is_file():
        return repo_copy
    return Path(__file__).resolve().parent / "data" / "platforms.yaml"


def _normalize_key(name: str) -> str:
    return name.strip().lower().replace("-", "_").replace(" ", "_")


@cache
def load_targets(path: Path | None = None) -> dict[str, Target]:
    """Read all targets, keyed by platform key (e.g. ``"spotify"``, ``"apple_podcasts"``)."""
    path = Path(path) if path else default_targets_path()
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise TargetsFileError(f"Platform target file not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise TargetsFileError(f"{path} is not valid YAML: {exc}") from exc
    if not isinstance(data, dict) or not data:
        raise TargetsFileError(f"{path} contains no platforms.")

    targets: dict[str, Target] = {}
    for key, entry in data.items():
        if not isinstance(entry, dict):
            raise TargetsFileError(f"Platform '{key}' in {path} is not a mapping.")
        missing = [f for f in REQUIRED_FIELDS if f not in entry]
        if missing:
            raise TargetsFileError(f"Platform '{key}' in {path} is missing: {', '.join(missing)}")
        checked_on = entry["checked_on"]
        if isinstance(checked_on, str):
            checked_on = dt.date.fromisoformat(checked_on)
        tolerance = entry.get("lufs_tolerance")
        tp_if_louder = entry.get("true_peak_if_louder")
        targets[_normalize_key(key)] = Target(
            key=_normalize_key(key),
            name=str(entry["name"]),
            lufs=float(entry["lufs"]),
            true_peak=float(entry["true_peak"]),
            source_url=str(entry["source_url"]),
            checked_on=checked_on,
            verified=bool(entry.get("verified", False)),
            lufs_tolerance=float(tolerance) if tolerance is not None else None,
            true_peak_if_louder=float(tp_if_louder) if tp_if_louder is not None else None,
            note=str(entry.get("note", "")).strip(),
        )
    return targets


def available_platforms(path: Path | None = None) -> list[str]:
    """Platform keys, in file order."""
    return list(load_targets(path))


def get_target(name: str, path: Path | None = None) -> Target:
    """Target for a platform. Accepts the key ("apple_podcasts") or display name ("Apple Podcasts")."""
    targets = load_targets(path)
    key = _normalize_key(name)
    if key in targets:
        return targets[key]
    for target in targets.values():
        if _normalize_key(target.name) == key:
            return target
    raise UnknownPlatformError(name, list(targets))
