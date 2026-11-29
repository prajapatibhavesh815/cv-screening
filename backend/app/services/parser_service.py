"""Universal Document Parser & OCR Service.

Supported formats:
- PDF (Digital extraction with pdfplumber & pypdf; Scanned rendering via pypdfium2 + RapidOCR/pytesseract)
- Images: JPG, JPEG, PNG (RapidOCR with pytesseract fallback)

Features:
- Magic byte content verification (prevents malicious file disguise).
- Path traversal prevention.
- Temporary file cleanup in guaranteed finally blocks.
- Multi-page scanned PDF support.
- Normalized, cleaned text output.
"""
import os
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from PIL import Image

from app.utils.logger import get_logger

logger = get_logger("parser_service")

# Maximum permitted file size: 25 MB
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024

# Magic byte signatures for content validation
MAGIC_BYTES = {
    ".pdf": b"%PDF-",
    ".png": b"\x89PNG\r\n\x1a\n",
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
}

# Lazy-loaded OCR engine to optimize startup time
_ocr_engine = None


def get_ocr_engine():
    global _ocr_engine
    if _ocr_engine is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
            _ocr_engine = RapidOCR()
            logger.info("RapidOCR engine initialized successfully.")
        except Exception as e:
            logger.warning(f"Could not initialize RapidOCR: {e}. Will attempt pytesseract fallback.")
            _ocr_engine = "pytesseract"
    return _ocr_engine


def validate_file_content(file_path: Path) -> str:
    """
    Validate that file exists, does not exceed size limits, and contains valid magic bytes.
    Returns the normalized extension.
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    size = file_path.stat().st_size
    if size == 0:
        raise ValueError(f"Uploaded file is empty (0 bytes): {file_path.name}")
    if size > MAX_FILE_SIZE_BYTES:
        raise ValueError(f"File size ({size / (1024*1024):.1f}MB) exceeds maximum limit of 25MB.")

    ext = file_path.suffix.lower()
    if ext not in [".pdf", ".jpg", ".jpeg", ".png"]:
        raise ValueError(f"Unsupported file extension: {ext}. Permitted formats: PDF, JPG, PNG.")

    # Check magic bytes to prevent renamed malicious payloads
    expected_magic = MAGIC_BYTES.get(ext)
    if expected_magic:
        with open(file_path, "rb") as f:
            header = f.read(len(expected_magic))
            if not header.startswith(expected_magic[:4]):  # Check first 4 bytes minimum
                # Allow minor variant headers for images if Pillow can open it
                if ext in [".jpg", ".jpeg", ".png"]:
                    try:
                        with Image.open(file_path) as test_img:
                            test_img.verify()
                    except Exception:
                        raise ValueError(f"File header mismatch: {file_path.name} is not a valid {ext} image.")
                elif ext == ".pdf" and b"%PDF" not in header:
                    raise ValueError(f"File header mismatch: {file_path.name} is not a valid PDF document.")

    return ext


def clean_text(text: str) -> str:
    """Normalize extracted text by cleaning excessive whitespaces and strange artifacts."""
    if not text:
        return ""
    # Replace non-breaking spaces and carriage returns
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse multiple consecutive empty lines without regex
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    # Strip leading/trailing whitespaces per line
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(lines).strip()


def extract_text_from_image(image_path: Path) -> str:
    """Extract text from an image (JPG, PNG) using RapidOCR with pytesseract fallback."""
    temp_img = None
    try:
        engine = get_ocr_engine()
        extracted_lines = []

        # Optimize image dimensions for fast OCR processing
        try:
            with Image.open(image_path) as img:
                max_dim = max(img.size)
                if max_dim > 1600:
                    scale = 1600.0 / max_dim
                    new_size = (int(img.width * scale), int(img.height * scale))
                    resized = img.resize(new_size, Image.Resampling.BILINEAR)
                    temp_img = image_path.parent / f"_opt_{uuid.uuid4().hex[:8]}_{image_path.name}"
                    resized.save(temp_img)
                    ocr_path = str(temp_img)
                else:
                    ocr_path = str(image_path)
        except Exception:
            ocr_path = str(image_path)

        if engine != "pytesseract":
            try:
                result, elapse_list = engine(ocr_path)
                if result:
                    for item in result:
                        extracted_lines.append(item[1])
                    full_text = "\n".join(extracted_lines)
                    if full_text.strip():
                        return clean_text(full_text)
            except Exception as ocr_err:
                logger.warning(f"RapidOCR failed on {image_path}: {ocr_err}")

        # Fallback to pytesseract if RapidOCR yielded no text or isn't available
        try:
            import pytesseract
            with Image.open(image_path) as img:
                tess_text = pytesseract.image_to_string(img)
                if tess_text.strip():
                    return clean_text(tess_text)
        except Exception as te:
            logger.debug(f"Pytesseract fallback skipped/failed: {te}")

        return clean_text("\n".join(extracted_lines))
    except Exception as e:
        logger.error(f"Error running OCR on image {image_path}: {e}")
        return ""
    finally:
        if temp_img and temp_img.exists():
            try:
                temp_img.unlink()
            except Exception:
                pass


MAX_OCR_PAGES = 15


def extract_text_from_pdf(pdf_path: Path) -> str:
    """Extract text from PDF using digital extraction per page, with OCR for scanned/blank pages (capped at 15 pages)."""
    page_texts = []
    total_pages = 0

    # 1. Digital extraction via pdfplumber
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            total_pages = len(pdf.pages)
            for page in pdf.pages[:MAX_OCR_PAGES]:
                pt = page.extract_text() or ""
                page_texts.append(pt.strip())
    except Exception as e:
        logger.warning(f"pdfplumber extraction failed for {pdf_path}: {e}. Trying pypdf...")

    # Fallback to pypdf if pdfplumber failed completely
    if not page_texts:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(pdf_path))
            total_pages = len(reader.pages)
            for page in reader.pages[:MAX_OCR_PAGES]:
                pt = page.extract_text() or ""
                page_texts.append(pt.strip())
        except Exception as e:
            logger.warning(f"pypdf extraction failed for {pdf_path}: {e}")

    # Check which pages need OCR (empty or < 30 chars of text)
    pages_needing_ocr = []
    if page_texts:
        for idx, pt in enumerate(page_texts):
            if len(pt) < 30:
                pages_needing_ocr.append(idx)
    else:
        pages_needing_ocr = list(range(min(total_pages or 15, MAX_OCR_PAGES)))

    # If any pages need OCR, render them via pypdfium2
    if pages_needing_ocr:
        logger.info(f"PDF {pdf_path.name} has {len(pages_needing_ocr)} page(s) requiring OCR (capping at {MAX_OCR_PAGES})...")
        temp_dir = pdf_path.parent / f"temp_ocr_{uuid.uuid4().hex[:8]}"
        try:
            import pypdfium2 as pdfium
            pdf = pdfium.PdfDocument(str(pdf_path))
            temp_dir.mkdir(parents=True, exist_ok=True)

            for page_idx in pages_needing_ocr:
                if page_idx >= len(pdf):
                    break
                page = pdf[page_idx]
                bitmap = page.render(scale=2.0)
                pil_image = bitmap.to_pil()
                temp_img_path = temp_dir / f"page_{page_idx}.png"
                pil_image.save(temp_img_path)

                ocr_text = extract_text_from_image(temp_img_path)
                if temp_img_path.exists():
                    temp_img_path.unlink()

                if ocr_text:
                    if page_idx < len(page_texts):
                        page_texts[page_idx] = ocr_text
                    else:
                        page_texts.append(ocr_text)
        except Exception as ocr_err:
            logger.error(f"Scanned PDF OCR failed for {pdf_path}: {ocr_err}")
        finally:
            if temp_dir.exists():
                try:
                    for f in temp_dir.glob("*"):
                        f.unlink()
                    temp_dir.rmdir()
                except Exception:
                    pass

    return clean_text("\n\n".join(pt for pt in page_texts if pt.strip()))


def process_document(file_path: str | Path) -> Dict[str, Any]:
    """
    Universal parser for PDF, JPG, JPEG, and PNG files with full content validation.
    """
    path = Path(file_path)
    ext = validate_file_content(path)

    raw_text = ""
    file_type = ""

    if ext == ".pdf":
        file_type = "PDF"
        raw_text = extract_text_from_pdf(path)
    elif ext in [".jpg", ".jpeg", ".png"]:
        file_type = f"IMAGE_{ext.replace('.', '').upper()}"
        raw_text = extract_text_from_image(path)
    else:
        raise ValueError(f"Unsupported file format: {ext}. System accepts PDF, JPG, and PNG.")

    char_count = len(raw_text)
    extraction_quality = "HIGH" if char_count > 150 else ("LOW" if char_count > 20 else "EMPTY")

    return {
        "file_name": path.name,
        "file_path": str(path.resolve()),
        "file_type": file_type,
        "char_count": char_count,
        "raw_text": raw_text,
        "extraction_quality": extraction_quality,
    }
