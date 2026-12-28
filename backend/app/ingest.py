import csv
import io
import subprocess

import pymupdf
from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

from .domain import Entry


def ocr(im):
    if im.width * im.height > 12000000:
        raise ValueError
    buf = io.BytesIO()
    ImageOps.autocontrast(im.convert("L")).save(buf, "PNG")
    try:
        return subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng+hin"],
            input=buf.getvalue(),
            capture_output=True,
            check=True,
            timeout=10,
        ).stdout.decode()
    except (OSError, subprocess.SubprocessError):
        return ""


def extract(name, b):
    try:
        ext = name.lower().split(".")[-1]
        if ext == "csv":
            raw = b.decode("utf-8-sig")
            rows = csv.DictReader(io.StringIO(raw), strict=True)
            if (
                not rows.fieldnames
                or len(set(rows.fieldnames)) != len(rows.fieldnames)
                or not {"amount", "period", "ref", "kind", "day"}
                <= set(rows.fieldnames)
                or "\0" in raw
            ):
                raise ValueError
            facts = []
            for n, row in enumerate(rows, 2):
                if n > 501:
                    raise ValueError
                facts.append((Entry(**row), f"CSV row {n}"))
            if not facts:
                raise ValueError
            return "text/plain", raw[:12000], facts
        if ext == "pdf" and b.startswith(b"%PDF-"):
            with pymupdf.open(stream=b, filetype="pdf") as pdf:
                if pdf.needs_pass or not 1 <= len(pdf) <= 5:
                    raise ValueError
                pages = []
                for page in pdf:
                    t = page.get_text()
                    if not t.strip() and page.rect.get_area() < 2500000:
                        pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
                        t = ocr(
                            Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                        )
                    pages.append(f"Page {page.number + 1}\n{t[:3000]}")
                return "application/pdf", "\n".join(pages), []
        with Image.open(io.BytesIO(b)) as im:
            if im.format not in ("JPEG", "PNG") or ext not in ("jpg", "jpeg", "png"):
                raise ValueError
            return "image/" + im.format.lower(), ocr(im)[:12000], []
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        Image.DecompressionBombError,
        csv.Error,
        UnidentifiedImageError,
        pymupdf.FileDataError,
    ):
        raise HTTPException(
            422, "Use a valid PNG, JPEG, PDF (up to 5 pages) or check the CSV template"
        )
