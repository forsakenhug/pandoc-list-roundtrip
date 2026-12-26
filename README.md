# Pandoc List Roundtrip

Keep nested ordered lists that start above or below 1 from silently turning
into plain text when Pandoc-generated Markdown is rendered to HTML.
For example, a numbered subsection that resumes at **c.** stays a list at **c.**

Pandoc 3.15 reproduces this behavior ([issue #12298](https://github.com/jgm/pandoc/issues/12298)).
This standalone Lua filter writes only affected list subtrees as inline HTML
blocks. Other lists and the surrounding Markdown are not converted to raw HTML.

## Use

Requires Pandoc. No other runtime dependencies.

```sh
pandoc in.docx -t markdown --lua-filter=preserve-lists.lua -o out.md
pandoc -f markdown-markdown_in_html_blocks out.md -t html5 -o out.html
```

Disabling Markdown parsing inside HTML blocks keeps literal punctuation inside
those lists from being interpreted as emphasis. Raw HTML must be enabled.
This is for Markdown used as an intermediate on the way to HTML, not a way to
preserve native Markdown list nodes. Do not use it for writers that strip
raw HTML, for Markdown-only publishing restrictions, or when later Pandoc
filters must still edit every list item in the document AST. For direct HTML
delivery, converting straight from the source to HTML avoids this roundtrip.

## Verify

Run `python -B -m unittest -v`. The integration tests use Pandoc on PATH or
the `PANDOC` environment variable. They cover the original failure on 3.15,
a generated DOCX, deep nesting, plain Markdown outside the list, literal text,
and unchanged output for a non-Markdown writer.
