"""Emit CI matrix outputs for .github/workflows/ci.yml.

Supports full release tags (`v2.0.1`) and scoped compatibility tags (`v2.0.1+mc26.4`).
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TAG_PATTERN = re.compile(r"^v(?P<version>[0-9A-Za-z._-]+)(?:\+mc(?P<nodes>[0-9A-Za-z._-]+(?:\+[0-9A-Za-z._-]+)*))?$")

MODERN_SPECS: tuple[dict[str, object], ...] = (
    {"node": "1.16.5", "loaders": ["fabric", "forge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.16.5"},
    {"node": "1.17.1", "loaders": ["fabric", "forge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.17.1"},
    {"node": "1.18.2", "loaders": ["fabric", "forge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.18.2"},
    {"node": "1.19.2", "loaders": ["fabric", "forge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.19\n1.19.1\n1.19.2"},
    {"node": "1.19.4", "loaders": ["fabric", "forge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.19.4"},
    {"node": "1.20.1", "loaders": ["fabric", "forge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.20\n1.20.1"},
    {"node": "1.20.4", "loaders": ["fabric", "forge", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.20.3\n1.20.4"},
    {"node": "1.20.6", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.20.5\n1.20.6"},
    {"node": "1.21.1", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.21\n1.21.1"},
    {"node": "1.21.3", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.21.2\n1.21.3"},
    {"node": "1.21.4", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.21.4"},
    {"node": "1.21.5", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.21.5"},
    {"node": "1.21.8", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.21.6\n1.21.7\n1.21.8"},
    {"node": "1.21.10", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.21.9\n1.21.10"},
    {"node": "1.21.11", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric\nquilt", "game_versions": "1.21.11"},
    {"node": "26.1", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric", "game_versions": "26.1\n26.1.1\n26.1.2"},
    {"node": "26.2", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric", "game_versions": "26.2"},
    {"node": "26.3", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric", "game_versions": "26.3"},
    {"node": "26.4", "loaders": ["fabric", "neoforge"], "fabric_loaders": "fabric", "game_versions": "26.4\n26.4.1"},
)

LEGACY_SPECS: tuple[dict[str, object], ...] = (
    {"node": "1.8.9", "mc": "1.8.9", "loaders": ["forge"], "game_versions": "1.8.9"},
    {"node": "1.12.2", "mc": "1.12.2", "loaders": ["forge"], "game_versions": "1.12.2"},
)


def read_properties(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if sep:
            values[key.strip()] = value.strip()
    return values


def modern_targets() -> list[dict[str, object]]:
    rows = []
    for spec in MODERN_SPECS:
        props = read_properties(ROOT / "modern" / "versions" / str(spec["node"]) / "gradle.properties")
        rows.append(
            {
                "node": spec["node"],
                "mc": props["minecraft_version"],
                "java": int(props["java_version"]),
                "loaders": spec["loaders"],
                "fabric_loaders": spec["fabric_loaders"],
                "game_versions": spec["game_versions"],
            }
        )
    return rows


def parse_tag(tag: str) -> tuple[str, tuple[str, ...]]:
    if not tag:
        return "", ()
    match = TAG_PATTERN.fullmatch(tag)
    if not match:
        raise ValueError(f"unsupported release tag {tag!r}; expected vX.Y.Z or vX.Y.Z+mc<node>[+<node>...]")
    raw_nodes = match["nodes"]
    if not raw_nodes:
        return match["version"], ()
    names = tuple(raw_nodes.split("+"))
    if len(set(names)) != len(names):
        raise ValueError(f"duplicate node in release tag {tag!r}")
    return match["version"], names


def outputs(tag: str = "") -> dict[str, object]:
    mod_version, wanted = parse_tag(tag)
    all_modern = modern_targets()
    all_legacy = [dict(spec) for spec in LEGACY_SPECS]
    known = {str(row["node"]) for row in all_modern} | {str(row["node"]) for row in all_legacy}
    unknown = [name for name in wanted if name not in known]
    if unknown:
        raise ValueError(f"unknown node(s) in release tag: {' '.join(unknown)}")
    wanted_set = set(wanted)
    modern = [row for row in all_modern if not wanted_set or str(row["node"]) in wanted_set]
    legacy = [row for row in all_legacy if not wanted_set or str(row["node"]) in wanted_set]
    uploads = [*modern, *legacy]
    jars = sum(len(row["loaders"]) for row in uploads)
    scoped = bool(wanted)
    selected_names = [str(row["node"]) for row in [*legacy, *modern]]
    return {
        "modern": modern,
        "legacy": legacy,
        "uploads": uploads,
        "jars": jars,
        "mod_version": mod_version,
        "scoped": scoped,
        "scope_label": ", ".join(selected_names) if scoped else "",
    }


def format_output(value: object) -> str:
    return value if isinstance(value, str) else json.dumps(value, separators=(",", ":"))


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", default="", help="release tag (e.g. v2.0.1 or v2.0.1+mc26.4)")
    try:
        data = outputs(parser.parse_args(arguments).tag)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for name, value in data.items():
        print(f"{name}={format_output(value)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
