"""
sanitize.py
-----------
Security utilities for CareerPilot AI.

Resumes contain personally identifiable information (PII): full name,
email, phone number, home address, sometimes date of birth. Two concrete
protections are implemented here:

1. validate_upload(): rejects files that aren't a resume-shaped PDF/text
   file, and enforces a size cap, before any content is read.
2. redact_pii(): strips emails, phone numbers, and street addresses from
   resume text before it is sent to the LLM or stored anywhere, so the
   model only ever reasons over skills/experience, not contact details.

These are deliberately lightweight, regex-based checks suitable for a
hackathon-scale demo — call out in the README that a production system
would use a dedicated PII-detection library (e.g. Google DLP API) instead.
"""

import re

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {".pdf", ".txt"}

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(\+?\d{1,3}[\s.-]?)?(\(?\d{2,4}\)?[\s.-]?){2,4}\d{3,4}")
ADDRESS_HINT_RE = re.compile(
    r"\d{1,5}\s+\w+(\s\w+){0,3}\s(Street|St|Avenue|Ave|Road|Rd|Lane|Ln|Drive|Dr|Blvd|Boulevard)\b",
    re.IGNORECASE,
)


class UploadValidationError(Exception):
    """Raised when an uploaded file fails security validation."""


def validate_upload(filename: str, content_bytes: bytes) -> None:
    """Validate an uploaded resume file before it is parsed.

    Raises:
        UploadValidationError: if the file type or size is not allowed.
    """
    lowered = filename.lower()
    if not any(lowered.endswith(ext) for ext in ALLOWED_EXTENSIONS):
        raise UploadValidationError(
            f"Unsupported file type for '{filename}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}"
        )
    if len(content_bytes) > MAX_UPLOAD_BYTES:
        raise UploadValidationError(
            f"File too large ({len(content_bytes)} bytes). Max allowed is {MAX_UPLOAD_BYTES} bytes."
        )
    if len(content_bytes) == 0:
        raise UploadValidationError("Uploaded file is empty.")


def redact_pii(text: str) -> str:
    """Redact emails, phone numbers, and likely street addresses from text.

    The redacted text is what gets passed to the LLM and stored in session
    state — raw contact details are never sent to the model or logged.
    """
    text = EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    text = PHONE_RE.sub("[REDACTED_PHONE]", text)
    text = ADDRESS_HINT_RE.sub("[REDACTED_ADDRESS]", text)
    return text
