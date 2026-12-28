import csv
import io
import os
import subprocess

import pymupdf
from fastapi import HTTPException

from .domain import Entry


def ocr(im):
    if im.width * im.height > 12000000:
        raise ValueError
    buf = pymupdf.Pixmap(pymupdf.csGRAY, im).tobytes("png")
    try:
        return subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng+hin"],
            env={
                k: os.environ[k]
                for k in (
                    "PATH",
                    "SYSTEMROOT",
                    "TEMP",
                    "TMP",
                    "TESSDATA_PREFIX",
                    "LANG",
                )
                if k in os.environ
            },
            input=buf,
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
                    if (
                        not t.strip()
                        and page.rect.get_area() < 2500000
                        and max(page.rect.width, page.rect.height) <= 8000
                    ):
                        pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
                        t = ocr(pix)
                    pages.append(f"Page {page.number + 1}\n{t[:3000]}")
                return "application/pdf", "\n".join(pages), []
        if ext == "png" and b.startswith(b"\x89PNG\r\n\x1a\n") and b[12:16] == b"IHDR":
            mime = "image/png"
            size = b[16:24]
            dim = 4
        elif ext in ("jpg", "jpeg") and b.startswith(b"\xff\xd8\xff"):
            mime = "image/jpeg"
            # Read dimensions from a baseline or progressive frame before decoding.
            pos = 2
            while pos + 9 < len(b) and b[pos] == 255:
                if b[pos + 1] in (192, 193, 194):
                    break
                length = int.from_bytes(b[pos + 2 : pos + 4], "big")
                if length < 2:
                    raise ValueError
                pos += length + 2
            else:
                raise ValueError
            size = b[pos + 5 : pos + 9]
            dim = 2
        else:
            raise ValueError
        w, h = int.from_bytes(size[:dim], "big"), int.from_bytes(size[dim:], "big")
        if not 0 < w * h <= 12000000 or max(w, h) > 16000:
            raise ValueError
        return mime, ocr(pymupdf.Pixmap(b))[:12000], []
    except (
        ValueError,
        TypeError,
        RuntimeError,
        OSError,
        csv.Error,
        pymupdf.FileDataError,
    ):
        raise HTTPException(
            422, "Use a valid PNG, JPEG, PDF (up to 5 pages) or check the CSV template"
        )
