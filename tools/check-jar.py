"""Static release jar validation for Windows Titlebar Delete."""

import argparse
import json
import re
import sys
import tomllib
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASS_VERSION_OFFSET = 44
JAR_NAME = re.compile(r"^windowstitlebardelete-(?P<loader>fabric|forge|neoforge)-(?P<version>[^+]+)\+(?P<mc>.+)\.jar$")
LEGACY_MC = {"1.8.9", "1.12.2"}
MOD_ID = "windowstitlebardelete"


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


def modern_node_for_mc(mc: str) -> tuple[str, dict[str, str]]:
    for path in sorted((ROOT / "modern" / "versions").glob("*/gradle.properties")):
        props = read_properties(path)
        if props.get("minecraft_version") == mc:
            return path.parent.name, props
    raise ValueError(f"no modern node matches Minecraft version {mc}")


def check_mixin_config(jar: zipfile.ZipFile, names: frozenset[str], config: str, package: str, java_version: int) -> list[str]:
    problems = []
    if config not in names:
        return [f"missing {config}"]
    content = json.loads(jar.read(config).decode("utf-8"))
    classes = sorted(
        name[len(package) :].removesuffix(".class")
        for name in names
        if name.startswith(package) and name.endswith(".class") and "/" not in name[len(package) :] and "$" not in name
    )
    if sorted(content.get("client", [])) != classes:
        problems.append(f"{config} client list does not match mixin classes in jar")
    wanted_level = f"JAVA_{java_version}"
    if content.get("compatibilityLevel") != wanted_level:
        problems.append(f"{config} compatibilityLevel is {content.get('compatibilityLevel')}, expected {wanted_level}")
    return problems


def version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def examine_jar(path: Path) -> list[str]:
    match = JAR_NAME.fullmatch(path.name)
    if not match:
        return [f"unexpected jar name: {path.name}"]
    loader, mod_version, mc = match["loader"], match["version"], match["mc"]
    expected_version = f"{mod_version}+{mc}"
    legacy = mc in LEGACY_MC
    problems: list[str] = []
    try:
        jar = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile):
        return ["cannot read jar"]

    with jar:
        try:
            names = frozenset(jar.namelist())
            files = sorted(name for name in names if not name.endswith("/"))

            for required in ("LICENSE", "META-INF/MANIFEST.MF"):
                if required not in names:
                    problems.append(f"missing {required}")

            for name in files:
                if b"harness" in jar.read(name).lower():
                    problems.append(f"{name} references the test harness")
                    break

            if legacy:
                if loader != "forge":
                    problems.append(f"legacy jar for {mc} must use forge loader, not {loader}")
                java_version = 8
                if "mcmod.info" not in names:
                    problems.append("missing mcmod.info")
                else:
                    info = json.loads(jar.read("mcmod.info").decode("utf-8"))[0]
                    if info.get("mcversion") != mc:
                        problems.append(f"mcmod.info mcversion is {info.get('mcversion')}, expected {mc}")
                    if info.get("version") != expected_version:
                        problems.append(f"mcmod.info version is {info.get('version')}, expected {expected_version}")
                    icon = info.get("logoFile")
                    if not icon or icon not in names:
                        problems.append(f"mcmod.info logoFile {icon!r} is missing from jar")
            else:
                _, props = modern_node_for_mc(mc)
                build_props = read_properties(ROOT / "modern" / "gradle.properties")
                java_version = int(props["java_version"])
                problems.extend(check_mixin_config(jar, names, f"{MOD_ID}.mixins.json", f"wvv/{MOD_ID}/modern/mixin/", java_version))
                if loader == "fabric":
                    if "fabric.mod.json" not in names:
                        problems.append("missing fabric.mod.json")
                    else:
                        mod = json.loads(jar.read("fabric.mod.json").decode("utf-8"))
                        if mod.get("version") != expected_version:
                            problems.append(f"fabric.mod.json version is {mod.get('version')}, expected {expected_version}")
                        depends = mod.get("depends", {})
                        if depends.get("minecraft") != props["minecraft_range_fabric"]:
                            problems.append(f"fabric.mod.json minecraft range is {depends.get('minecraft')}, expected {props['minecraft_range_fabric']}")
                        wanted_loader = f">={build_props['fabric_loader_min']}"
                        if depends.get("fabricloader") != wanted_loader:
                            problems.append(f"fabric.mod.json fabricloader range is {depends.get('fabricloader')}, expected {wanted_loader}")
                        icon = mod.get("icon")
                        if not icon or icon not in names:
                            problems.append(f"fabric.mod.json icon {icon!r} is missing from jar")
                else:
                    meta_file = "META-INF/neoforge.mods.toml" if loader == "neoforge" and version_key(mc) >= (1, 20, 5) else "META-INF/mods.toml"
                    if meta_file not in names:
                        problems.append(f"missing {meta_file}")
                    else:
                        mods = tomllib.loads(jar.read(meta_file).decode("utf-8"))
                        mod_entry = mods["mods"][0]
                        if mod_entry.get("version") != expected_version:
                            problems.append(f"{meta_file} version is {mod_entry.get('version')}, expected {expected_version}")
                        icon = mod_entry.get("iconFile", mod_entry.get("logoFile"))
                        if not icon or icon not in names:
                            problems.append(f"{meta_file} icon {icon!r} is missing from jar")
                        ranges = {dep["modId"]: dep["versionRange"] for group in mods.get("dependencies", {}).values() for dep in group}
                        wanted_mc = props[f"minecraft_range_{loader}"]
                        if ranges.get("minecraft") != wanted_mc:
                            problems.append(f"{meta_file} minecraft range is {ranges.get('minecraft')}, expected {wanted_mc}")
                        wanted_loader_range = props[f"{loader}_range"]
                        if ranges.get(loader) != wanted_loader_range:
                            problems.append(f"{meta_file} {loader} range is {ranges.get(loader)}, expected {wanted_loader_range}")

            wanted_major = java_version + CLASS_VERSION_OFFSET
            for name in files:
                if name.startswith("wvv/") and name.endswith(".class"):
                    with jar.open(name) as stream:
                        major = int.from_bytes(stream.read(8)[6:8], "big")
                    if major != wanted_major:
                        problems.append(f"{name} has class version {major}, expected {wanted_major}")
                        break
        except (IndexError, KeyError, ValueError) as error:
            problems.append(f"failed to validate jar metadata: {error}")

    return problems


def jar_files(paths: list[Path]) -> list[Path]:
    found: list[Path] = []
    for path in paths:
        items = sorted(path.glob("*.jar")) if path.is_dir() else [path]
        if not items:
            raise ValueError(f"no jars in {path}")
        found.extend(items)
    return found


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jars", nargs="+", type=Path, help="release jars or directories containing release jars")
    try:
        files = jar_files(parser.parse_args(arguments).jars)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    failed = False
    for file in files:
        problems = examine_jar(file)
        if problems:
            failed = True
            for problem in problems:
                print(f"{file.as_posix()}: error: {problem}")
        else:
            print(f"{file.as_posix()}: ok")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
