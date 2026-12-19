"""yaml-test-suite verdicts: isityaml.check_yaml vs ozzyyaml.load_all_value.

Valid cases must succeed; invalid cases must fail. Counts are the suite gates
(255 valid with test.event, 78 with an error marker). Core vs YAML 1.1
resolution differences affect canonical *rendering*, not these verdicts.
"""

from __future__ import annotations

import unittest
from pathlib import Path

import ozzyyaml
from ozzyyaml import OzzyYamlError

from isityaml.yaml_check import STATE_POST_NO, STATE_POST_YES, check_yaml

SUITE_ROOT = Path(__file__).resolve().parents[1] / "vendor" / "yaml-test-suite"


def _case_dirs(root: Path) -> list[Path]:
    return sorted(d for d in root.iterdir() if d.is_dir() and (d / "in.yaml").is_file())


def valid_suite_dirs(root: Path) -> list[Path]:
    return [
        d
        for d in _case_dirs(root)
        if (d / "test.event").is_file() and not (d / "error").exists()
    ]


def invalid_suite_dirs(root: Path) -> list[Path]:
    return [d for d in _case_dirs(root) if (d / "error").exists()]


def ozzy_accepts(text: str) -> bool:
    try:
        ozzyyaml.load_all_value(text)
        return True
    except OzzyYamlError:
        return False


class TestVerdictParity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (SUITE_ROOT / "229Q").is_dir():
            raise unittest.SkipTest(
                "yaml-test-suite submodule missing; run `git submodule update --init`"
            )

    def test_valid_cases_match_ozzyyaml(self):
        cases = valid_suite_dirs(SUITE_ROOT)
        self.assertEqual(len(cases), 255, f"expected 255 valid cases, got {len(cases)}")
        failures = []
        for case in cases:
            text = (case / "in.yaml").read_text(encoding="utf-8")
            app_ok = check_yaml(text).yamlstate == STATE_POST_YES
            ozzy_ok = ozzy_accepts(text)
            if app_ok != ozzy_ok or not app_ok:
                failures.append(
                    f"{case.name}: app_ok={app_ok} ozzy_ok={ozzy_ok} "
                    f"err={check_yaml(text).yamlerror!r}"
                )
        self.assertFalse(failures, "valid verdict mismatches:\n" + "\n".join(failures[:40]))

    def test_invalid_cases_match_ozzyyaml(self):
        cases = invalid_suite_dirs(SUITE_ROOT)
        self.assertEqual(len(cases), 78, f"expected 78 invalid cases, got {len(cases)}")
        failures = []
        for case in cases:
            text = (case / "in.yaml").read_text(encoding="utf-8")
            app_ok = check_yaml(text).yamlstate == STATE_POST_YES
            ozzy_ok = ozzy_accepts(text)
            if app_ok != ozzy_ok or app_ok:
                failures.append(
                    f"{case.name}: app_ok={app_ok} ozzy_ok={ozzy_ok}"
                )
        self.assertFalse(
            failures, "invalid verdict mismatches:\n" + "\n".join(failures[:40])
        )


if __name__ == "__main__":
    unittest.main()
