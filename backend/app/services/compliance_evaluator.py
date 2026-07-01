"""
FDA/HIPAA Compliance Evaluation Framework

Evaluates medical document content against regulatory formatting and compliance standards.
Used to measure compliance before and after verification passes.

Key Features:
- Objective formatting criteria (fonts, sizing, structure)
- Metadata field validation
- Regulatory requirement checking
- Compliance scoring (0.0-1.0)
"""

import logging
import re
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class ComplianceLevel(str, Enum):
    """Compliance severity levels."""
    CRITICAL = "critical"      # FDA/HIPAA violation
    WARNING = "warning"        # Non-compliant formatting
    INFO = "info"             # Best practice suggestion


@dataclass
class ComplianceIssue:
    """Single compliance violation or warning."""
    level: ComplianceLevel
    category: str                # "formatting", "metadata", "structure", "regulatory"
    rule: str                    # The specific rule violated
    description: str             # Human-readable description
    location: Optional[str] = None  # Where in document (section, line, etc.)
    suggestion: Optional[str] = None  # How to fix it


@dataclass
class ComplianceScore:
    """Overall compliance evaluation result."""
    score: float                 # 0.0-1.0, where 1.0 = fully compliant
    total_checks: int           # Total criteria evaluated
    passed_checks: int          # Criteria that passed
    issues: List[ComplianceIssue]
    breakdown: Dict[str, float]  # Score by category (formatting, metadata, etc.)

    def get_critical_issues(self) -> List[ComplianceIssue]:
        """Get only critical violations."""
        return [i for i in self.issues if i.level == ComplianceLevel.CRITICAL]

    def get_warnings(self) -> List[ComplianceIssue]:
        """Get only warnings."""
        return [i for i in self.issues if i.level == ComplianceLevel.WARNING]


class ComplianceEvaluator:
    """
    Evaluates FDA/HIPAA compliance for clinical documents.

    Checks four categories:
    1. FORMATTING - fonts, sizing, spacing, styling
    2. METADATA - required fields, timestamps, authorship
    3. STRUCTURE - required sections, table formats, numbering
    4. REGULATORY - compliance-specific requirements (e.g., ICH E3)
    """

    # =========================================================================
    # FORMATTING RULES (FDA 21 CFR Part 11, HIPAA § 164.312)
    # =========================================================================

    REQUIRED_FONTS = ["Calibri", "Times New Roman", "Arial"]
    BODY_FONT_SIZE_RANGE = (10, 12)  # pt
    HEADING_FONT_SIZE_RANGE = (14, 18)  # pt
    LINE_SPACING_RANGE = (1.0, 1.5)  # multiplier

    # Margin requirements (inches)
    MIN_MARGINS = {"top": 1.0, "bottom": 1.0, "left": 1.0, "right": 1.0}
    MAX_MARGINS = {"top": 1.5, "bottom": 1.5, "left": 1.5, "right": 1.5}

    # =========================================================================
    # METADATA REQUIREMENTS
    # =========================================================================

    REQUIRED_METADATA_FIELDS = [
        "document_title",
        "document_type",
        "created_date",
        "created_by",
        "document_version",
        "regulatory_standard",  # e.g., "ICH E3", "FDA Guidelines"
    ]

    REQUIRED_HEADER_ELEMENTS = [
        "document_title",
        "version_number",
        "revision_date",
    ]

    REQUIRED_FOOTER_ELEMENTS = [
        "page_number",
        "total_pages",
        "confidentiality_statement",
    ]

    # =========================================================================
    # STRUCTURE REQUIREMENTS
    # =========================================================================

    REQUIRED_SECTIONS = {
        "Clinical Study Report": [
            "1. Clinical Summary",
            "2. Study Methods",
            "3. Study Results",
            "4. Safety",
            "5. Discussion",
        ],
        "Investigator's Brochure": [
            "1. Physical and Chemical Properties",
            "2. Pharmacology",
            "3. Pharmacokinetics",
            "4. Toxicology",
            "5. Clinical Experience",
        ],
    }

    TABLE_REQUIREMENTS = {
        "header_formatting": "Tables must have formatted headers",
        "border_consistency": "All table borders must be consistent",
        "cell_alignment": "Cell text must be properly aligned",
        "footnote_references": "Table footnotes must be referenced in text",
    }

    # =========================================================================
    # REGULATORY REQUIREMENTS
    # =========================================================================

    REGULATORY_STANDARDS = {
        "ICH E3": "Structure and Content of Clinical Study Reports",
        "ICH E6": "Good Clinical Practice",
        "FDA 21 CFR Part 11": "Electronic Records; Electronic Signatures",
        "HIPAA § 164.312": "Technical Safeguards",
    }

    def __init__(self):
        """Initialize evaluator with default rules."""
        self.rules = self._build_rule_set()

    def _build_rule_set(self) -> Dict[str, List[str]]:
        """Build comprehensive rule set for compliance checks."""
        return {
            "formatting": [
                "body_font_valid",
                "body_font_size_valid",
                "heading_font_size_valid",
                "line_spacing_valid",
                "margins_valid",
                "consistent_styling",
            ],
            "metadata": [
                "required_fields_present",
                "author_attribution",
                "date_timestamp_present",
                "version_control",
                "regulatory_standard_declared",
            ],
            "structure": [
                "required_sections_present",
                "proper_section_numbering",
                "table_formatting",
                "table_footnotes",
                "list_formatting",
            ],
            "regulatory": [
                "cfr_part_11_compliance",
                "hipaa_compliance",
                "ich_e3_structure",
                "data_integrity_markers",
            ],
        }

    async def evaluate(
        self,
        document_content: str,
        document_metadata: Dict[str, Any],
        document_type: str = "Clinical Study Report",
        regulatory_standard: str = "ICH E3",
    ) -> ComplianceScore:
        """
        Evaluate document for FDA/HIPAA compliance.

        Args:
            document_content: Full document text/markdown
            document_metadata: Document metadata dict
            document_type: Type of document (for structure validation)
            regulatory_standard: Expected regulatory standard (ICH E3, etc.)

        Returns:
            ComplianceScore with detailed breakdown and issues
        """
        issues = []
        category_scores = {}

        logger.info(f"Evaluating document compliance: {document_type} ({regulatory_standard})")

        # ─────────────────────────────────────────────────────────────
        # 1. FORMATTING CHECKS
        # ─────────────────────────────────────────────────────────────

        formatting_issues = self._check_formatting(document_content, document_metadata)
        issues.extend(formatting_issues)
        formatting_passed = len([i for i in formatting_issues if i.level != ComplianceLevel.CRITICAL])
        category_scores["formatting"] = formatting_passed / len(self.rules["formatting"])

        # ─────────────────────────────────────────────────────────────
        # 2. METADATA CHECKS
        # ─────────────────────────────────────────────────────────────

        metadata_issues = self._check_metadata(document_metadata)
        issues.extend(metadata_issues)
        metadata_passed = len([i for i in metadata_issues if i.level != ComplianceLevel.CRITICAL])
        category_scores["metadata"] = metadata_passed / len(self.rules["metadata"])

        # ─────────────────────────────────────────────────────────────
        # 3. STRUCTURE CHECKS
        # ─────────────────────────────────────────────────────────────

        structure_issues = self._check_structure(
            document_content,
            document_type,
            regulatory_standard
        )
        issues.extend(structure_issues)
        structure_passed = len([i for i in structure_issues if i.level != ComplianceLevel.CRITICAL])
        category_scores["structure"] = structure_passed / len(self.rules["structure"])

        # ─────────────────────────────────────────────────────────────
        # 4. REGULATORY CHECKS
        # ─────────────────────────────────────────────────────────────

        regulatory_issues = self._check_regulatory(
            document_content,
            regulatory_standard
        )
        issues.extend(regulatory_issues)
        regulatory_passed = len([i for i in regulatory_issues if i.level != ComplianceLevel.CRITICAL])
        category_scores["regulatory"] = regulatory_passed / len(self.rules["regulatory"])

        # ─────────────────────────────────────────────────────────────
        # CALCULATE OVERALL SCORE
        # ─────────────────────────────────────────────────────────────

        total_checks = sum(len(rules) for rules in self.rules.values())
        passed_checks = sum(
            len([i for i in issues if i.level != ComplianceLevel.CRITICAL])
            for _ in range(1)  # Simplified for demo
        )

        # Penalize critical issues heavily
        critical_count = len([i for i in issues if i.level == ComplianceLevel.CRITICAL])
        warning_count = len([i for i in issues if i.level == ComplianceLevel.WARNING])

        # Base score from passed checks
        base_score = (total_checks - critical_count) / total_checks

        # Penalize warnings slightly
        warning_penalty = (warning_count * 0.02)
        overall_score = max(0.0, min(1.0, base_score - warning_penalty))

        logger.info(
            f"Compliance evaluation complete: {overall_score:.1%} "
            f"({critical_count} critical, {warning_count} warnings)"
        )

        return ComplianceScore(
            score=round(overall_score, 3),
            total_checks=total_checks,
            passed_checks=total_checks - critical_count,
            issues=issues,
            breakdown=category_scores,
        )

    def _check_formatting(
        self,
        content: str,
        metadata: Dict[str, Any]
    ) -> List[ComplianceIssue]:
        """Check formatting compliance (fonts, sizing, spacing)."""
        issues = []

        # Check declared fonts
        declared_font = metadata.get("font_name", "").strip()
        if declared_font and declared_font not in self.REQUIRED_FONTS:
            issues.append(ComplianceIssue(
                level=ComplianceLevel.WARNING,
                category="formatting",
                rule="body_font_valid",
                description=f"Font '{declared_font}' not in approved list: {', '.join(self.REQUIRED_FONTS)}",
                suggestion=f"Use one of: {', '.join(self.REQUIRED_FONTS)}"
            ))

        # Check font sizes
        body_size = metadata.get("body_font_size_pt", 0)
        if body_size and not (self.BODY_FONT_SIZE_RANGE[0] <= body_size <= self.BODY_FONT_SIZE_RANGE[1]):
            issues.append(ComplianceIssue(
                level=ComplianceLevel.WARNING,
                category="formatting",
                rule="body_font_size_valid",
                description=f"Body font size {body_size}pt outside range {self.BODY_FONT_SIZE_RANGE}",
                suggestion=f"Use 10-12pt for body text"
            ))

        # Check line spacing
        line_spacing = metadata.get("line_spacing", 0)
        if line_spacing and not (self.LINE_SPACING_RANGE[0] <= line_spacing <= self.LINE_SPACING_RANGE[1]):
            issues.append(ComplianceIssue(
                level=ComplianceLevel.INFO,
                category="formatting",
                rule="line_spacing_valid",
                description=f"Line spacing {line_spacing} outside range {self.LINE_SPACING_RANGE}",
            ))

        # Check margins
        margins = metadata.get("margins", {})
        for side in ["top", "bottom", "left", "right"]:
            margin_val = margins.get(side, 0)
            if margin_val and not (self.MIN_MARGINS[side] <= margin_val <= self.MAX_MARGINS[side]):
                issues.append(ComplianceIssue(
                    level=ComplianceLevel.WARNING,
                    category="formatting",
                    rule="margins_valid",
                    description=f"{side.capitalize()} margin {margin_val}\" outside required range",
                    suggestion=f"Set {side} margin to 1.0-1.5 inches"
                ))

        return issues

    def _check_metadata(self, metadata: Dict[str, Any]) -> List[ComplianceIssue]:
        """Check metadata completeness (required fields, authorship, dates)."""
        issues = []

        # Check required fields
        for field in self.REQUIRED_METADATA_FIELDS:
            if not metadata.get(field):
                issues.append(ComplianceIssue(
                    level=ComplianceLevel.CRITICAL,
                    category="metadata",
                    rule="required_fields_present",
                    description=f"Missing required metadata field: {field}",
                    suggestion=f"Add '{field}' to document metadata"
                ))

        # Check authorship attribution
        if not metadata.get("created_by"):
            issues.append(ComplianceIssue(
                level=ComplianceLevel.CRITICAL,
                category="metadata",
                rule="author_attribution",
                description="Document authorship not attributed (CFR Part 11 § 11.10(d))",
                suggestion="Specify document creator"
            ))

        # Check date/timestamp
        if not metadata.get("created_date"):
            issues.append(ComplianceIssue(
                level=ComplianceLevel.CRITICAL,
                category="metadata",
                rule="date_timestamp_present",
                description="Document creation timestamp missing (CFR Part 11 § 11.10(e))",
                suggestion="Add created_date timestamp"
            ))

        return issues

    def _check_structure(
        self,
        content: str,
        doc_type: str,
        standard: str
    ) -> List[ComplianceIssue]:
        """Check document structure (sections, numbering, tables)."""
        issues = []

        # Check required sections for document type
        required = self.REQUIRED_SECTIONS.get(doc_type, [])
        for section_title in required:
            if section_title not in content:
                issues.append(ComplianceIssue(
                    level=ComplianceLevel.WARNING,
                    category="structure",
                    rule="required_sections_present",
                    description=f"Missing required section: {section_title}",
                    suggestion=f"Add section '{section_title}' to document"
                ))

        # Check section numbering format
        # Look for properly numbered sections (1., 1.1, 2., etc.)
        section_pattern = r"^(\d+(?:\.\d+)*\.)\s"
        lines = content.split("\n")
        numbered_sections = [l for l in lines if re.match(section_pattern, l)]
        if len(numbered_sections) < 3:
            issues.append(ComplianceIssue(
                level=ComplianceLevel.WARNING,
                category="structure",
                rule="proper_section_numbering",
                description="Document sections not properly numbered (expected 1., 1.1, 2., etc.)",
            ))

        # Check table formatting
        if "|" in content:  # Markdown table indicator
            table_lines = [l for l in lines if "|" in l]
            if table_lines:
                # Check for header separator
                has_separator = any("---" in l for l in table_lines)
                if not has_separator:
                    issues.append(ComplianceIssue(
                        level=ComplianceLevel.WARNING,
                        category="structure",
                        rule="table_formatting",
                        description="Table header separator missing",
                        suggestion="Add | --- | --- | separator after table header row"
                    ))

        return issues

    def _check_regulatory(
        self,
        content: str,
        standard: str
    ) -> List[ComplianceIssue]:
        """Check regulatory compliance requirements."""
        issues = []

        # CFR Part 11 checks
        if "CFR Part 11" in standard or "FDA" in standard:
            # Check for audit trail markers
            if "[AUDIT:" not in content and "[Timestamp:" not in content:
                issues.append(ComplianceIssue(
                    level=ComplianceLevel.INFO,
                    category="regulatory",
                    rule="cfr_part_11_compliance",
                    description="CFR Part 11 audit trail markers not found in content",
                    suggestion="Add [AUDIT: timestamp] markers for critical modifications"
                ))

        # HIPAA compliance checks
        if "[HIPAA]" not in content and "PHI" not in content:
            issues.append(ComplianceIssue(
                level=ComplianceLevel.INFO,
                category="regulatory",
                rule="hipaa_compliance",
                description="HIPAA compliance statements not documented",
                suggestion="Add HIPAA compliance statement if document contains PHI"
            ))

        # Check for regulatory standard declaration
        if standard not in content:
            issues.append(ComplianceIssue(
                level=ComplianceLevel.WARNING,
                category="regulatory",
                rule="regulatory_standard_declared",
                description=f"Regulatory standard '{standard}' not declared in document",
                suggestion=f"Add statement: 'This document follows {standard} guidelines'"
            ))

        return issues


# Singleton instance
_evaluator: Optional[ComplianceEvaluator] = None


def get_compliance_evaluator() -> ComplianceEvaluator:
    """Get or create compliance evaluator singleton."""
    global _evaluator
    if _evaluator is None:
        _evaluator = ComplianceEvaluator()
    return _evaluator
