from typing import Literal, Optional

from pydantic import Field, model_validator

from src.schemas.invoice_extractor.common import _Base, ImageQuality, ExtractedDocument


class ReceiptAnalysis(_Base):
    schema_version: Literal["1.0"] = "1.0"
    is_supported: bool = Field(..., description="False if the image is not a receipt, invoice or voucher.")
    rejection_reason: Optional[str] = Field(None, description="Required when is_supported is false.")
    image_quality: ImageQuality
    documents: list[ExtractedDocument] = Field(
        default_factory=list, description="One entry per receipt visible in the image.",
    )
    summary: str = Field(..., max_length=300, description="One plain sentence describing the image.")

    @model_validator(mode="after")
    def _supported_vs_documents(self) -> "ReceiptAnalysis":
        if self.is_supported and not self.documents:
            raise ValueError("is_supported=true requires at least one document")
        if not self.is_supported:
            if self.documents:
                raise ValueError("is_supported=false must have an empty documents list")
            if not self.rejection_reason:
                raise ValueError("is_supported=false requires rejection_reason")
        return self