"""Read-only discovery of the logged-in user's LibreOffice primary profile.

This probe never starts LibreOffice, changes preferences, removes lock files,
or attaches to a UNO listener. It is a safe prerequisite for primary-profile
session ownership work.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
from urllib.parse import unquote, urlparse


_OFFICE_EXECUTABLES = {"soffice", "soffice.bin", "oosplash"}


@dataclass(frozen=True)
class PrimaryProfileProbe:
    status: str
    profile_root_present: bool
    user_profile_present: bool
    registry_present: bool
    lock_file_present: bool
    matching_process_present: bool

    @property
    def available(self) -> bool:
        return self.status == "available"


def default_primary_profile_root(
    *, home: str | Path | None = None, xdg_config_home: str | Path | None = None
) -> Path:
    """Return LibreOffice's standard per-user profile root without creating it."""
    home_path = Path(home).expanduser() if home is not None else Path.home()
    configured = xdg_config_home
    if configured is None:
        configured = os.environ.get("XDG_CONFIG_HOME")
    config_home = (
        Path(configured).expanduser()
        if configured
        else home_path / ".config"
    )
    return config_home / "libreoffice" / "4"


def _profile_from_argument(argument: str) -> Path | None:
    prefix = "-env:UserInstallation="
    if not argument.startswith(prefix):
        return None
    raw = argument[len(prefix):]
    parsed = urlparse(raw)
    if parsed.scheme != "file" or parsed.netloc not in {"", "localhost"}:
        return None
    if not parsed.path:
        return None
    try:
        return Path(unquote(parsed.path)).resolve(strict=False)
    except (OSError, RuntimeError, ValueError):
        return None


def _office_process_matches(
    proc_root: Path, *, profile_root: Path, uid: int
) -> bool | None:
    """Detect this user's office process if it owns the default profile.

    Process IDs and command lines are intentionally not returned or logged.
    A process without an explicit UserInstallation argument is conservatively
    treated as a possible owner of the default profile.
    """
    try:
        entries = tuple(proc_root.iterdir())
    except OSError:
        return None

    expected = profile_root.resolve(strict=False)
    for entry in entries:
        if not re.fullmatch(r"[0-9]+", entry.name):
            continue
        try:
            if entry.stat().st_uid != uid:
                continue
            executable = os.readlink(entry / "exe").split("/")[-1]
            executable = executable.removesuffix(" (deleted)")
            if executable not in _OFFICE_EXECUTABLES:
                continue
            arguments = (entry / "cmdline").read_bytes().split(b"\0")
        except (OSError, PermissionError):
            continue

        decoded = tuple(
            item.decode("utf-8", errors="replace")
            for item in arguments if item
        )
        explicit_profiles = tuple(
            candidate
            for item in decoded
            if (candidate := _profile_from_argument(item)) is not None
        )
        if explicit_profiles:
            if any(candidate == expected for candidate in explicit_profiles):
                return True
            continue
        return True
    return False


def probe_primary_profile(
    profile_root: str | Path | None = None,
    *,
    proc_root: str | Path = "/proc",
    uid: int | None = None,
) -> PrimaryProfileProbe:
    """Inspect primary-profile readiness without mutating profile or processes."""
    root = (
        Path(profile_root).expanduser()
        if profile_root is not None
        else default_primary_profile_root()
    )
    user_dir = root / "user"
    registry = user_dir / "registrymodifications.xcu"
    lock_file = user_dir / ".lock"

    try:
        if root.is_symlink() or user_dir.is_symlink():
            return PrimaryProfileProbe(
                "unsafe", root.exists(), user_dir.exists(),
                registry.is_file(), lock_file.exists(), False,
            )
        root_present = root.is_dir()
        user_present = user_dir.is_dir()
        registry_present = registry.is_file()
        lock_present = lock_file.exists() or lock_file.is_symlink()
        if registry.is_symlink() or lock_file.is_symlink():
            return PrimaryProfileProbe(
                "unsafe", root_present, user_present,
                registry_present, lock_present, False,
            )
        if lock_present:
            return PrimaryProfileProbe(
                "locked_or_stale", root_present, user_present,
                registry_present, True, False,
            )
        # Inspect processes even when the profile directory is absent. A
        # desktop LibreOffice process may be creating/claiming the default
        # profile concurrently; never bootstrap a second instance over it.
        owner_uid = os.getuid() if uid is None else uid
        process_present = _office_process_matches(
            Path(proc_root), profile_root=root, uid=owner_uid
        )
        if process_present is None:
            return PrimaryProfileProbe(
                "inspection_unavailable", root_present, user_present,
                registry_present, False, False,
            )
        if process_present:
            return PrimaryProfileProbe(
                "process_detected", root_present, user_present,
                registry_present, False, True,
            )
        if not root_present:
            return PrimaryProfileProbe(
                "not_found", False, False, False, False, False
            )
        if not user_present or not registry_present:
            return PrimaryProfileProbe(
                "not_initialized", root_present, user_present,
                registry_present, False, False,
            )
        return PrimaryProfileProbe(
            "available", root_present, user_present,
            registry_present, False, False,
        )
    except (OSError, RuntimeError, ValueError):
        return PrimaryProfileProbe(
            "inspection_unavailable", False, False, False, False, False
        )


__all__ = [
    "PrimaryProfileProbe",
    "default_primary_profile_root",
    "probe_primary_profile",
]
