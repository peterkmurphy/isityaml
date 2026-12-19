"""YAML composition helpers for Is it YAML? (no Django request types)."""

from __future__ import annotations

from dataclasses import dataclass

import ozzyyaml
from ozzyyaml import OzzyYamlError

STATE_GET = 0  # Used only for get requests / no check yet.
STATE_POST_YES = 1  # Successful parse (YAML composed).
STATE_POST_NO = 2  # Failed parse.
COMMENTSTR = (
    "# This is a comment. Your YAML stream is good, but contains no documents. "
)


@dataclass(frozen=True)
class YamlCheckResult:
    """Outcome of checking a YAML text blob."""

    yamlstate: int
    yamlcanon: str = ""
    yamlerror: str = ""
    yamloriginal: str = ""

    def as_context(self) -> dict[str, int | str]:
        """Return a dict suitable for Django template context."""
        return {
            "yamlstate": self.yamlstate,
            "yamlcanon": self.yamlcanon,
            "yamlerror": self.yamlerror,
            "yamloriginal": self.yamloriginal,
        }


def empty_check_result() -> YamlCheckResult:
    """Return the default GET / unused-checker result."""
    return YamlCheckResult(yamlstate=STATE_GET)


# Bound hostile / accidental megabyte-scale pastes before the parser allocates.
MAX_YAML_INPUT_BYTES = 1_000_000
MAX_YAML_OUTPUT_CHARS = 2_000_000


def check_yaml(text: str | None) -> YamlCheckResult:
    """Compose *text* as YAML and return canonical form or an error.

    Args:
        text: Raw YAML source (typically from a form field). ``None`` is
            treated as a failed check.

    Returns:
        ``YamlCheckResult`` with success (canonical YAML) or failure details.
    """
    if text is None:
        return YamlCheckResult(yamlstate=STATE_POST_NO, yamlerror="No YAML provided.", yamloriginal="")

    raw = text if isinstance(text, str) else str(text)
    if len(raw.encode("utf-8")) > MAX_YAML_INPUT_BYTES:
        return YamlCheckResult(
            yamlstate=STATE_POST_NO,
            yamlerror=f"YAML input exceeds {MAX_YAML_INPUT_BYTES} bytes.",
            yamloriginal=raw[:2000],
        )

    try:
        docs = ozzyyaml.load_all_value(raw)
        if not docs:
            yamlcanon = COMMENTSTR
        else:
            yamlcanon = "".join(
                ozzyyaml.dump_value(doc, style="canonical") for doc in docs
            )
        if len(yamlcanon) > MAX_YAML_OUTPUT_CHARS:
            return YamlCheckResult(
                yamlstate=STATE_POST_NO,
                yamlerror="Canonical YAML output is too large.",
                yamloriginal=raw[:2000],
            )
        return YamlCheckResult(yamlstate=STATE_POST_YES, yamlcanon=yamlcanon)
    except OzzyYamlError as e:
        return YamlCheckResult(
            yamlstate=STATE_POST_NO,
            yamlerror=str(e),
            yamloriginal=raw,
        )
    except (RecursionError, MemoryError):
        return YamlCheckResult(
            yamlstate=STATE_POST_NO,
            yamlerror="YAML is too deeply nested or too large to process.",
            yamloriginal=raw[:2000],
        )
