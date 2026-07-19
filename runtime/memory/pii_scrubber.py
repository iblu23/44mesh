"""
runtime/memory/pii_scrubber.py
Retrieval-time PII scrubbing for defense in depth.

Optimization from OPTIMIZATION_AUDIT_REPORT.md:
- PII scrubbing: Pre-store only -> Also at retrieval (defense in depth)
- Ensures PII never leaks even if pre-store scrubbing misses something
- Applies to all memory retrieval paths (semantic, episodic, working, graph)
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Pattern, Set, Tuple

from runtime.memory.semantic import MemoryRecord, RetrievalResult

logger = logging.getLogger(__name__)


# =============================================================================
# PII Types & Patterns
# =============================================================================

class PIIType(str, Enum):
    """Types of PII that can be detected."""
    EMAIL = "email"
    PHONE = "phone"
    SSN = "ssn"
    CREDIT_CARD = "credit_card"
    PESEL = "pesel"  # Polish national ID
    IP_ADDRESS = "ip_address"
    PERSON_NAME = "person_name"
    ADDRESS = "address"
    DATE_OF_BIRTH = "date_of_birth"
    MEDICAL_RECORD_NUMBER = "medical_record_number"
    DRIVER_LICENSE = "driver_license"
    PASSPORT = "passport"
    BANK_ACCOUNT = "bank_account"
    IBAN = "iban"
    SWIFT_BIC = "swift_bic"
    CUSTOM = "custom"


@dataclass(frozen=True)
class PIIPattern:
    """A compiled PII detection pattern."""
    pii_type: PIIType
    pattern: Pattern[str]
    replacement: str
    confidence: float = 0.9
    description: str = ""


# =============================================================================
# Built-in PII Patterns
# =============================================================================

def _build_pii_patterns() -> List[PIIPattern]:
    """Build comprehensive PII detection patterns."""
    patterns = [
        # Email addresses
        PIIPattern(
            pii_type=PIIType.EMAIL,
            pattern=re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
            replacement="[EMAIL_REDACTED]",
            confidence=0.99,
            description="Email address",
        ),
        
        # Phone numbers (international and local formats)
        PIIPattern(
            pii_type=PIIType.PHONE,
            pattern=re.compile(
                r"\b(?:\+\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}\b"
            ),
            replacement="[PHONE_REDACTED]",
            confidence=0.9,
            description="Phone number",
        ),
        
        # SSN (XXX-XX-XXXX)
        PIIPattern(
            pii_type=PIIType.SSN,
            pattern=re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
            replacement="[SSN_REDACTED]",
            confidence=0.95,
            description="US Social Security Number",
        ),
        
        # Credit card numbers (16 digits with optional separators)
        PIIPattern(
            pii_type=PIIType.CREDIT_CARD,
            pattern=re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
            replacement="[CARD_REDACTED]",
            confidence=0.85,
            description="Credit card number",
        ),
        
        # Polish PESEL (11 digits)
        PIIPattern(
            pii_type=PIIType.PESEL,
            pattern=re.compile(r"\b\d{11}\b"),
            replacement="[PESEL_REDACTED]",
            confidence=0.7,  # Lower confidence - could be other 11-digit numbers
            description="Polish PESEL number",
        ),
        
        # IP addresses (IPv4)
        PIIPattern(
            pii_type=PIIType.IP_ADDRESS,
            pattern=re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"),
            replacement="[IP_REDACTED]",
            confidence=0.9,
            description="IPv4 address",
        ),
        
        # IPv6 addresses
        PIIPattern(
            pii_type=PIIType.IP_ADDRESS,
            pattern=re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b"),
            replacement="[IP_REDACTED]",
            confidence=0.95,
            description="IPv6 address",
        ),
        
        # Date of birth (various formats)
        PIIPattern(
            pii_type=PIIType.DATE_OF_BIRTH,
            pattern=re.compile(
                r"\b(?:0?[1-9]|[12][0-9]|3[01])[-/\.](?:0?[1-9]|1[0-2])[-/\.](?:19|20)\d{2}\b"
            ),
            replacement="[DOB_REDACTED]",
            confidence=0.75,
            description="Date of birth (DD/MM/YYYY)",
        ),
        
        # Medical record numbers (common formats)
        PIIPattern(
            pii_type=PIIType.MEDICAL_RECORD_NUMBER,
            pattern=re.compile(r"\b(?:MRN|MR|Patient\s*ID)[\s:]*([A-Z0-9]{6,12})\b", re.IGNORECASE),
            replacement="[MRN_REDACTED]",
            confidence=0.8,
            description="Medical record number",
        ),
        
        # Driver's license (generic format)
        PIIPattern(
            pii_type=PIIType.DRIVER_LICENSE,
            pattern=re.compile(r"\b[A-Z]{1,2}\d{6,8}\b"),
            replacement="[DL_REDACTED]",
            confidence=0.6,
            description="Driver's license number",
        ),
        
        # Passport numbers (various countries)
        PIIPattern(
            pii_type=PIIType.PASSPORT,
            pattern=re.compile(r"\b[A-Z]{1,2}\d{6,9}\b"),
            replacement="[PASSPORT_REDACTED]",
            confidence=0.65,
            description="Passport number",
        ),
        
        # IBAN
        PIIPattern(
            pii_type=PIIType.IBAN,
            pattern=re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{4}[A-Z0-9]{7}([A-Z0-9]?){0,16}\b"),
            replacement="[IBAN_REDACTED]",
            confidence=0.9,
            description="International Bank Account Number",
        ),
        
        # SWIFT/BIC
        PIIPattern(
            pii_type=PIIType.SWIFT_BIC,
            pattern=re.compile(r"\b[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?\b"),
            replacement="[SWIFT_REDACTED]",
            confidence=0.8,
            description="SWIFT/BIC code",
        ),
    ]
    return patterns


# =============================================================================
# PII Detection Result
# =============================================================================

@dataclass
class PIIMatch:
    """A detected PII match in text."""
    pii_type: PIIType
    matched_text: str
    start: int
    end: int
    confidence: float
    replacement: str
    description: str = ""


@dataclass
class PIIDetectionResult:
    """Result of PII detection on text."""
    original_text: str
    scrubbed_text: str
    matches: List[PIIMatch]
    has_pii: bool
    
    @property
    def match_count(self) -> int:
        return len(self.matches)
    
    @property
    def pii_types_found(self) -> Set[PIIType]:
        return {m.pii_type for m in self.matches}


# =============================================================================
# PII Scrubber
# =============================================================================

class PIIScrubber:
    """
    PII detection and redaction for memory retrieval.
    
    Provides defense-in-depth by scrubbing at retrieval time,
    in addition to pre-store scrubbing.
    """
    
    def __init__(
        self,
        patterns: Optional[List[PIIPattern]] = None,
        custom_patterns: Optional[Dict[str, Tuple[Pattern[str], str]]] = None,
        min_confidence: float = 0.5,
        enable_logging: bool = False,
    ) -> None:
        self._patterns = patterns or _build_pii_patterns()
        self._custom_patterns = custom_patterns or {}
        self._min_confidence = min_confidence
        self._enable_logging = enable_logging
        
        # Compile custom patterns
        self._compiled_custom: List[PIIPattern] = []
        for name, (pattern, replacement) in self._custom_patterns.items():
            self._compiled_custom.append(PIIPattern(
                pii_type=PIIType.CUSTOM,
                pattern=pattern if isinstance(pattern, re.Pattern) else re.compile(pattern),
                replacement=replacement,
                confidence=0.8,
                description=f"Custom: {name}",
            ))
        
        # All patterns combined
        self._all_patterns = self._patterns + self._compiled_custom
        
        # Stats
        self._stats = {
            "total_scrubs": 0,
            "total_matches": 0,
            "by_type": {},
        }
        self._stats_lock = None
    
    def detect(self, text: str) -> List[PIIMatch]:
        """Detect PII in text without scrubbing."""
        matches = []
        
        for pattern in self._all_patterns:
            for match in pattern.pattern.finditer(text):
                if pattern.confidence >= self._min_confidence:
                    pii_match = PIIMatch(
                        pii_type=pattern.pii_type,
                        matched_text=match.group(),
                        start=match.start(),
                        end=match.end(),
                        confidence=pattern.confidence,
                        replacement=pattern.replacement,
                        description=pattern.description,
                    )
                    matches.append(pii_match)
        
        # Sort by position
        matches.sort(key=lambda m: m.start)
        return matches
    
    def scrub(self, text: str) -> PIIDetectionResult:
        """Scrub PII from text, returning detailed result."""
        if not text:
            return PIIDetectionResult(
                original_text=text,
                scrubbed_text=text,
                matches=[],
                has_pii=False,
            )
        
        matches = self.detect(text)
        
        if not matches:
            return PIIDetectionResult(
                original_text=text,
                scrubbed_text=text,
                matches=[],
                has_pii=False,
            )
        
        # Build scrubbed text by replacing matches
        # Process in reverse order to maintain positions
        scrubbed = text
        for match in reversed(matches):
            scrubbed = scrubbed[:match.start] + match.replacement + scrubbed[match.end:]
        
        # Update stats
        self._stats["total_scrubs"] += 1
        self._stats["total_matches"] += len(matches)
        for match in matches:
            t = match.pii_type.value
            self._stats["by_type"][t] = self._stats["by_type"].get(t, 0) + 1
        
        if self._enable_logging and matches:
            logger.warning(
                f"PII detected and scrubbed: {len(matches)} matches - "
                f"types: {', '.join(m.pii_type.value for m in matches)}"
            )
        
        return PIIDetectionResult(
            original_text=text,
            scrubbed_text=scrubbed,
            matches=matches,
            has_pii=True,
        )
    
    def scrub_simple(self, text: str) -> str:
        """Simple scrub returning only the cleaned text."""
        return self.scrub(text).scrubbed_text
    
    def scrub_record(self, record: MemoryRecord) -> MemoryRecord:
        """Scrub PII from a memory record, returning new record."""
        result = self.scrub(record.content)
        
        if not result.has_pii:
            return record
        
        # Create new record with scrubbed content
        return MemoryRecord(
            record_id=record.record_id,
            content=result.scrubbed_text,
            content_type=record.content_type,
            embedding=record.embedding,
            metadata={**record.metadata, "pii_scrubbed": True, "pii_matches": len(result.matches)},
            created_at=record.created_at,
            accessed_at=record.accessed_at,
            access_count=record.access_count,
            importance_score=record.importance_score,
            expires_at=record.expires_at,
            tags=record.tags,
            source=record.source,
            correlation_id=record.correlation_id,
        )
    
    def scrub_retrieval_result(self, result: RetrievalResult) -> RetrievalResult:
        """Scrub PII from a retrieval result."""
        scrubbed_record = self.scrub_record(result.record)
        return RetrievalResult(
            record=scrubbed_record,
            similarity_score=result.similarity_score,
            rank=result.rank,
        )
    
    def scrub_retrieval_results(self, results: List[RetrievalResult]) -> List[RetrievalResult]:
        """Scrub PII from multiple retrieval results."""
        return [self.scrub_retrieval_result(r) for r in results]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get scrubber statistics."""
        return {
            "total_scrubs": self._stats["total_scrubs"],
            "total_matches": self._stats["total_matches"],
            "by_type": self._stats["by_type"],
            "patterns_loaded": len(self._all_patterns),
            "min_confidence": self._min_confidence,
        }
    
    def reset_stats(self) -> None:
        """Reset statistics."""
        self._stats = {
            "total_scrubs": 0,
            "total_matches": 0,
            "by_type": {},
        }


# =============================================================================
# Specialized Scrubbers
# =============================================================================

class MedicalPIIScrubber(PIIScrubber):
    """Enhanced PII scrubber for medical/healthcare contexts."""
    
    def __init__(self, **kwargs) -> None:
        # Add medical-specific patterns
        medical_patterns = [
            PIIPattern(
                pii_type=PIIType.MEDICAL_RECORD_NUMBER,
                pattern=re.compile(r"\b(?:MRN|MR|Patient\s*ID|Chart\s*#)[\s:]*([A-Z0-9]{6,15})\b", re.IGNORECASE),
                replacement="[MEDICAL_ID_REDACTED]",
                confidence=0.9,
                description="Medical record number with prefix",
            ),
            PIIPattern(
                pii_type=PIIType.MEDICAL_RECORD_NUMBER,
                pattern=re.compile(r"\b(?:NHS|NHS\s*Number)[\s:]*(\d{3}[\s-]?\d{3}[\s-]?\d{4})\b", re.IGNORECASE),
                replacement="[NHS_NUMBER_REDACTED]",
                confidence=0.95,
                description="UK NHS number",
            ),
            PIIPattern(
                pii_type=PIIType.PERSON_NAME,
                pattern=re.compile(r"\b(?:Dr\.|Doctor|Physician|Nurse)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b"),
                replacement="[DOCTOR_NAME_REDACTED]",
                confidence=0.8,
                description="Healthcare provider name",
            ),
            PIIPattern(
                pii_type=PIIType.DATE_OF_BIRTH,
                pattern=re.compile(r"\b(?:DOB|Date\s*of\s*Birth|Born)[\s:]*(\d{1,2}[-/\.]\d{1,2}[-/\.]\d{2,4})\b", re.IGNORECASE),
                replacement="[DOB_REDACTED]",
                confidence=0.9,
                description="Date of birth with label",
            ),
        ]
        
        super().__init__(patterns=medical_patterns + _build_pii_patterns(), **kwargs)


class FinancialPIIScrubber(PIIScrubber):
    """Enhanced PII scrubber for financial contexts."""
    
    def __init__(self, **kwargs) -> None:
        financial_patterns = [
            PIIPattern(
                pii_type=PIIType.CREDIT_CARD,
                pattern=re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
                replacement="[CARD_REDACTED]",
                confidence=0.9,
                description="Credit card number",
            ),
            PIIPattern(
                pii_type=PIIType.BANK_ACCOUNT,
                pattern=re.compile(r"\b(?:Account|Acct|Routing)[\s:]*(\d{8,17})\b", re.IGNORECASE),
                replacement="[ACCOUNT_REDACTED]",
                confidence=0.85,
                description="Bank account number",
            ),
            PIIPattern(
                pii_type=PIIType.IBAN,
                pattern=re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{4}[A-Z0-9]{7}([A-Z0-9]?){0,16}\b"),
                replacement="[IBAN_REDACTED]",
                confidence=0.95,
                description="IBAN",
            ),
            PIIPattern(
                pii_type=PIIType.SWIFT_BIC,
                pattern=re.compile(r"\b[A-Z]{6}[A-Z0-9]{2}([A-Z0-9]{3})?\b"),
                replacement="[SWIFT_REDACTED]",
                confidence=0.9,
                description="SWIFT/BIC code",
            ),
        ]
        
        super().__init__(patterns=financial_patterns + _build_pii_patterns(), **kwargs)


# =============================================================================
# Retrieval Pipeline Integration
# =============================================================================

class PIISafeRetriever:
    """
    Wrapper that adds PII scrubbing to any retrieval operation.
    
    Usage:
        retriever = PIISafeRetriever(semantic_index, scrubber=MedicalPIIScrubber())
        results = retriever.search("patient diagnosis", top_k=10)
    """
    
    def __init__(
        self,
        retriever: Any,  # Any object with search/retrieve methods
        scrubber: Optional[PIIScrubber] = None,
        scrub_metadata: bool = True,
    ) -> None:
        self._retriever = retriever
        self._scrubber = scrubber or PIIScrubber()
        self._scrub_metadata = scrub_metadata
    
    def search(self, query: str, **kwargs) -> List[RetrievalResult]:
        """Search with PII scrubbing."""
        results = self._retriever.search(query, **kwargs)
        return self._scrubber.scrub_retrieval_results(results)
    
    def retrieve(self, query: str, **kwargs) -> List[RetrievalResult]:
        """Retrieve with PII scrubbing."""
        results = self._retriever.retrieve(query, **kwargs)
        return self._scrubber.scrub_retrieval_results(results)
    
    def __getattr__(self, name: str) -> Any:
        """Delegate other methods to underlying retriever."""
        return getattr(self._retriever, name)


# =============================================================================
# Convenience Functions
# =============================================================================

_default_scrubber: Optional[PIIScrubber] = None
_medical_scrubber: Optional[MedicalPIIScrubber] = None
_financial_scrubber: Optional[FinancialPIIScrubber] = None


def get_default_scrubber() -> PIIScrubber:
    """Get or create default PII scrubber."""
    global _default_scrubber
    if _default_scrubber is None:
        _default_scrubber = PIIScrubber()
    return _default_scrubber


def get_medical_scrubber() -> MedicalPIIScrubber:
    """Get or create medical PII scrubber."""
    global _medical_scrubber
    if _medical_scrubber is None:
        _medical_scrubber = MedicalPIIScrubber()
    return _medical_scrubber


def get_financial_scrubber() -> FinancialPIIScrubber:
    """Get or create financial PII scrubber."""
    global _financial_scrubber
    if _financial_scrubber is None:
        _financial_scrubber = FinancialPIIScrubber()
    return _financial_scrubber


def scrub_text(text: str, context: str = "general") -> str:
    """Convenience function to scrub text with appropriate scrubber."""
    if context == "medical":
        return get_medical_scrubber().scrub_simple(text)
    elif context == "financial":
        return get_financial_scrubber().scrub_simple(text)
    else:
        return get_default_scrubber().scrub_simple(text)


def detect_pii(text: str, context: str = "general") -> List[PIIMatch]:
    """Convenience function to detect PII without scrubbing."""
    if context == "medical":
        return get_medical_scrubber().detect(text)
    elif context == "financial":
        return get_financial_scrubber().detect(text)
    else:
        return get_default_scrubber().detect(text)