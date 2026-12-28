import logging
import mimetypes
import os
import uuid
from dataclasses import dataclass

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.text import get_valid_filename

logger = logging.getLogger(__name__)

# Signature/magic-byte checks for allowed document types.
_PDF_SIGNATURE = b"%PDF-"
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_JPEG_SIGNATURE = b"\xff\xd8\xff"
_FILE_SIGNATURES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}


class DocumentConfigurationError(Exception):
    """Raised when required Supabase configuration is missing."""


class DocumentStorageError(Exception):
    """Raised when a storage operation fails."""


@dataclass
class UploadedDocumentPayload:
    storage_path: str
    original_filename: str
    content_type: str
    file_size: int


def get_missing_supabase_settings():
    missing = []
    if not getattr(settings, "SUPABASE_URL", ""):
        missing.append("SUPABASE_URL")
    if not getattr(settings, "SUPABASE_SECRET_KEY", ""):
        missing.append("SUPABASE_SECRET_KEY")
    if not getattr(settings, "SUPABASE_DOCUMENTS_BUCKET", ""):
        missing.append("SUPABASE_DOCUMENTS_BUCKET")
    return missing


def is_supabase_configured():
    return len(get_missing_supabase_settings()) == 0


def _get_client():
    missing = get_missing_supabase_settings()
    if missing:
        raise DocumentConfigurationError(
            "Document storage is not configured. Missing: " + ", ".join(missing)
        )
    try:
        from supabase import create_client  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on environment package
        raise DocumentConfigurationError(
            "Supabase client package is not available. Install project requirements."
        ) from exc
    # Use server-side secret key only on backend.
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_SECRET_KEY)


def _allowed_extensions():
    exts = getattr(settings, "ALLOWED_DOCUMENT_EXTENSIONS", [".pdf", ".jpg", ".jpeg", ".png"])
    normalized = []
    for ext in exts:
        ext = str(ext).lower().strip()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = "." + ext
        normalized.append(ext)
    return normalized


def _allowed_mime_types():
    return set(getattr(settings, "ALLOWED_DOCUMENT_MIME_TYPES", {"application/pdf", "image/jpeg", "image/png"}))


def _read_file_slice(uploaded_file, *, offset, size):
    """Read a small byte slice without loading the whole upload into memory."""
    file_obj = getattr(uploaded_file, "file", uploaded_file)
    pos = None
    try:
        if hasattr(file_obj, "tell"):
            try:
                pos = file_obj.tell()
            except Exception:
                pos = None
        if hasattr(file_obj, "seek"):
            file_obj.seek(offset, os.SEEK_SET if offset >= 0 else os.SEEK_END)
        data = file_obj.read(size)
        return data if isinstance(data, (bytes, bytearray)) else bytes(data or b"")
    finally:
        try:
            if hasattr(file_obj, "seek"):
                if pos is not None:
                    file_obj.seek(pos)
                else:
                    file_obj.seek(0)
        except Exception:
            # Best-effort reset; Django UploadedFile normally supports seek.
            pass


def _detect_signature_mime(header):
    if header.startswith(_PNG_SIGNATURE):
        return "image/png"
    if header.startswith(_JPEG_SIGNATURE):
        return "image/jpeg"
    if header.startswith(_PDF_SIGNATURE):
        return "application/pdf"
    return None


def _validate_file_signature(uploaded_file, ext, size):
    """Validate real file signature and basic truncation for allowed formats."""
    header = _read_file_slice(uploaded_file, offset=0, size=16)
    if not header:
        raise ValidationError("The selected file is empty or unreadable.")

    detected_mime = _detect_signature_mime(header)
    if not detected_mime:
        raise ValidationError("File content does not match an allowed format (PDF, JPG, JPEG, PNG).")

    expected_mime = _FILE_SIGNATURES.get(ext)
    if expected_mime is None or detected_mime != expected_mime:
        raise ValidationError("File content does not match the file extension or MIME type.")

    if detected_mime == "image/png":
        # PNG minimum: 8-byte signature + 12-byte IHDR length/type.
        if size < 25 or header[12:16] != b"IHDR":
            raise ValidationError("PNG file is malformed or truncated.")
    elif detected_mime == "image/jpeg":
        if size < 4:
            raise ValidationError("JPEG file is malformed or truncated.")
        tail = _read_file_slice(uploaded_file, offset=-2, size=2)
        if len(tail) != 2 or bytes(tail) != b"\xff\xd9":
            raise ValidationError("JPEG file is malformed or truncated (missing EOI marker).")
    elif detected_mime == "application/pdf":
        if size < 10:
            raise ValidationError("PDF file is malformed or truncated.")
        tail = _read_file_slice(uploaded_file, offset=-1024, size=1024)
        if b"%%EOF" not in bytes(tail):
            raise ValidationError("PDF file is malformed or truncated (missing EOF marker).")

    return detected_mime


def validate_document_upload(uploaded_file):
    if not uploaded_file:
        raise ValidationError("Please select a document file to upload.")

    original_name = (uploaded_file.name or "").strip()
    if not original_name:
        raise ValidationError("Uploaded file must have a filename.")

    ext = os.path.splitext(original_name)[1].lower()
    allowed_exts = _allowed_extensions()
    if ext not in allowed_exts:
        raise ValidationError(
            f"Unsupported file type '{ext or 'unknown'}'. Allowed types: {', '.join(allowed_exts)}."
        )

    max_mb = int(getattr(settings, "MAX_UPLOAD_SIZE_MB", 5))
    max_bytes = max_mb * 1024 * 1024
    size = int(getattr(uploaded_file, "size", 0) or 0)
    if size <= 0:
        raise ValidationError("The selected file is empty.")
    if size > max_bytes:
        raise ValidationError(f"File size exceeds the {max_mb} MB limit.")

    content_type = (getattr(uploaded_file, "content_type", "") or "").strip().lower()
    if content_type == "image/jpg":
        content_type = "image/jpeg"
    guessed_type, _ = mimetypes.guess_type(original_name)
    guessed_type = (guessed_type or "").strip().lower()
    allowed_mimes = _allowed_mime_types()

    # Accept when the browser-provided content type is allowed; if missing, fall back to guessed type.
    effective_type = content_type or guessed_type
    if effective_type not in allowed_mimes:
        raise ValidationError("Unsupported MIME type. Please upload a PDF, JPG, or PNG file.")

    # Prevent mismatches such as .pdf bytes sent as an image MIME type.
    if content_type and guessed_type:
        jpeg_aliases = {"image/jpeg", "image/jpg"}
        if content_type in jpeg_aliases and guessed_type in jpeg_aliases:
            pass
        elif content_type != guessed_type:
            raise ValidationError("File extension and MIME type do not match.")

    detected_mime = _validate_file_signature(uploaded_file, ext, size)
    # Trust the verified file signature as canonical content type.
    return {
        "original_filename": original_name,
        "extension": ext,
        "content_type": detected_mime,
        "file_size": size,
    }


def build_storage_path(*, user_id, document_type, original_filename):
    safe_name = get_valid_filename(os.path.basename(original_filename)) or "document"
    ext = os.path.splitext(safe_name)[1].lower()
    stem = os.path.splitext(safe_name)[0][:60] or "document"
    unique = uuid.uuid4().hex
    return f"students/{user_id}/{document_type}/{unique}_{stem}{ext}"


def upload_document_to_supabase(*, uploaded_file, storage_path, content_type):
    client = _get_client()
    bucket = settings.SUPABASE_DOCUMENTS_BUCKET
    file_bytes = uploaded_file.read()
    if not file_bytes:
        raise ValidationError("The selected file is empty.")
    try:
        # supabase-py v2 storage API
        client.storage.from_(bucket).upload(
            storage_path,
            file_bytes,
            file_options={"content-type": content_type, "upsert": "true"},
        )
    except Exception as exc:
        # Do not leak secrets or raw internal details.
        raise DocumentStorageError("Unable to upload document to secure storage. Please try again.") from exc
    return storage_path


def delete_document_from_supabase(storage_path, *, document_id=None):
    """Best-effort Supabase deletion; logs failures without blocking the user flow.

    Returns None on both success and failure to preserve the existing contract.
    """
    if not storage_path:
        return
    try:
        client = _get_client()
        bucket = settings.SUPABASE_DOCUMENTS_BUCKET
        client.storage.from_(bucket).remove([storage_path])
    except Exception:
        # Do not log secrets, tokens, or file contents; only path and DB context.
        logger.exception(
            "Supabase document deletion failed (document_id=%s, storage_path=%s)",
            document_id,
            storage_path,
        )
        return


def get_signed_url_expiry(expires_in=None):
    """Return a validated positive signed URL expiry (seconds)."""
    raw = expires_in if expires_in is not None else getattr(settings, "SUPABASE_SIGNED_URL_EXPIRES_IN", 300)
    try:
        expiry = int(raw)
    except (TypeError, ValueError) as exc:
        raise DocumentStorageError("Invalid signed URL expiry configuration.") from exc
    if expiry <= 0:
        raise DocumentStorageError("Invalid signed URL expiry configuration.")
    return expiry


def create_signed_document_url(storage_path, expires_in=None):
    client = _get_client()
    bucket = settings.SUPABASE_DOCUMENTS_BUCKET
    expiry = get_signed_url_expiry(expires_in)
    try:
        result = client.storage.from_(bucket).create_signed_url(storage_path, expiry)
    except Exception as exc:
        raise DocumentStorageError("Unable to generate a secure document link.") from exc

    signed_url = None
    if isinstance(result, dict):
        signed_url = result.get("signedURL") or result.get("signed_url") or result.get("signedUrl")
        data = result.get("data")
        if not signed_url and isinstance(data, dict):
            signed_url = data.get("signedURL") or data.get("signed_url") or data.get("signedUrl")
        if not signed_url:
            for key, value in result.items():
                if isinstance(value, str) and value.startswith("http"):
                    signed_url = value
                    break
    if not signed_url:
        raise DocumentStorageError("Unable to generate a secure document link.")
    return signed_url


def get_required_document_types():
    from .models import Document

    return list(Document.required_type_values())


def student_has_all_required_documents_approved(student_profile):
    """True only when every required document type exists and is Approved."""
    from .models import Document

    required = get_required_document_types()
    if not required:
        return False
    approved = set(
        Document.objects.filter(
            student_profile=student_profile,
            document_type__in=required,
            verification_status=Document.VerificationStatus.APPROVED,
        ).values_list("document_type", flat=True)
    )
    return all(doc_type in approved for doc_type in required)


def get_missing_or_unapproved_required_documents(student_profile):
    from .models import Document

    required = get_required_document_types()
    docs = {
        doc.document_type: doc
        for doc in Document.objects.filter(student_profile=student_profile, document_type__in=required)
    }
    missing = []
    for doc_type in required:
        doc = docs.get(doc_type)
        label = Document.type_label(doc_type)
        if not doc:
            missing.append(f"{label} (not uploaded)")
        elif doc.verification_status != Document.VerificationStatus.APPROVED:
            missing.append(f"{label} ({doc.verification_status})")
    return missing


def normalize_verification_status(status):
    from .models import Document

    raw = str(status or "").strip()
    valid = {choice.value for choice in Document.VerificationStatus}
    if raw not in valid:
        raise ValidationError({"verification_status": "Select a valid verification status."})
    return raw


def normalize_verification_remarks(status, admin_remarks):
    remarks = str(admin_remarks or "").strip()
    from .models import Document

    if status == Document.VerificationStatus.REJECTED:
        if not remarks:
            raise ValidationError(
                {"admin_remarks": "Rejection remarks are required when rejecting a document."}
            )
        return remarks
    # Approved/Pending must not retain stale rejection remarks.
    return ""


def can_view_all_documents(user):
    """Explicit permission check for staff/superuser document viewing."""
    if user is None or not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    return bool(
        getattr(user, "is_staff", False)
        and (user.has_perm("documents.view_document") or user.has_perm("documents.change_document"))
    )


def can_review_documents(user):
    """Explicit permission check for staff/superuser document verification."""
    if user is None or not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    return bool(getattr(user, "is_staff", False) and user.has_perm("documents.change_document"))


def resolve_document_verification(*, status, admin_remarks, reviewer, reviewed_at=None):
    if reviewer is None or not getattr(reviewer, "is_authenticated", False):
        raise ValidationError("An authenticated reviewer is required.")
    if not can_review_documents(reviewer):
        raise ValidationError("You do not have permission to review documents.")

    normalized_status = normalize_verification_status(status)
    normalized_remarks = normalize_verification_remarks(normalized_status, admin_remarks)
    return {
        "verification_status": normalized_status,
        "admin_remarks": normalized_remarks,
        "reviewed_by": reviewer,
        "reviewed_at": reviewed_at or timezone.now(),
    }


def apply_document_verification(document, *, status, admin_remarks, reviewer, reviewed_at=None):
    """Apply a review decision with centralized validation and audit metadata."""
    resolved = resolve_document_verification(
        status=status,
        admin_remarks=admin_remarks,
        reviewer=reviewer,
        reviewed_at=reviewed_at,
    )
    for field, value in resolved.items():
        setattr(document, field, value)
    document.save(update_fields=["verification_status", "admin_remarks", "reviewed_at", "reviewed_by"])
    return document
