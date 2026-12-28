from django import forms

from .models import Document
from .services import normalize_verification_remarks, normalize_verification_status, validate_document_upload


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
        remarks = cleaned.get("admin_remarks")
        if status:
            try:
                cleaned["verification_status"] = normalize_verification_status(status)
            except forms.ValidationError as exc:
                self.add_error("verification_status", exc)
            else:
                try:
                    cleaned["admin_remarks"] = normalize_verification_remarks(cleaned["verification_status"], remarks)
                except forms.ValidationError as exc:
                    if hasattr(exc, "message_dict") and "admin_remarks" in exc.message_dict:
                        self.add_error("admin_remarks", exc.message_dict["admin_remarks"])
                    else:
                        self.add_error("admin_remarks", exc.messages)
        return cleaned


class DocumentAdminForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = "__all__"

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("verification_status")
        remarks = cleaned.get("admin_remarks")
        if status:
            try:
                cleaned["verification_status"] = normalize_verification_status(status)
            except forms.ValidationError as exc:
                self.add_error("verification_status", exc)
            else:
                try:
                    cleaned["admin_remarks"] = normalize_verification_remarks(cleaned["verification_status"], remarks)
                except forms.ValidationError as exc:
                    if hasattr(exc, "message_dict") and "admin_remarks" in exc.message_dict:
                        self.add_error("admin_remarks", exc.message_dict["admin_remarks"])
                    else:
                        self.add_error("admin_remarks", exc.messages)
        return cleaned
