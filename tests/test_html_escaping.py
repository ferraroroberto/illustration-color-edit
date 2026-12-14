"""Values from files and user input never reach the page as markup."""

from __future__ import annotations

import base64
import html
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import common  # noqa: E402

HOSTILE = '"><img src=x onerror=alert(1)>'
SVG = (
    b'<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)">'
    b"<script>alert(2)</script></svg>"
)


def _rendered(monkeypatch, svg: bytes) -> str:
    calls: list[str] = []
    monkeypatch.setattr(common.st, "markdown", lambda body, **kwargs: calls.append(body))
    common.render_inline_svg(svg)
    return calls[0]


def _image_payload(fragment: str) -> bytes:
    match = re.search(r'src="data:image/svg\+xml;base64,([^"]+)"', fragment)
    assert match, "the SVG is not shown as an image"
    return base64.b64decode(match.group(1))


def test_an_svg_is_shown_as_an_image_and_never_as_markup(monkeypatch) -> None:
    fragment = _rendered(monkeypatch, SVG)

    assert "<script" not in fragment
    assert "onload" not in fragment
    assert _image_payload(fragment) == SVG


def test_an_svg_without_a_namespace_gets_one_so_the_image_renders(monkeypatch) -> None:
    fragment = _rendered(monkeypatch, b'<svg viewBox="0 0 1 1"></svg>')

    assert _image_payload(fragment) == b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"></svg>'


def test_the_fragment_helpers_escape_their_values() -> None:
    for fragment in (
        common.color_swatch(HOSTILE),
        common.status_badge(HOSTILE),
        common.compact_status_counters(HOSTILE, {}),
    ):
        assert "<img" not in fragment


def test_escaped_text_reads_the_same_and_carries_no_markdown() -> None:
    value = "a_b *c* [d](e) `f` <g> $h$"
    escaped = common.escape_text(value)

    assert html.unescape(escaped) == value
    assert not set("_*[]`<>$") & set(escaped)
