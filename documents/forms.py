from django import forms

from .models import Document
from .services import validate_document_upload


class DocumentUploadForm(forms.Form):
    document_type = forms.ChoiceField(choices=Document.DocumentType.choices)
    document = forms.FileField()

    def clean_document(self):
        uploaded_file = self.cleaned_data.get("document")
        validate_document_upload(uploaded_file)
        return uploaded_file

    def clean(self):
        cleaned = super().clean()
        # Attach normalized metadata from service for the view.
        if cleaned.get("document"):
            try:
                meta = validate_document_upload(cleaned["document"])
                cleaned["upload_meta"] = meta
            except forms.ValidationError:
                pass
        return cleaned


class DocumentReviewForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ["verification_status", "admin_remarks"]
        widgets = {
            "admin_remarks": forms.Textarea(attrs={"rows": 4}),
        }

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("verification_status")
        remarks = (cleaned.get("admin_remarks") or "").strip()
        if status == Document.VerificationStatus.REJECTED and not remarks:
            self.add_error("admin_remarks", "Rejection remarks are required when rejecting a document.")
        return cleaned
