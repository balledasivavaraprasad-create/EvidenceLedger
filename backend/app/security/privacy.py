import re
import time
from functools import lru_cache
from typing import Any, cast

import spacy
from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer, RecognizerRegistry
from presidio_analyzer.nlp_engine import SpacyNlpEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig
from pydantic import Field

from app.models.common import StrictModel
from app.security.secrets import SecretRedactor, get_secret_redactor

# Scientific identifiers & units that MUST NEVER be masked as PII
_SCIENTIFIC_ALLOWLIST_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b10\.\d{4,9}/[-._;()/:A-Za-z0-9]+\b"),  # DOI
    re.compile(r"\bPMID[:\s]*\d{5,9}\b", re.IGNORECASE),
    re.compile(r"\bPMC\d{5,9}\b", re.IGNORECASE),
    re.compile(r"\barXiv[:\s]*\d{4}\.\d{4,5}(?:v\d+)?\b", re.IGNORECASE),
    re.compile(r"\bNCT\d{8}\b", re.IGNORECASE),
]

# Verhoeff tables for Indian Aadhaar checksum validation
_VERHOEFF_D = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
    [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
    [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
    [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
    [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
    [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
    [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
    [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
    [9, 8, 7, 6, 5, 4, 3, 2, 1, 0],
]
_VERHOEFF_P = [
    [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
    [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
    [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
    [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
    [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
    [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
    [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
    [7, 0, 4, 6, 9, 1, 3, 2, 5, 8],
]


def is_valid_verhoeff(digits: str) -> bool:
    """Validate 12-digit Aadhaar checksum using Verhoeff algorithm."""
    cleaned = re.sub(r"[\s-]", "", digits)
    if len(cleaned) != 12 or not cleaned.isdigit() or cleaned[0] in {"0", "1"}:
        return False
    c = 0
    for idx, ch in enumerate(reversed(cleaned)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[idx % 8][int(ch)]]
    return c == 0


class _BlankEnNlpEngine(SpacyNlpEngine):
    """Lightweight spaCy blank English NLP engine requiring zero external model downloads."""

    def load(self) -> None:
        self.nlp = {"en": spacy.blank("en")}


class _AadhaarRecognizer(PatternRecognizer):
    """Custom Presidio recognizer for Indian Aadhaar numbers with Verhoeff checksum."""

    def __init__(self) -> None:
        patterns = [
            Pattern(
                name="aadhaar_12_digit",
                regex=r"\b[2-9]\d{3}[\s-]?\d{4}[\s-]?\d{4}\b",
                score=0.85,
            )
        ]
        super().__init__(
            supported_entity="IN_AADHAAR",
            patterns=patterns,
            context=["aadhaar", "uidai", "uid", "aadhar"],
        )

    def validate_result(self, pattern_text: str) -> bool:
        return is_valid_verhoeff(pattern_text)


def _build_presidio_engines() -> tuple[AnalyzerEngine, AnonymizerEngine, bool]:
    ner_model_loaded = False
    try:
        nlp_engine: SpacyNlpEngine = SpacyNlpEngine(
            models=[{"lang_code": "en", "model_name": "en_core_web_sm"}]
        )
        nlp_engine.load()
        ner_model_loaded = True
    except Exception:
        nlp_engine = _BlankEnNlpEngine()
        nlp_engine.load()

    registry = RecognizerRegistry()
    registry.load_predefined_recognizers(languages=["en"], nlp_engine=nlp_engine)
    # Remove noisy recognizers that false-positive on scientific numbers/IDs
    for noisy in ("UK_NHS", "US_BANK_NUMBER", "US_DRIVER_LICENSE", "URL", "DATE_TIME"):
        try:
            registry.remove_recognizer(noisy)
        except KeyError:
            # Recognizer already absent in this Presidio registry version
            continue

    pan_rec = PatternRecognizer(
        supported_entity="IN_PAN",
        patterns=[Pattern(name="in_pan", regex=r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", score=0.85)],
        context=["pan", "income tax", "permanent account"],
    )
    in_phone_rec = PatternRecognizer(
        supported_entity="IN_PHONE",
        patterns=[
            Pattern(name="in_phone", regex=r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)", score=0.65)
        ],
        context=["phone", "mobile", "contact", "call", "whatsapp"],
    )
    intl_phone_rec = PatternRecognizer(
        supported_entity="PHONE_NUMBER",
        patterns=[
            Pattern(
                name="intl_phone_paren",
                regex=r"(?<!\d)(?:\+\d{1,3}[\s-]?)?\(\d{3}\)[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)",
                score=0.70,
            )
        ],
        context=["phone", "mobile", "contact", "call", "reach"],
    )
    registry.add_recognizer(_AadhaarRecognizer())
    registry.add_recognizer(pan_rec)
    registry.add_recognizer(in_phone_rec)
    registry.add_recognizer(intl_phone_rec)

    analyzer = AnalyzerEngine(
        nlp_engine=nlp_engine,
        registry=registry,
        supported_languages=["en"],
    )
    anonymizer = AnonymizerEngine()
    return analyzer, anonymizer, ner_model_loaded


class PrivacySanitizationResult(StrictModel):
    """Result of secret redaction + context-aware Presidio PII masking."""

    sanitized_text: str
    entity_counts: dict[str, int] = Field(default_factory=dict)
    secret_types: list[str] = Field(default_factory=list)
    latency_ms: float = 0.0

    @property
    def entity_types(self) -> list[str]:
        return sorted(set(self.entity_counts.keys()) | set(self.secret_types))


_BIBLIOGRAPHIC_LINE_RE = re.compile(
    r"\b(?:et\s+al\.|authors?:|cited\s+by|published\s+in|preprint|proceedings)\b",
    re.IGNORECASE,
)


class PrivacyProtectionService:
    """Central privacy service reusing loaded Presidio models & protecting scientific spans."""

    _PATTERN_ENTITIES = [
        "EMAIL_ADDRESS",
        "PHONE_NUMBER",
        "CREDIT_CARD",
        "IBAN_CODE",
        "IP_ADDRESS",
        "US_SSN",
        "IN_AADHAAR",
        "IN_PAN",
        "IN_PHONE",
    ]
    _NER_ENTITIES = [
        "PERSON",
        "LOCATION",
    ]
    _TARGET_ENTITIES = _PATTERN_ENTITIES + _NER_ENTITIES

    def __init__(self, *, secret_redactor: SecretRedactor | None = None) -> None:
        self._secrets = secret_redactor or get_secret_redactor()
        self._analyzer, self._anonymizer, self.ner_model_loaded = _build_presidio_engines()
        # Pre-warm tldextract / phonenumbers / spaCy NER / regex compilation once at init
        self.sanitize("warmup@example.com", include_ner=self.ner_model_loaded)

    def _protected_spans(self, text: str) -> list[tuple[int, int]]:
        spans: list[tuple[int, int]] = []
        for pat in _SCIENTIFIC_ALLOWLIST_PATTERNS:
            for m in pat.finditer(text):
                spans.append((m.start(), m.end()))
        return spans

    @staticmethod
    def _is_bibliographic_context(text: str, start: int, end: int) -> bool:
        window_start = max(0, start - 32)
        window_end = min(len(text), end + 32)
        return bool(_BIBLIOGRAPHIC_LINE_RE.search(text[window_start:window_end]))

    def sanitize(self, text: str, *, include_ner: bool = True) -> PrivacySanitizationResult:
        """Redact secrets first, then mask PII via Presidio while preserving scientific IDs."""
        if not text:
            return PrivacySanitizationResult(sanitized_text="")

        t0 = time.perf_counter()
        sec_res = self._secrets.redact(text)
        cleaned = sec_res.redacted_text
        protected = self._protected_spans(cleaned)
        target_entities = (
            self._TARGET_ENTITIES
            if (include_ner and self.ner_model_loaded)
            else self._PATTERN_ENTITIES
        )

        raw_results = self._analyzer.analyze(
            text=cleaned,
            language="en",
            entities=target_entities,
            score_threshold=0.55,
        )
        filtered = [
            r
            for r in raw_results
            if not any(r.start < p_end and r.end > p_start for p_start, p_end in protected)
            and not (
                r.entity_type in self._NER_ENTITIES
                and self._is_bibliographic_context(cleaned, r.start, r.end)
            )
        ]

        counts: dict[str, int] = {}
        if filtered:
            operators = {
                ent: OperatorConfig("replace", {"new_value": f"<{ent}>"})
                for ent in target_entities
            }
            cleaned = self._anonymizer.anonymize(
                text=cleaned,
                analyzer_results=cast(Any, filtered),
                operators=operators,
            ).text
            for r in filtered:
                counts[r.entity_type] = counts.get(r.entity_type, 0) + 1

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        return PrivacySanitizationResult(
            sanitized_text=cleaned,
            entity_counts=counts,
            secret_types=sec_res.secret_types,
            latency_ms=latency_ms,
        )


@lru_cache
def get_privacy_service() -> PrivacyProtectionService:
    """Return cached singleton PrivacyProtectionService so Presidio initializes once."""
    return PrivacyProtectionService()
