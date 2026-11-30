import mimetypes
from enum import Enum
from pathlib import Path


class FileType(Enum):
    PDF = "pdf"
    IMAGE = "image"
    DOCUMENT = "document"
    UNKNOWN = "unknown"


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tiff", ".tif"}
DOCUMENT_EXTENSIONS = {".doc", ".docx", ".txt", ".rtf", ".odt"}


def detect_file_type(path: Path) -> FileType:
    """Identify file type from extension and MIME type."""
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return FileType.PDF

    if suffix in IMAGE_EXTENSIONS:
        return FileType.IMAGE

    if suffix in DOCUMENT_EXTENSIONS:
        return FileType.DOCUMENT

    mime_type, _ = mimetypes.guess_type(path.name)
    if mime_type:
        if mime_type == "application/pdf":
            return FileType.PDF
        if mime_type.startswith("image/"):
            return FileType.IMAGE
        if mime_type.startswith("text/") or "document" in mime_type or "word" in mime_type:
            return FileType.DOCUMENT

    return FileType.UNKNOWN
