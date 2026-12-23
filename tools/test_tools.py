"""Unit tests for tools/ci-matrix.py and tools/check-jar.py."""

import importlib.util
import json
import re
import tempfile
import unittest
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


ci_matrix = load_module("ci_matrix", "ci-matrix.py")
check_jar = load_module("check_jar", "check-jar.py")


def fake_class(java_version: int) -> bytes:
    return b"\xca\xfe\xba\xbe\x00\x00" + (java_version + 44).to_bytes(2, "big")


def write_jar(directory: Path, name: str, entries: dict[str, bytes | str]) -> Path:
    path = directory / name
    with zipfile.ZipFile(path, "w") as jar:
        for entry, data in entries.items():
            jar.writestr(entry, data.encode("utf-8") if isinstance(data, str) else data)
    return path


class CiMatrixTest(unittest.TestCase):
    def test_empty_tag_selects_all_nodes(self):
        data = ci_matrix.outputs("")
        self.assertEqual(("", False, ""), (data["mod_version"], data["scoped"], data["scope_label"]))
        self.assertEqual(len(ci_matrix.MODERN_SPECS), len(data["modern"]))
        self.assertEqual(len(ci_matrix.LEGACY_SPECS), len(data["legacy"]))

    def test_full_tag_sets_mod_version_and_selects_all_nodes(self):
        data = ci_matrix.outputs("v2.0.1")
        self.assertEqual(("2.0.1", False, ""), (data["mod_version"], data["scoped"], data["scope_label"]))
        self.assertEqual(len(ci_matrix.MODERN_SPECS) + len(ci_matrix.LEGACY_SPECS), len(data["uploads"]))

    def test_scoped_modern_tag_skips_legacy_and_other_modern_nodes(self):
        data = ci_matrix.outputs("v2.0.1+mc26.4")
        self.assertEqual(("2.0.1", True, "26.4", 2), (data["mod_version"], data["scoped"], data["scope_label"], data["jars"]))
        self.assertEqual(["26.4.1"], [row["mc"] for row in data["modern"]])
        self.assertEqual([], data["legacy"])
        self.assertEqual("26.4\n26.4.1", data["uploads"][0]["game_versions"])

    def test_scoped_legacy_tag_skips_modern(self):
        data = ci_matrix.outputs("v2.0.1+mc1.8.9")
        self.assertEqual(("2.0.1", True, "1.8.9", 1), (data["mod_version"], data["scoped"], data["scope_label"], data["jars"]))
        self.assertEqual([], data["modern"])
        self.assertEqual(["1.8.9"], [row["mc"] for row in data["legacy"]])

    def test_invalid_tags_fail(self):
        for bad in ("2.0.1", "v2.0.1+foo", "v2.0.1+mc", "v2.0.1+mc26.4+26.4", "v2.0.1+mc99.9"):
            with self.subTest(tag=bad), self.assertRaises(ValueError):
                ci_matrix.outputs(bad)

    def test_specs_match_gradle_settings(self):
        modern_settings = (ROOT / "modern" / "settings.gradle").read_text(encoding="utf-8")
        nodes = re.findall(r"'([^']+)'", re.search(r"^\s+versions (.*?)\n\s+vcsVersion", modern_settings, re.M | re.S).group(1))
        self.assertEqual(nodes, [spec["node"] for spec in ci_matrix.MODERN_SPECS])
        forge_nodes = re.findall(r"'([^']+)'", re.search(r"branch\('forge'\)\s*\{\s*versions (.*?)\}", modern_settings, re.S).group(1))
        self.assertEqual(forge_nodes, [spec["node"] for spec in ci_matrix.MODERN_SPECS if "forge" in spec["loaders"]])
        neoforge_nodes = re.findall(r"'([^']+)'", re.search(r"branch\('neoforge'\)\s*\{\s*versions (.*?)\}", modern_settings, re.S).group(1))
        self.assertEqual(neoforge_nodes, [spec["node"] for spec in ci_matrix.MODERN_SPECS if "neoforge" in spec["loaders"]])
        legacy_settings = (ROOT / "legacy" / "settings.gradle.kts").read_text(encoding="utf-8")
        legacy_nodes = re.findall(r'"([^"]+)"', re.search(r"listOf\((.*?)\)", legacy_settings).group(1))
        self.assertEqual(legacy_nodes, [spec["node"] for spec in ci_matrix.LEGACY_SPECS])


class CheckJarTest(unittest.TestCase):
    def test_legacy_forge_jar_without_mixins_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            jar = write_jar(
                Path(tmp),
                "windowstitlebardelete-forge-2.0.1+1.8.9.jar",
                {
                    "LICENSE": "Apache",
                    "META-INF/MANIFEST.MF": "Manifest-Version: 1.0\n",
                    "assets/windowstitlebardelete/icon.png": b"\x89PNG",
                    "mcmod.info": json.dumps([{"mcversion": "1.8.9", "version": "2.0.1+1.8.9", "logoFile": "assets/windowstitlebardelete/icon.png"}]),
                    "wvv/windowstitlebardelete/legacy/LegacyMod.class": fake_class(8),
                },
            )
            self.assertEqual([], check_jar.examine_jar(jar))

    def test_neoforge_26_4_rejects_wrong_toml_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            jar = write_jar(
                Path(tmp),
                "windowstitlebardelete-neoforge-2.0.1+26.4.1.jar",
                {
                    "LICENSE": "Apache",
                    "META-INF/MANIFEST.MF": "Manifest-Version: 1.0\n",
                    "assets/windowstitlebardelete/icon.png": b"\x89PNG",
                    "windowstitlebardelete.mixins.json": json.dumps({"compatibilityLevel": "JAVA_25", "client": ["WindowMixin"]}),
                    "wvv/windowstitlebardelete/modern/mixin/WindowMixin.class": fake_class(25),
                    "META-INF/mods.toml": '[[mods]]\nversion = "2.0.1+26.4.1"\nlogoFile = "assets/windowstitlebardelete/icon.png"\n',
                },
            )
            self.assertEqual(["missing META-INF/neoforge.mods.toml"], check_jar.examine_jar(jar))

    def test_unknown_minecraft_version_reports_error_instead_of_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            jar = write_jar(
                Path(tmp),
                "windowstitlebardelete-fabric-2.0.1+99.9.jar",
                {"LICENSE": "Apache", "META-INF/MANIFEST.MF": "Manifest-Version: 1.0\n"},
            )
            problems = check_jar.examine_jar(jar)
            self.assertTrue(any("no modern node matches" in problem for problem in problems))


if __name__ == "__main__":
    unittest.main()
