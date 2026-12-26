"""
Output schema for the payment-receipt / invoice extraction agent.

Pydantic v2. The top-level model is `ReceiptAnalysis`.

Design principles
- Values are transcribed, not guessed: anything not visible is `None`.
- Identifiers (operation numbers, codes, IDs) are strings so leading zeros
  and hex characters survive ("000011649", "2b56a70c").
- Money uses Decimal, never float.
- Masked or truncated values are kept exactly as shown and flagged.
- Validators reject internally inconsistent output, so a retry loop
  (instructor, PydanticAI, LangChain, etc.) can send the error back to the model.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from enum import Enum
from typing import Literal, Optional
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
    model_validator,
)


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


# --------------------------------------------------------------------------- #
# Enums
# --------------------------------------------------------------------------- #
class DocumentType(str, Enum):
    PAYMENT_RECEIPT = "payment_receipt"   # constancia / voucher from a bank or wallet app
    INVOICE = "invoice"                   # factura (electrónica)
    SALES_RECEIPT = "sales_receipt"       # boleta de venta / ticket
    OTHER_FINANCIAL = "other_financial"   # statement, deposit slip, etc.


class TransactionType(str, Enum):
    SERVICE_PAYMENT = "service_payment"     # utilities, internet, phone, tuition…
    P2P_TRANSFER = "p2p_transfer"           # person to person (Yape, Plin, etc.)
    MERCHANT_PAYMENT = "merchant_payment"   # QR, POS or online merchant payment
    BANK_TRANSFER = "bank_transfer"         # account to account (CCI, interbank)
    PURCHASE = "purchase"                   # goods/services on an invoice or boleta
    OTHER = "other"
    UNKNOWN = "unknown"


class Direction(str, Enum):
    OUTGOING = "outgoing"   # the app's owner paid / sent money
    INCOMING = "incoming"   # the app's owner received money
    UNKNOWN = "unknown"


class TransactionStatus(str, Enum):
    SUCCESSFUL = "successful"
    PENDING = "pending"
    FAILED = "failed"
    UNKNOWN = "unknown"


class PaymentNetwork(str, Enum):
    YAPE = "yape"
    PLIN = "plin"
    BANK_ACCOUNT = "bank_account"
    CARD = "card"
    CASH = "cash"
    OTHER = "other"
    UNKNOWN = "unknown"


class IdDocumentType(str, Enum):
    DNI = "dni"     # 8 digits
    RUC = "ruc"     # 11 digits
    CE = "ce"       # carné de extranjería
    PASSPORT = "passport"
    OTHER = "other"
    UNKNOWN = "unknown"


class InstrumentKind(str, Enum):
    CARD = "card"
    WALLET = "wallet"
    BANK_ACCOUNT = "bank_account"
    CASH = "cash"
    OTHER = "other"


class Severity(str, Enum):
    INFO = "info"         # worth knowing, not a problem (e.g. masked name)
    WARNING = "warning"   # may affect a downstream decision (e.g. digit unclear)
    ERROR = "error"       # contradiction or unreadable required field


class Confidence(str, Enum):
    HIGH = "high"       # every extracted value read clearly
    MEDIUM = "medium"   # some values partly obscured or ambiguous
    LOW = "low"         # key values (amount, date, operation no.) uncertain


# --------------------------------------------------------------------------- #
# Building blocks
# --------------------------------------------------------------------------- #
class Money(_Base):
    amount: Decimal = Field(
        ..., ge=0,
        description="Plain decimal, no thousands separators. 'S/1,028.57' -> 1028.57",
    )
    currency: str = Field(
        "PEN", pattern=r"^[A-Z]{3}$",
        description="ISO 4217. 'S/' -> PEN, 'US$' or '$' -> USD.",
    )
    raw_text: Optional[str] = Field(None, description="Amount exactly as printed.")

    @field_validator("amount")
    @classmethod
    def _two_decimals(cls, v: Decimal) -> Decimal:
        if v.as_tuple().exponent < -2:
            raise ValueError("amount must have at most 2 decimal places")
        return v


class TransactionTimestamp(_Base):
    date: Optional[dt.date] = Field(None, description="ISO date, e.g. 2026-11-27.")
    time: Optional[dt.time] = Field(None, description="24-hour time. '06:15 p. m.' -> 18:15:00.")
    timezone: str = Field("America/Lima", description="IANA zone of the printed time.")
    raw_text: Optional[str] = Field(None, description="Date/time text exactly as printed.")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def iso_datetime(self) -> Optional[dt.datetime]:
        """Timezone-aware datetime; only present when both date and time are known."""
        if self.date is None or self.time is None:
            return None
        return dt.datetime.combine(self.date, self.time, tzinfo=ZoneInfo(self.timezone))


class Party(_Base):
    name: Optional[str] = Field(None, description="Verbatim, including any '*' mask.")
    name_is_masked: bool = Field(False, description="True if the app hid part of the name ('Luis Cre*').")
    name_is_truncated: bool = Field(False, description="True if the name is visibly cut off without a mask.")
    id_document_type: Optional[IdDocumentType] = None
    id_document_number: Optional[str] = Field(None, pattern=r"^[0-9A-Za-z-]+$")
    phone_number: Optional[str] = Field(None, description="Verbatim, e.g. '*** *** 745'.")
    phone_last_digits: Optional[str] = Field(None, pattern=r"^\d{1,4}$")
    network: PaymentNetwork = Field(
        PaymentNetwork.UNKNOWN,
        description="Wallet/network this party uses ('Destino: Plin' -> payee.network = plin).",
    )


class PaymentInstrument(_Base):
    kind: InstrumentKind
    label: Optional[str] = Field(None, description="Verbatim, e.g. 'Mastercard black'.")
    brand: Optional[str] = Field(None, description="Visa, Mastercard, Amex… only if printed.")
    last_digits: Optional[str] = Field(None, pattern=r"^\d{2,4}$", description="'•0254' -> '0254'.")
    provider: Optional[str] = Field(None, description="Wallet or bank name if printed, e.g. 'Yape'.")


class ServiceDetails(_Base):
    provider_name: Optional[str] = Field(None, description="Company billed, e.g. 'Electro Oriente SA'.")
    provider_initials: Optional[str] = Field(
        None, description="Avatar initials when no name is shown ('TA'). Never expand them.",
    )
    service_name: Optional[str] = Field(None, description="Verbatim 'Servicio' value, e.g. 'PAGO DE ENERGIA'.")
    customer_code: Optional[str] = Field(None, description="Account/supply/client code, as a string.")
    customer_code_label: Optional[str] = Field(None, description="Label as printed: 'Código de cliente', 'DNI-RUC-CE'.")
    customer_code_id_type: Optional[IdDocumentType] = Field(
        None, description="Only when the label says it is an ID document (DNI/RUC/CE).",
    )
    account_holder: Optional[Party] = Field(
        None, description="'Titular' / 'Nombre del titular' of the service account.",
    )


class LineItem(_Base):
    description: str
    quantity: Optional[Decimal] = None
    unit: Optional[str] = None
    unit_price: Optional[Money] = None
    line_total: Optional[Money] = None


class TaxLine(_Base):
    name: str = Field(..., description="e.g. 'IGV', 'ISC'.")
    rate_percent: Optional[Decimal] = Field(None, description="18 for 18%.")
    amount: Money


class InvoiceDetails(_Base):
    """Only for real invoices / boletas (SUNAT-style documents)."""
    series_number: Optional[str] = Field(None, description="e.g. 'F001-00012345', 'B002-881'.")
    issuer: Optional[Party] = None
    customer: Optional[Party] = None
    issue_date: Optional[dt.date] = None
    due_date: Optional[dt.date] = None
    line_items: list[LineItem] = Field(default_factory=list)
    subtotal: Optional[Money] = None
    taxes: list[TaxLine] = Field(default_factory=list)


class LabeledValue(_Base):
    label: str = Field(..., description="Label exactly as printed.")
    value: str = Field(..., description="Value exactly as printed.")


class Issue(_Base):
    field: str = Field(..., description="Path to the field, e.g. 'payee.name' or 'amount'.")
    severity: Severity
    message: str


# --------------------------------------------------------------------------- #
# One receipt
# --------------------------------------------------------------------------- #
class ExtractedDocument(_Base):
    document_type: DocumentType
    source_app: Optional[str] = Field(
        None, description="App/bank whose name or logo text is visible ('Yape'). Never inferred from colors.",
    )
    source_app_evidence: Optional[str] = Field(
        None, description="What identified the source app, or why it is unknown.",
    )
    header_text: Optional[str] = Field(None, description="Main title verbatim, e.g. '¡Te Yapearon!'.")
    transaction_type: TransactionType
    direction: Direction
    status: TransactionStatus

    timestamp: TransactionTimestamp

    amount: Optional[Money] = Field(None, description="Main amount paid/sent/received.")
    fee: Optional[Money] = Field(None, description="'Comisión' or similar, when printed (including 0.00).")
    total: Optional[Money] = Field(None, description="Only if a separate total is printed.")

    payer: Optional[Party] = None
    payee: Optional[Party] = Field(
        None, description="Person or merchant receiving money. For service payments use `service`.",
    )
    payment_instrument: Optional[PaymentInstrument] = None
    service: Optional[ServiceDetails] = None
    invoice: Optional[InvoiceDetails] = None

    operation_number: Optional[str] = Field(
        None, description="'Nº de operación' / 'Número de operación', as a string with leading zeros.",
    )
    security_code: Optional[str] = Field(None, pattern=r"^\d{3,6}$", description="Yape 'Código de seguridad'.")
    other_references: list[LabeledValue] = Field(
        default_factory=list, description="Other IDs, e.g. 'Pago por internet: Nº 1775575882997'.",
    )
    message: Optional[str] = Field(None, description="Free-text note/message written by a user, if any.")
    additional_fields: list[LabeledValue] = Field(
        default_factory=list, description="Any visible label/value not mapped elsewhere.",
    )

    issues: list[Issue] = Field(default_factory=list)
    confidence: Confidence

    @model_validator(mode="after")
    def _consistency(self) -> "ExtractedDocument":
        monies = [m for m in (self.amount, self.fee, self.total) if m is not None]
        if len({m.currency for m in monies}) > 1:
            raise ValueError("amount, fee and total must share one currency")

        if self.amount and self.fee and self.total:
            if self.amount.amount + self.fee.amount != self.total.amount:
                if not any(i.field == "total" for i in self.issues):
                    raise ValueError(
                        "amount + fee != total: re-read the figures or add an issue with field='total'"
                    )

        if self.transaction_type == TransactionType.SERVICE_PAYMENT and self.service is None:
            raise ValueError("service_payment requires the `service` block")

        if self.document_type in (DocumentType.INVOICE, DocumentType.SALES_RECEIPT) and self.invoice is None:
            raise ValueError("invoice / sales_receipt requires the `invoice` block")

        return self


# --------------------------------------------------------------------------- #
# Top level: one image
# --------------------------------------------------------------------------- #
class ImageQuality(_Base):
    legibility: Literal["good", "fair", "poor"]
    issues: list[str] = Field(default_factory=list, description="e.g. 'blurred', 'cropped bottom'.")

