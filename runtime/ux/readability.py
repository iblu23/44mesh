"""
runtime/ux/readability.py
Readability analysis with Flesch-Kincaid, E-E-A-T signals, and medical disclaimer detection.

System 11: UX Polish Engine
"""

from __future__ import annotations

import re
import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


@dataclass
class ReadabilityMetrics:
    """Comprehensive readability metrics."""

    flesch_kincaid_grade: float
    flesch_reading_ease: float
    gunning_fog_index: float
    smog_index: float
    coleman_liau_index: float
    automated_readability_index: float
    average_sentence_length: float
    average_syllables_per_word: float
    complex_word_ratio: float
    word_count: int
    sentence_count: int
    paragraph_count: int


@dataclass
class EATSignals:
    """E-E-A-T (Experience, Expertise, Authoritativeness, Trustworthiness) signals."""

    author_bio_present: bool
    author_credentials: List[str]
    publication_date_present: bool
    last_updated_present: bool
    citations_count: int
    external_authoritative_links: int
    medical_disclaimer_present: bool
    medical_disclaimer_quality: str  # none, basic, comprehensive
    expertise_signals: List[str]
    experience_signals: List[str]
    authority_signals: List[str]
    trustworthiness_signals: List[str]
    overall_eat_score: float  # 0-100


@dataclass
class MedicalContentFlags:
    """Medical content safety flags."""

    has_medical_claims: bool
    has_guarantee_language: bool
    has_diagnosis_language: bool
    has_treatment_recommendation: bool
    missing_disclaimer: bool
    disclaimer_position: str  # top, bottom, inline, none
    risk_level: str  # low, medium, high, critical
    flagged_phrases: List[str]


@dataclass
class ReadabilityReport:
    """Complete readability and content quality report."""

    metrics: ReadabilityMetrics
    eat_signals: EATSignals
    medical_flags: MedicalContentFlags
    readability_score: float  # 0-100 composite
    content_quality_score: float  # 0-100
    recommendations: List[str]


# Flesch-Kincaid syllable counting (simplified but effective)
SYLLABLE_CACHE: Dict[str, int] = {}

COMMON_SYLLABLES = {
    'the': 1, 'and': 1, 'for': 1, 'are': 1, 'but': 1, 'not': 1, 'you': 1,
    'all': 1, 'can': 1, 'had': 1, 'her': 1, 'was': 1, 'one': 1, 'our': 1,
    'out': 1, 'day': 1, 'get': 1, 'has': 1, 'him': 1, 'his': 1, 'how': 1,
    'man': 1, 'new': 1, 'now': 1, 'old': 1, 'see': 1, 'two': 1, 'way': 1,
    'who': 1, 'boy': 1, 'did': 1, 'its': 1, 'let': 1, 'put': 1, 'say': 1,
    'she': 1, 'too': 1, 'use': 1,
}

MEDICAL_DISCLAIMER_PATTERNS = [
    r'(?i)not\s+(?:a\s+)?medical\s+(?:advice|professional|doctor|physician)',
    r'(?i)does\s+not\s+constitute\s+medical\s+advice',
    r'(?i)for\s+(?:informational|educational)\s+purposes\s+only',
    r'(?i)consult\s+(?:a\s+)?(?:qualified\s+)?(?:healthcare|medical)\s+(?:professional|provider|doctor|physician)',
    r'(?i)seek\s+(?:the\s+)?advice\s+of\s+(?:your\s+)?(?:physician|doctor|healthcare\s+provider)',
    r'(?i)not\s+intended\s+to\s+(?:diagnose|treat|cure|prevent)\s+(?:any\s+)?(?:disease|condition|illness)',
    r'(?i)medical\s+disclaimer',
    r'(?i)health\s+disclaimer',
]

GUARANTEE_PATTERNS = [
    r'(?i)\bguarantee[sd]?\b',
    r'(?i)\bpromise[sd]?\b',
    r'(?i)\bassure[sd]?\b',
    r'(?i)\bwill\s+(?:definitely|certainly|absolutely)\b',
    r'(?i)\b100%\s+(?:effective|success|guaranteed)\b',
    r'(?i)\bproven\s+to\s+(?:work|cure|heal)\b',
]

DIAGNOSIS_PATTERNS = [
    r'(?i)\byou\s+(?:have|are\s+suffering\s+from)\b',
    r'(?i)\byour\s+(?:condition|diagnosis)\s+is\b',
    r'(?i)\bthis\s+(?:means|indicates)\s+you\s+(?:have|are)\b',
    r'(?i)\bsymptoms\s+(?:suggest|indicate|mean)\s+(?:you\s+)?(?:have|are)\b',
]

TREATMENT_RECOMMENDATION_PATTERNS = [
    r'(?i)\b(?:should|must|need\s+to)\s+(?:take|use|apply)\b',
    r'(?i)\brecommend\s+(?:taking|using|applying)\b',
    r'(?i)\bprescribe[sd]?\b',
    r'(?i)\btreatment\s+(?:plan|regimen|protocol)\b',
]

EXPERTISE_KEYWORDS = {
    'medical': ['md', 'phd', 'doctor', 'physician', 'surgeon', 'specialist', 'board-certified', 'fellowship', 'residency'],
    'credentials': ['certified', 'licensed', 'accredited', 'qualified', 'expert', 'authority'],
    'experience': ['years of experience', 'practicing since', 'treated over', 'performed over', 'published'],
    'institutional': ['hospital', 'clinic', 'university', 'medical center', 'institute', 'association'],
}

EXPERIENCE_KEYWORDS = {
    'personal': ['i experienced', 'my experience', 'i went through', 'personally', 'firsthand'],
    'patient': ['patient story', 'patient experience', 'testimonial', 'case study', 'recovery journey'],
}

AUTHORITY_KEYWORDS = {
    'citations': ['study', 'research', 'journal', 'pubmed', 'doi', 'clinical trial', 'meta-analysis'],
    'guidelines': ['guideline', 'protocol', 'standard of care', 'best practice', 'recommendation'],
    'affiliations': ['american', 'british', 'european', 'international', 'society', 'academy', 'college', 'board'],
}

TRUSTWORTHINESS_KEYWORDS = {
    'transparency': ['disclosure', 'conflict of interest', 'funding', 'sponsored', 'affiliate'],
    'currency': ['updated', 'reviewed', 'current as of', 'last reviewed', 'evidence-based'],
    'balance': ['risks', 'benefits', 'alternatives', 'limitations', 'side effects', 'complications'],
}


def count_syllables(word: str) -> int:
    """Count syllables in a word using heuristic."""
    word = word.lower().strip()

    if word in SYLLABLE_CACHE:
        return SYLLABLE_CACHE[word]

    if word in COMMON_SYLLABLES:
        SYLLABLE_CACHE[word] = COMMON_SYLLABLES[word]
        return COMMON_SYLLABLES[word]

    # Remove non-alphabetic
    word = re.sub(r'[^a-z]', '', word)
    if not word:
        return 0

    # Count vowel groups
    vowels = 'aeiouy'
    count = 0
    prev_was_vowel = False

    for char in word:
        is_vowel = char in vowels
        if is_vowel and not prev_was_vowel:
            count += 1
        prev_was_vowel = is_vowel

    # Adjust for silent e
    if word.endswith('e') and count > 1:
        count -= 1

    # Minimum 1 syllable
    count = max(1, count)

    SYLLABLE_CACHE[word] = count
    return count


def count_complex_words(words: List[str]) -> int:
    """Count words with 3+ syllables."""
    return sum(1 for w in words if count_syllables(w) >= 3)


class ReadabilityAnalyzer:
    """
    Comprehensive readability and content quality analyzer.

    Features:
    - Multiple readability formulas (Flesch-Kincaid, Gunning Fog, SMOG, etc.)
    - E-E-A-T signal detection
    - Medical content safety analysis
    - Content quality scoring
    """

    def __init__(self) -> None:
        self._sentence_splitter = re.compile(r'(?<=[.!?])\s+(?=[A-Z])')
        self._paragraph_splitter = re.compile(r'\n\s*\n')

    def analyze(
        self,
        content: str,
        html_content: Optional[str] = None,
        url: Optional[str] = None,
    ) -> Result[ReadabilityReport, Exception]:
        """
        Perform comprehensive readability analysis.

        Args:
            content: Plain text content
            html_content: Optional HTML for structural analysis
            url: Optional URL for context
        """
        try:
            # Extract clean text
            text = self._clean_text(content)

            # Calculate readability metrics
            metrics = self._calculate_metrics(text)

            # Analyze E-E-A-T signals
            eat_signals = self._analyze_eat_signals(text, html_content or "")

            # Check medical content safety
            medical_flags = self._analyze_medical_content(text, html_content or "")

            # Calculate composite scores
            readability_score = self._calculate_readability_score(metrics)
            content_quality_score = self._calculate_content_quality_score(
                metrics, eat_signals, medical_flags
            )

            # Generate recommendations
            recommendations = self._generate_recommendations(
                metrics, eat_signals, medical_flags
            )

            return Result.ok(
                ReadabilityReport(
                    metrics=metrics,
                    eat_signals=eat_signals,
                    medical_flags=medical_flags,
                    readability_score=readability_score,
                    content_quality_score=content_quality_score,
                    recommendations=recommendations,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _clean_text(self, content: str) -> str:
        """Clean HTML and normalize text."""
        # Remove HTML tags
        text = re.sub(r'<[^>]+>', ' ', content)
        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def _calculate_metrics(self, text: str) -> ReadabilityMetrics:
        """Calculate all readability metrics."""
        # Split into sentences
        sentences = self._sentence_splitter.split(text)
        sentences = [s.strip() for s in sentences if s.strip()]
        sentence_count = max(1, len(sentences))

        # Split into words
        words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
        word_count = len(words)

        # Count syllables
        total_syllables = sum(count_syllables(w) for w in words)
        avg_syllables = total_syllables / word_count if word_count > 0 else 0

        # Count complex words (3+ syllables)
        complex_words = count_complex_words(words)
        complex_word_ratio = complex_words / word_count if word_count > 0 else 0

        # Average sentence length
        avg_sentence_length = word_count / sentence_count

        # Paragraphs
        paragraphs = self._paragraph_splitter.split(text)
        paragraph_count = len([p for p in paragraphs if p.strip()])

        # Flesch Reading Ease: 206.835 - 1.015 * (words/sentences) - 84.6 * (syllables/words)
        flesch_reading_ease = 206.835 - 1.015 * avg_sentence_length - 84.6 * avg_syllables

        # Flesch-Kincaid Grade Level: 0.39 * (words/sentences) + 11.8 * (syllables/words) - 15.59
        flesch_kincaid_grade = 0.39 * avg_sentence_length + 11.8 * avg_syllables - 15.59

        # Gunning Fog Index: 0.4 * ((words/sentences) + 100 * (complex_words/words))
        gunning_fog = 0.4 * (avg_sentence_length + 100 * complex_word_ratio)

        # SMOG Index: 1.043 * sqrt(complex_words * (30/sentences)) + 3.1291
        smog = 1.043 * math.sqrt(complex_words * (30 / sentence_count)) + 3.1291

        # Coleman-Liau Index: 0.0588 * (letters/words * 100) - 0.296 * (sentences/words * 100) - 15.8
        letters = sum(len(w) for w in words)
        coleman_liau = 0.0588 * (letters / word_count * 100) - 0.296 * (sentence_count / word_count * 100) - 15.8

        # Automated Readability Index: 4.71 * (chars/words) + 0.5 * (words/sentences) - 21.43
        ari = 4.71 * (letters / word_count) + 0.5 * avg_sentence_length - 21.43

        return ReadabilityMetrics(
            flesch_kincaid_grade=round(flesch_kincaid_grade, 1),
            flesch_reading_ease=round(flesch_reading_ease, 1),
            gunning_fog_index=round(gunning_fog, 1),
            smog_index=round(smog, 1),
            coleman_liau_index=round(coleman_liau, 1),
            automated_readability_index=round(ari, 1),
            average_sentence_length=round(avg_sentence_length, 1),
            average_syllables_per_word=round(avg_syllables, 2),
            complex_word_ratio=round(complex_word_ratio, 3),
            word_count=word_count,
            sentence_count=sentence_count,
            paragraph_count=paragraph_count,
        )

    def _analyze_eat_signals(
        self,
        text: str,
        html: str,
    ) -> EATSignals:
        """Analyze E-E-A-T signals in content."""
        text_lower = text.lower()

        # Author signals
        author_bio_present = bool(re.search(r'(?i)(author|by\s+\w+|written\s+by)', html))
        author_credentials = []
        for category, keywords in EXPERTISE_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    author_credentials.append(kw)

        # Publication dates
        publication_date_present = bool(re.search(r'\d{4}[-/]\d{2}[-/]\d{2}', text))
        last_updated_present = bool(re.search(r'(?i)(updated|revised|reviewed)\s+(?:on|as\s+of)\s+\d', text))

        # Citations
        citations_count = len(re.findall(r'(?i)(?:study|research|journal|pubmed|doi|clinical\s+trial)', text))

        # External authoritative links
        external_authoritative_links = len(re.findall(
            r'(?i)href=["\']https?://(?:pubmed|ncbi|nih|who|cdc|fda|mayoclinic|webmd|healthline|medlineplus)',
            html
        ))

        # Medical disclaimer
        medical_disclaimer_present = False
        medical_disclaimer_quality = "none"
        for pattern in MEDICAL_DISCLAIMER_PATTERNS:
            if re.search(pattern, text):
                medical_disclaimer_present = True
                # Check quality
                if len(re.findall(pattern, text)) >= 2:
                    medical_disclaimer_quality = "comprehensive"
                else:
                    medical_disclaimer_quality = "basic"
                break

        # Categorize signals
        expertise_signals = []
        experience_signals = []
        authority_signals = []
        trustworthiness_signals = []

        for category, keywords in EXPERTISE_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    expertise_signals.append(kw)

        for category, keywords in EXPERIENCE_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    experience_signals.append(kw)

        for category, keywords in AUTHORITY_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    authority_signals.append(kw)

        for category, keywords in TRUSTWORTHINESS_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    trustworthiness_signals.append(kw)

        # Calculate overall E-E-A-T score
        eat_score = min(100, (
            len(expertise_signals) * 5 +
            len(experience_signals) * 4 +
            len(authority_signals) * 6 +
            len(trustworthiness_signals) * 5 +
            (10 if author_bio_present else 0) +
            (10 if publication_date_present else 0) +
            (10 if last_updated_present else 0) +
            min(20, citations_count * 2) +
            min(15, external_authoritative_links * 3) +
            (15 if medical_disclaimer_quality == "comprehensive" else
             10 if medical_disclaimer_quality == "basic" else 0)
        ))

        return EATSignals(
            author_bio_present=author_bio_present,
            author_credentials=author_credentials[:10],
            publication_date_present=publication_date_present,
            last_updated_present=last_updated_present,
            citations_count=citations_count,
            external_authoritative_links=external_authoritative_links,
            medical_disclaimer_present=medical_disclaimer_present,
            medical_disclaimer_quality=medical_disclaimer_quality,
            expertise_signals=expertise_signals[:10],
            experience_signals=experience_signals[:10],
            authority_signals=authority_signals[:10],
            trustworthiness_signals=trustworthiness_signals[:10],
            overall_eat_score=round(eat_score, 1),
        )

    def _analyze_medical_content(
        self,
        text: str,
        html: str,
    ) -> MedicalContentFlags:
        """Analyze medical content for safety flags."""
        text_lower = text.lower()

        # Check for medical claims
        has_medical_claims = bool(re.search(r'(?i)\b(?:cure|heal|treat|prevent|diagnose)\b', text))

        # Check for guarantee language
        has_guarantee_language = any(re.search(p, text) for p in GUARANTEE_PATTERNS)

        # Check for diagnosis language
        has_diagnosis_language = any(re.search(p, text) for p in DIAGNOSIS_PATTERNS)

        # Check for treatment recommendations
        has_treatment_recommendation = any(re.search(p, text) for p in TREATMENT_RECOMMENDATION_PATTERNS)

        # Check disclaimer
        medical_disclaimer_present = any(re.search(p, text) for p in MEDICAL_DISCLAIMER_PATTERNS)
        missing_disclaimer = has_medical_claims and not medical_disclaimer_present

        # Find disclaimer position
        disclaimer_position = "none"
        if medical_disclaimer_present:
            first_match = min(
                (m.start() for p in MEDICAL_DISCLAIMER_PATTERNS for m in re.finditer(p, text)),
                default=-1
            )
            if first_match >= 0:
                relative_pos = first_match / len(text) if text else 0
                if relative_pos < 0.1:
                    disclaimer_position = "top"
                elif relative_pos > 0.9:
                    disclaimer_position = "bottom"
                else:
                    disclaimer_position = "inline"

        # Collect flagged phrases
        flagged_phrases = []
        for pattern in GUARANTEE_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            flagged_phrases.extend(matches)
        for pattern in DIAGNOSIS_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            flagged_phrases.extend(matches)
        for pattern in TREATMENT_RECOMMENDATION_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            flagged_phrases.extend(matches)

        # Determine risk level
        risk_factors = sum([
            has_guarantee_language,
            has_diagnosis_language,
            has_treatment_recommendation,
            missing_disclaimer,
        ])

        if risk_factors >= 3:
            risk_level = "critical"
        elif risk_factors == 2:
            risk_level = "high"
        elif risk_factors == 1:
            risk_level = "medium"
        else:
            risk_level = "low"

        return MedicalContentFlags(
            has_medical_claims=has_medical_claims,
            has_guarantee_language=has_guarantee_language,
            has_diagnosis_language=has_diagnosis_language,
            has_treatment_recommendation=has_treatment_recommendation,
            missing_disclaimer=missing_disclaimer,
            disclaimer_position=disclaimer_position,
            risk_level=risk_level,
            flagged_phrases=flagged_phrases[:20],
        )

    def _calculate_readability_score(self, metrics: ReadabilityMetrics) -> float:
        """Calculate composite readability score (0-100)."""
        # Target: Flesch Reading Ease 60-70, Grade level 8-10
        score = 100

        # Flesch Reading Ease (ideal: 60-70)
        if metrics.flesch_reading_ease >= 60:
            score += 0
        elif metrics.flesch_reading_ease >= 50:
            score -= 10
        elif metrics.flesch_reading_ease >= 30:
            score -= 20
        else:
            score -= 30

        # Flesch-Kincaid Grade (ideal: 8-10)
        if 8 <= metrics.flesch_kincaid_grade <= 10:
            score += 0
        elif 6 <= metrics.flesch_kincaid_grade <= 12:
            score -= 5
        else:
            score -= 15

        # Sentence length (ideal: 15-20 words)
        if 15 <= metrics.average_sentence_length <= 20:
            score += 0
        elif 10 <= metrics.average_sentence_length <= 25:
            score -= 5
        else:
            score -= 10

        # Complex word ratio (ideal: < 0.15)
        if metrics.complex_word_ratio < 0.15:
            score += 0
        elif metrics.complex_word_ratio < 0.25:
            score -= 5
        else:
            score -= 10

        return max(0, min(100, score))

    def _calculate_content_quality_score(
        self,
        metrics: ReadabilityMetrics,
        eat_signals: EATSignals,
        medical_flags: MedicalContentFlags,
    ) -> float:
        """Calculate overall content quality score (0-100)."""
        score = 50  # Base

        # Readability component (30%)
        score += self._calculate_readability_score(metrics) * 0.3

        # E-E-A-T component (40%)
        score += eat_signals.overall_eat_score * 0.4

        # Medical safety component (30%)
        medical_safety = 100
        if medical_flags.risk_level == "critical":
            medical_safety = 20
        elif medical_flags.risk_level == "high":
            medical_safety = 40
        elif medical_flags.risk_level == "medium":
            medical_safety = 70
        elif medical_flags.risk_level == "low":
            medical_safety = 90

        if medical_flags.missing_disclaimer and medical_flags.has_medical_claims:
            medical_safety = min(medical_safety, 30)

        score += medical_safety * 0.3

        return round(max(0, min(100, score)), 1)

    def _generate_recommendations(
        self,
        metrics: ReadabilityMetrics,
        eat_signals: EATSignals,
        medical_flags: MedicalContentFlags,
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []

        # Readability recommendations
        if metrics.flesch_reading_ease < 60:
            recommendations.append(
                f"Improve readability (Flesch: {metrics.flesch_reading_ease:.0f}). "
                "Use shorter sentences and simpler words."
            )
        if metrics.average_sentence_length > 20:
            recommendations.append(
                f"Average sentence length is {metrics.average_sentence_length:.0f} words. "
                "Aim for 15-20 words per sentence."
            )
        if metrics.complex_word_ratio > 0.2:
            recommendations.append(
                f"Complex word ratio is {metrics.complex_word_ratio:.0%}. "
                "Replace jargon with plain language."
            )

        # E-E-A-T recommendations
        if not eat_signals.author_bio_present:
            recommendations.append("Add author bio with credentials to establish expertise.")
        if not eat_signals.publication_date_present:
            recommendations.append("Include publication date for content freshness signal.")
        if not eat_signals.last_updated_present:
            recommendations.append("Add 'last updated' date to show content currency.")
        if eat_signals.citations_count < 3:
            recommendations.append(
                f"Only {eat_signals.citations_count} citations found. "
                "Add references to authoritative medical sources."
            )
        if eat_signals.external_authoritative_links < 2:
            recommendations.append(
                "Link to authoritative sources (NIH, WHO, medical journals) to build authority."
            )
        if eat_signals.medical_disclaimer_quality == "none":
            recommendations.append(
                "CRITICAL: Add comprehensive medical disclaimer for YMYL content."
            )
        elif eat_signals.medical_disclaimer_quality == "basic":
            recommendations.append(
                "Expand medical disclaimer to cover diagnosis, treatment, and professional consultation."
            )

        # Medical safety recommendations
        if medical_flags.has_guarantee_language:
            recommendations.append(
                "Remove guarantee language (e.g., 'guaranteed', 'proven to work'). "
                "Medical outcomes cannot be guaranteed."
            )
        if medical_flags.has_diagnosis_language:
            recommendations.append(
                "Avoid diagnostic language. Use 'symptoms may indicate' not 'you have'."
            )
        if medical_flags.has_treatment_recommendation:
            recommendations.append(
                "Do not recommend specific treatments. Direct to consultation with healthcare provider."
            )
        if medical_flags.missing_disclaimer:
            recommendations.append(
                "URGENT: Medical claims present without disclaimer. Add disclaimer immediately."
            )
        if medical_flags.disclaimer_position == "bottom" and medical_flags.has_medical_claims:
            recommendations.append(
                "Move medical disclaimer to top of content for better visibility."
            )

        return recommendations


class ReadabilityScorer:
    """Simplified readability scoring for quick checks."""

    def __init__(self) -> None:
        self.analyzer = ReadabilityAnalyzer()

    def quick_score(self, text: str) -> Result[Dict[str, Any], Exception]:
        """Quick readability score without full analysis."""
        try:
            # Basic metrics
            words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
            sentences = re.split(r'[.!?]+', text)
            sentences = [s.strip() for s in sentences if s.strip()]

            word_count = len(words)
            sentence_count = max(1, len(sentences))

            avg_sentence_len = word_count / sentence_count
            total_syllables = sum(count_syllables(w) for w in words)
            avg_syllables = total_syllables / word_count if word_count > 0 else 0

            flesch = 206.835 - 1.015 * avg_sentence_len - 84.6 * avg_syllables
            grade = 0.39 * avg_sentence_len + 11.8 * avg_syllables - 15.59

            return Result.ok({
                "flesch_reading_ease": round(flesch, 1),
                "flesch_kincaid_grade": round(grade, 1),
                "word_count": word_count,
                "sentence_count": sentence_count,
                "avg_sentence_length": round(avg_sentence_len, 1),
            })
        except Exception as e:
            return Result.err(e)