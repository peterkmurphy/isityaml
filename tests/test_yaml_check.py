"""Tests for isityaml.yaml_check, including Unicode anchors/aliases."""

from __future__ import annotations

import unittest

from isityaml.yaml_check import (
    COMMENTSTR,
    MAX_YAML_INPUT_BYTES,
    STATE_GET,
    STATE_POST_NO,
    STATE_POST_YES,
    check_yaml,
    empty_check_result,
)


class TestEmptyAndBasics(unittest.TestCase):
    def test_empty_check_result(self):
        result = empty_check_result()
        self.assertEqual(result.yamlstate, STATE_GET)
        self.assertEqual(result.yamlcanon, "")
        self.assertEqual(result.as_context()["yamlstate"], STATE_GET)

    def test_simple_mapping_succeeds(self):
        result = check_yaml("foo: bar")
        self.assertEqual(result.yamlstate, STATE_POST_YES)
        self.assertIn("foo", result.yamlcanon)
        self.assertIn("bar", result.yamlcanon)
        self.assertEqual(result.yamlerror, "")

    def test_empty_stream_uses_comment_placeholder(self):
        result = check_yaml("")
        self.assertEqual(result.yamlstate, STATE_POST_YES)
        self.assertEqual(result.yamlcanon, COMMENTSTR)

    def test_invalid_yaml_fails(self):
        text = "a: [1, 2"
        result = check_yaml(text)
        self.assertEqual(result.yamlstate, STATE_POST_NO)
        self.assertTrue(result.yamlerror)
        self.assertEqual(result.yamloriginal, text)

    def test_none_input_fails(self):
        result = check_yaml(None)
        self.assertEqual(result.yamlstate, STATE_POST_NO)
        self.assertEqual(result.yamloriginal, "")


class TestUnicodeAnchorsAndAliases(unittest.TestCase):
    """ozzyyaml accepts Unicode anchor/alias names."""

    UNICODE_SAMPLES = (
        ("latin-1", "x: &über y\nz: *über\n"),
        ("greek", "x: &α y\nz: *α\n"),
        ("cjk", 'items:\n  - &汉 "bittersweet"\n  - *汉\n'),
        ("cafe", "label: &café value\nother: *café\n"),
    )

    def test_check_yaml_accepts_unicode_anchors(self):
        for name, sample in self.UNICODE_SAMPLES:
            with self.subTest(sample=name):
                result = check_yaml(sample)
                self.assertEqual(
                    result.yamlstate,
                    STATE_POST_YES,
                    msg=f"{name}: {result.yamlerror!r}",
                )
                self.assertTrue(result.yamlcanon)
                self.assertEqual(result.yamlerror, "")

    def test_ascii_anchors_still_work(self):
        sample = "x: &anchor y\nz: *anchor\n"
        result = check_yaml(sample)
        self.assertEqual(result.yamlstate, STATE_POST_YES)


class TestCoreSchemaDivergences(unittest.TestCase):
    """Core vs YAML 1.1 resolution differences are expected, not failures."""

    def test_yes_stays_string(self):
        result = check_yaml("yes\n")
        self.assertEqual(result.yamlstate, STATE_POST_YES)
        self.assertIn('!!str "yes"', result.yamlcanon)
        self.assertNotIn("!!bool", result.yamlcanon)

    def test_timestamp_stays_string(self):
        result = check_yaml("2020-01-01\n")
        self.assertEqual(result.yamlstate, STATE_POST_YES)
        self.assertIn('!!str "2020-01-01"', result.yamlcanon)
        self.assertNotIn("!!timestamp", result.yamlcanon)

    def test_hex_int_renders_as_decimal(self):
        result = check_yaml("0x17\n")
        self.assertEqual(result.yamlstate, STATE_POST_YES)
        self.assertIn('!!int "23"', result.yamlcanon)


class TestDoSGuards(unittest.TestCase):
    def test_deep_nesting_returns_failure_not_exception(self):
        text = "[" * 100_000 + "]" * 100_000
        result = check_yaml(text)
        self.assertEqual(result.yamlstate, STATE_POST_NO)
        self.assertTrue(result.yamlerror)

    def test_oversized_input_rejected(self):
        text = "a: " + ("x" * (MAX_YAML_INPUT_BYTES + 10))
        result = check_yaml(text)
        self.assertEqual(result.yamlstate, STATE_POST_NO)
        self.assertIn("exceeds", result.yamlerror)


if __name__ == "__main__":
    unittest.main()
