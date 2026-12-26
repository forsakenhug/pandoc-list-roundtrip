import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

PANDOC = os.environ.get("PANDOC") or shutil.which("pandoc")
FILTER = Path(__file__).with_name("preserve-lists.lua")


def convert(data, source, target, *args):
    return subprocess.run(
        [PANDOC, "-f", source, "-t", target, *args], input=data,
        text=True, encoding="utf-8", capture_output=True, check=True,
    ).stdout


def numbering(html):
    def visit(value, parent=()):
        if isinstance(value, dict):
            if value.get("t") in {"OrderedList", "BulletList"}:
                attrs, items = (
                    value["c"] if value["t"] == "OrderedList" else (None, value["c"])
                )
                yield parent, attrs, len(items)
                for index, item in enumerate(items, 1):
                    yield from visit(item, (*parent, index))
            elif "c" in value:
                yield from visit(value["c"], parent)
        elif isinstance(value, list):
            for entry in value:
                yield from visit(entry, parent)

    return list(visit(json.loads(convert(html, "html", "json"))["blocks"]))


@unittest.skipUnless(PANDOC, "set PANDOC or put Pandoc on PATH")
class Roundtrip(unittest.TestCase):
    def markdown(self, html):
        return convert(html, "html", "markdown", "--lua-filter", str(FILTER))

    def roundtrip(self, html, reader="markdown-markdown_in_html_blocks"):
        md = self.markdown(html)
        result = convert(md, reader, "html5")
        self.assertEqual(numbering(html), numbering(result))
        return md, result

    def test_regression_and_workaround(self):
        html = ("<ol><li>Arrival<ol type='a'><li>Setup</li></ol></li>"
                "<li>Budget<ol type='a' start='3'><li>Review</li></ol></li></ol>")
        plain = convert(html, "html", "markdown")
        self.assertNotEqual(numbering(html), numbering(convert(plain, "markdown", "html")))
        md, result = self.roundtrip(html)
        self.assertIn('<ol start="3" type="a">', md)
        self.assertIn("Review", result)
        self.roundtrip(html, "markdown")

    def test_mixed_deep_parentage(self):
        html = ("<ul><li>Outer<ol><li>Normal<ul><li>Nearest"
                "<ol start='7'><li>Seven</li><li>Eight</li></ol>"
                "</li></ul></li></ol></li></ul>")
        self.roundtrip(html)

    def test_not_triggered_for_a_top_level_offset_or_normal_child(self):
        html = "<ol start='4'><li>Fourth<ol><li>First</li></ol></li></ol>"
        self.assertEqual(self.markdown(html), convert(html, "html", "markdown"))

    def test_surrounding_markdown_and_literal_text(self):
        html = ("<p>Before <em>the list</em>.</p><ul><li>Check "
                "<ol start='5'><li>*literal* and café</li></ol>"
                "</li></ul><p>After.</p>")
        md, result = self.roundtrip(html)
        self.assertIn("Before *the list*.", md)
        self.assertIn("After.", md)
        self.assertIn("*literal* and café", result)
        self.assertNotIn("<em>literal</em>", result)

    def test_docx_pipeline(self):
        html = "<ol><li>Section<ol type='a' start='3'><li>Review</li></ol></li></ol>"
        with tempfile.TemporaryDirectory() as work:
            docx = Path(work) / "draft.docx"
            convert(html, "html", "docx", "-o", str(docx))
            expected = convert("", "docx", "html", str(docx))
            plain = convert("", "docx", "markdown", str(docx))
            self.assertNotEqual(numbering(expected), numbering(convert(plain, "markdown", "html")))
            md = convert("", "docx", "markdown", "--lua-filter", str(FILTER), str(docx))
            result = convert(md, "markdown-markdown_in_html_blocks", "html")
        self.assertEqual(numbering(expected), numbering(result))

    def test_other_format_is_not_changed(self):
        html = "<ul><li>Check<ol start='5'><li>Five</li></ol></li></ul>"
        self.assertEqual(
            convert(html, "html", "gfm", "--lua-filter", str(FILTER)),
            convert(html, "html", "gfm"),
        )


if __name__ == "__main__":
    unittest.main()
