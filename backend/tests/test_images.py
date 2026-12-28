import pytest
import pymupdf
from app.ingest import extract
from fastapi import HTTPException


@pytest.mark.parametrize("kind", ["png", "jpeg"])
def test_image(kind, monkeypatch):
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 64, 64), False)
    pix.clear_with(255)
    monkeypatch.setattr("app.ingest.ocr", lambda x: "uncertain")
    assert extract("receipt." + kind, pix.tobytes(kind)) == (
        "image/" + kind,
        "uncertain",
        [],
    )


def test_huge():
    with pytest.raises(HTTPException):
        extract("huge.png", b"\x89PNG\r\n\x1a\n0000IHDR" + b"\xff" * 8)
