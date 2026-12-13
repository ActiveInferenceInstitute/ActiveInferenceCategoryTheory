"""Verify the five ordered images in the rendered teaching paper."""

import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"


class WebImages(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            fields = dict(attrs)
            if not fields.get("alt", "").strip():
                raise ValueError("Missing image description")
            self.images.append(OUTPUT / "web" / unquote(fields["src"]))


def main():
    report = json.loads((OUTPUT / "reports/validation_report.json").read_text())
    if not report["summary"]["all_passed"] or report["summary"]["figure_issues_count"]:
        raise ValueError("The template has outstanding findings")
    html = WebImages()
    html.feed((OUTPUT / "web/index.html").read_text(encoding="utf-8"))
    (pdf,) = tuple((OUTPUT / "pdf").glob("*_combined.pdf"))
    pages = PdfReader(pdf, strict=True).pages
    if len(pages) < 7 or len(html.images) != 5:
        raise ValueError("Expected the opening suite, contents and body")
    for i, name in enumerate(
        ("cover", "channel", "reverse", "composite", "convergence")
    ):
        path = ROOT / "docs/manuscript/figures" / (name + ".png")
        if path.read_bytes() != html.images[i].read_bytes():
            raise ValueError(f"Wrong web asset for {name}")
        (image,) = tuple(pages[i].images)
        with Image.open(path) as original:
            if (
                image.image.size != original.size
                or image.image.convert("RGB").tobytes()
                != original.convert("RGB").tobytes()
            ):
                raise ValueError(f"Image mismatch on page {i + 1}")
        print(f"Page {i + 1} and HTML match {path.name}")
    if (
        "Contents" not in pages[5].extract_text()
        or "Abstract" not in pages[6].extract_text()
    ):
        raise ValueError("Expected the contents and abstract after the illustrations")


if __name__ == "__main__":
    main()
