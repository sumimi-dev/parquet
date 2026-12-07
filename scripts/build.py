#!/usr/bin/env python3
"""Build the site: the markdown in `content/` becomes the pages in `site/`.

The pages are plain HTML with one stylesheet — the same shape the Sumimi site
already uses, so the two can live under one domain and look like one place.

Nothing here needs installing: the standard library only.

    python3 scripts/build.py
"""

from __future__ import annotations

import html
import os
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
SITE = ROOT / "site"

# The site's own shell, copied from the Sumimi site so the two match.
STYLE = """<link rel="stylesheet" href="{root}assets/style.css">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Cg fill='%23f97316'%3E%3Cellipse cx='7.4' cy='13.2' rx='2.9' ry='3.9' transform='rotate(-20 7.4 13.2)'/%3E%3Cellipse cx='12.8' cy='8.8' rx='2.8' ry='3.9' transform='rotate(-7 12.8 8.8)'/%3E%3Cellipse cx='19.2' cy='8.8' rx='2.8' ry='3.9' transform='rotate(7 19.2 8.8)'/%3E%3Cellipse cx='24.6' cy='13.2' rx='2.9' ry='3.9' transform='rotate(20 24.6 13.2)'/%3E%3Cpath d='M9.3 21.2c0-2.8 3-5 6.7-5s6.7 2.2 6.7 5c0 2.5-2.1 4.2-4.4 4.2-.9 0-1.6-.3-2.3-.3s-1.4.3-2.3.3c-2.3 0-4.4-1.7-4.4-4.2z'/%3E%3C/g%3E%3C/svg%3E">"""

BRAND = """<svg viewBox="0 0 32 32" role="img" aria-label="Sumimi"><g fill="currentColor"><ellipse cx="7.4" cy="13.2" rx="2.9" ry="3.9" transform="rotate(-20 7.4 13.2)"/><ellipse cx="12.8" cy="8.8" rx="2.8" ry="3.9" transform="rotate(-7 12.8 8.8)"/><ellipse cx="19.2" cy="8.8" rx="2.8" ry="3.9" transform="rotate(7 19.2 8.8)"/><ellipse cx="24.6" cy="13.2" rx="2.9" ry="3.9" transform="rotate(20 24.6 13.2)"/><path d="M9.3 21.2c0-2.8 3-5 6.7-5s6.7 2.2 6.7 5c0 2.5-2.1 4.2-4.4 4.2-.9 0-1.6-.3-2.3-.3s-1.4.3-2.3.3c-2.3 0-4.4-1.7-4.4-4.2z"/></g></svg>"""

FOOTER_MARK = """<svg viewBox="0 0 32 32" role="img" aria-label="Sumimi"><g fill="currentColor"><ellipse cx="7.4" cy="13.2" rx="2.9" ry="3.9" transform="rotate(-20 7.4 13.2)"/><ellipse cx="12.8" cy="8.8" rx="2.8" ry="3.9" transform="rotate(-7 12.8 8.8)"/><ellipse cx="19.2" cy="8.8" rx="2.8" ry="3.9" transform="rotate(7 19.2 8.8)"/><ellipse cx="24.6" cy="13.2" rx="2.9" ry="3.9" transform="rotate(20 24.6 13.2)"/><path d="M9.3 21.2c0-2.8 3-5 6.7-5s6.7 2.2 6.7 5c0 2.5-2.1 4.2-4.4 4.2-.9 0-1.6-.3-2.3-.3s-1.4.3-2.3.3c-2.3 0-4.4-1.7-4.4-4.2z"/></g></svg>"""

# The site's own root: the pages live under /parquet/ on sumimi.dev today, and
# at the root of their own domain later. The links are relative, so the pages
# work in both places.
SITE_ROOT = os.environ.get("PARQUET_SITE_ROOT", "/parquet/")
# How many levels the section sits below the site's root.
SECTION_DEPTH = len([part for part in SITE_ROOT.split("/") if part])


MONTHS = [
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]


def when(date: str) -> str:
    """A date, the way the site writes it: 29 November 2026."""
    parts = date.split("-")
    if len(parts) != 3:
        return date
    year, month, day = parts
    try:
        return f"{int(day)} {MONTHS[int(month) - 1]} {year}"
    except (ValueError, IndexError):
        return date


def read_front_matter(text: str) -> tuple[dict, str]:
    """Split the front matter from the body."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    meta = {}
    for line in text[3:end].strip().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, text[end + 4 :].lstrip("\n")


def inline(text: str) -> str:
    """The inline markdown: code, bold, italic, links."""
    out = html.escape(text, quote=False)
    # `[text](url)` — the URL is a path inside the site unless it is absolute.
    out = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: (
            f'<a href="{m.group(2)}">{m.group(1)}</a>'
            if m.group(2).startswith(("http://", "https://", "#", "mailto:"))
            else f'<a href="{m.group(2)}">{m.group(1)}</a>'
        ),
        out,
    )
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    out = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", out)
    out = re.sub(r"(?<![*\w])\*([^*\n]+)\*(?!\w)", r"<em>\1</em>", out)
    return out


def table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def markdown(body: str) -> str:
    """A small markdown: headings, paragraphs, lists, code, quotes, tables."""
    lines = body.splitlines()
    out: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        # A code block.
        if stripped.startswith("```"):
            index += 1
            code: list[str] = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code.append(lines[index])
                index += 1
            index += 1
            out.append("<pre><code>" + html.escape("\n".join(code)) + "</code></pre>")
            continue

        # A table: a header row, a separator, then the rows.
        if (
            stripped.startswith("|")
            and index + 1 < len(lines)
            and set(lines[index + 1].replace("|", "").replace(" ", "")) <= set("-:")
            and lines[index + 1].strip().startswith("|")
        ):
            head = table_row(stripped)
            index += 2
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append(table_row(lines[index].strip()))
                index += 1
            out.append('<table><thead><tr>')
            out.extend(f"<th>{inline(cell)}</th>" for cell in head)
            out.append("</tr></thead><tbody>")
            for row in rows:
                out.append("<tr>")
                out.extend(f"<td>{inline(cell)}</td>" for cell in row)
                out.append("</tr>")
            out.append("</tbody></table>")
            continue

        # A heading.
        if stripped.startswith("## "):
            out.append(f"<h2>{inline(stripped[3:])}</h2>")
        elif stripped.startswith("### "):
            out.append(f"<h3>{inline(stripped[4:])}</h3>")
        elif stripped.startswith("# "):
            out.append(f"<h1>{inline(stripped[2:])}</h1>")

        # A list. An item may continue on the next line.
        elif stripped.startswith("- ") or re.match(r"^\d+\. ", stripped):
            ordered = bool(re.match(r"^\d+\. ", stripped))
            items = []
            while index < len(lines):
                item = lines[index].strip()
                if ordered:
                    if not re.match(r"^\d+\. ", item):
                        break
                    item = item.split(".", 1)[1].strip()
                else:
                    if not item.startswith("- "):
                        break
                    item = item[2:].strip()
                index += 1
                # The lines that follow belong to this item.
                while index < len(lines):
                    following = lines[index].strip()
                    if (
                        not following
                        or following.startswith(("#", "-", ">", "|", "```"))
                        or re.match(r"^\d+\. ", following)
                    ):
                        break
                    item += " " + following
                    index += 1
                items.append(item)
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>")
            out.extend(f"<li>{inline(item)}</li>" for item in items)
            out.append(f"</{tag}>")

        # A quote.
        elif stripped.startswith("> "):
            out.append(f"<blockquote><p>{inline(stripped[2:])}</p></blockquote>")

        # A paragraph.
        elif stripped:
            paragraph = [stripped]
            index += 1
            while index < len(lines) and lines[index].strip() and not lines[
                index
            ].strip().startswith(("#", "-", ">", "|", "```")):
                paragraph.append(lines[index].strip())
                index += 1
            out.append("<p>" + inline(" ".join(paragraph)) + "</p>")
            continue

        index += 1
    return "\n".join(out)


def page(meta: dict, body: str, depth: int, url_path: str) -> str:
    """One page: the shell around the body."""
    # `depth` is how deep the page is inside the section; the section itself
    # sits `section_depth` levels below the site's root.
    root = "../" * (depth + SECTION_DEPTH)
    section = "../" * depth
    title = meta.get("title", "Parquet")
    description = meta.get("description", "")
    lede = meta.get("lede", "")
    date = meta.get("date", "")
    canonical = meta.get("canonical", "")

    head = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{html.escape(title)}</title>",
    ]
    if description:
        head.append(f'<meta name="description" content="{html.escape(description, quote=True)}">')
    if canonical:
        head.append(f'<link rel="canonical" href="{html.escape(canonical, quote=True)}">')
    head.append('<meta property="og:type" content="article">')
    head.append('<meta property="og:site_name" content="Parquet, measured">')
    head.append(f'<meta property="og:title" content="{html.escape(title, quote=True)}">')
    if description:
        head.append(f'<meta property="og:description" content="{html.escape(description, quote=True)}">')
    head.append('<meta property="og:image" content="https://sumimi.dev/assets/og.png">')
    head.append('<meta name="twitter:card" content="summary_large_image">')
    head.append(f'<meta name="twitter:title" content="{html.escape(title, quote=True)}">')
    if description:
        head.append(f'<meta name="twitter:description" content="{html.escape(description, quote=True)}">')
    head.append('<meta name="color-scheme" content="light dark">')
    head.append(STYLE.format(root=root))
    head.append("</head>")
    head.append("<body>")
    head.append('<a class="skip-link" href="#main">Skip to content</a>')
    head.append('<header class="site-header"><div class="wrap">')
    head.append(f'<a class="brand" href="{root}">{BRAND}<span>Parquet</span></a>')
    head.append('<nav class="site-nav" aria-label="Main"><ul>')
    head.append(f'<li><a href="{root}">Home</a></li>')
    head.append(f'<li><a href="{root}docs/">Docs</a></li>')
    head.append(f'<li><a href="{root}blog/">Blog</a></li>')
    head.append(f'<li><a href="{section}">Parquet</a></li>')
    head.append('<li><a href="https://github.com/sumimi-dev/parquet">GitHub</a></li>')
    head.append("</ul></nav>")
    head.append("</div></header>")

    main = ['<main id="main"><div class="wrap">']
    if date:
        main.append(
            f'<p class="post-meta"><time datetime="{date}">{when(date)}</time></p>'
        )
    main.append(f'<h1 class="page-title">{inline(title)}</h1>')
    if lede:
        main.append(f'<p class="page-lede">{inline(lede)}</p>')
    if meta.get("raw") == "true":
        # A page that carries its own script (the playground) ⇒ its body is
        # already HTML.
        main.append(f'<article class="post-body">\n{body}\n</article>')
    else:
        main.append(f'<article class="post-body">\n{markdown(body)}\n</article>')
    main.append("</div></main>")

    foot = ['<footer class="site-footer"><div class="wrap">']
    foot.append(f'<p class="footer-mark">{FOOTER_MARK} Parquet, measured</p>')
    foot.append(
        "<p>The Parquet tools and the experiments behind these pages: "
        '<a href="https://github.com/sumimi-dev/parquet-cli">parquet-cli</a> '
        'and <a href="https://github.com/sumimi-dev/parquet">this site</a>.</p>'
    )
    foot.append("<ul>")
    foot.append(f'<li><a href="{root}">Home</a></li>')
    foot.append(f'<li><a href="{root}docs/">Docs</a></li>')
    foot.append(f'<li><a href="{root}blog/">Blog</a></li>')
    foot.append(f'<li><a href="{section}">Parquet</a></li>')
    foot.append('<li><a href="https://github.com/sumimi-dev/parquet">GitHub</a></li>')
    foot.append("</ul>")
    foot.append("</div></footer>")
    foot.append("</body></html>")

    return "\n".join(head + main + foot) + "\n"


def collect() -> list[tuple[Path, dict, str]]:
    """Every markdown file with its front matter and its body."""
    found = []
    for path in sorted(CONTENT.rglob("*.md")):
        meta, body = read_front_matter(path.read_text())
        found.append((path, meta, body))
    return found


def copy_tree(name: str) -> None:
    """Copy a directory (the assets, the sample) into the site."""
    source = ROOT / name
    if not source.exists():
        return
    target = SITE / name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)


def main() -> int:
    if not CONTENT.exists():
        print("no content/ directory", file=sys.stderr)
        return 1
    pages = collect()
    for path, meta, body in pages:
        relative = path.relative_to(CONTENT).with_suffix("")
        parts = relative.parts
        # `index.md` is the index of the directory it is in: the section's
        # index is `site/index.html`, not `site/index/index.html`.
        if parts and parts[-1] == "index":
            parts = parts[:-1]
        depth = len(parts)
        url = "/".join(parts) + "/"
        target = SITE.joinpath(*parts) / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page(meta, body, depth, url))
        print(f"  {url}")
    for name in ("assets", "sample"):
        copy_tree(name)
    print(f"{len(pages)} pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
