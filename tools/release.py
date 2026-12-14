#!/usr/bin/env python3
"""Version eintragen (wird vom Workflow "Release" aufgerufen).

Aufrufe:
  tools/release.py 0.7.0                  Version setzen
  tools/release.py --bump patch|minor|major   naechste Version aus manifest.json
  ... --print-version                     nur ausgeben, nichts schreiben

Wirkung: setzt "version" in custom_components/enhanced_sentinel/manifest.json und
benennt im CHANGELOG.md den Abschnitt "## Unreleased" in "## <Version>" um.
Ohne Eintraege unter "Unreleased" bricht das Skript ab.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "custom_components" / "enhanced_sentinel" / "manifest.json"
CHANGELOG = ROOT / "CHANGELOG.md"
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


def current_version() -> str:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]


def bump(version: str, kind: str) -> str:
    major, minor, patch = (int(x) for x in version.split("."))
    if kind == "major":
        return f"{major + 1}.0.0"
    if kind == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def set_manifest(version: str) -> None:
    text = MANIFEST.read_text(encoding="utf-8")
    new, n = re.subn(r'("version"\s*:\s*)"[^"]*"', rf'\1"{version}"', text, count=1)
    if n != 1:
        sys.exit("manifest.json: Feld version nicht gefunden")
    MANIFEST.write_text(new, encoding="utf-8")


def set_changelog(version: str) -> None:
    lines = CHANGELOG.read_text(encoding="utf-8").split("\n")
    if any(l.strip() == f"## {version}" for l in lines):
        sys.exit(f"CHANGELOG.md: Abschnitt {version} gibt es schon")
    idx = next((i for i, l in enumerate(lines) if l.strip().lower() == "## unreleased"), None)
    if idx is None:
        sys.exit("CHANGELOG.md: Abschnitt '## Unreleased' fehlt")
    end = next((i for i in range(idx + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    if not any(l.strip() for l in lines[idx + 1:end]):
        sys.exit("CHANGELOG.md: Unter 'Unreleased' stehen keine Aenderungen")
    lines[idx] = f"## {version}"
    CHANGELOG.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("version", nargs="?")
    p.add_argument("--bump", choices=["patch", "minor", "major"])
    p.add_argument("--print-version", action="store_true")
    a = p.parse_args()

    if a.version:
        version = a.version.lstrip("v")
    elif a.bump:
        version = bump(current_version(), a.bump)
    else:
        p.error("Version oder --bump angeben")
    if not SEMVER.match(version):
        sys.exit(f"Ungueltige Version: {version} (erwartet X.Y.Z)")

    if a.print_version:
        print(version)
        return
    set_manifest(version)
    set_changelog(version)
    print(version)


if __name__ == "__main__":
    main()
