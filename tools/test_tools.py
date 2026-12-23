"""Unit tests for tools/ci-matrix.py and tools/check-jar.py."""

import importlib.util
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parent


def load_module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


ci_matrix = load_module("ci_matrix", "ci-matrix.py")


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


if __name__ == "__main__":
    unittest.main()
