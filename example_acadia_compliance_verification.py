#!/usr/bin/env python3
"""
End-to-End Example: Acadia Medical Writer Compliance Verification

This example demonstrates the complete two-pass compliance verification workflow:
1. Generate clinical document content (simulated)
2. Run PASS 1: Evaluate generated content → baseline compliance (~85-90%)
3. Run PASS 2: Verification agent corrects issues → improved compliance (~95-99%)
4. Display compliance report

Usage:
    python example_acadia_compliance_verification.py
"""

import asyncio
import json
import sys
from pathlib import Path

# Add backend to path for imports
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from app.services.compliance_evaluator import get_compliance_evaluator
from app.services.compliance_verifier import get_compliance_verifier


# ═══════════════════════════════════════════════════════════════════════════════
# SAMPLE DOCUMENT: Clinical Study Report Section (Acadia Pharmaceuticals)
# ═══════════════════════════════════════════════════════════════════════════════

SAMPLE_GENERATED_CONTENT = """
Executive Summary

A randomized, double-blind, placebo-controlled Phase 2b study was conducted to
evaluate the efficacy and safety of [COMPOUND_NAME] in patients with [INDICATION].

Study Population
287 patients were enrolled across 15 clinical sites. The study included adult
patients aged 18-75 with confirmed diagnosis of [INDICATION]. Key inclusion
criteria included baseline symptom severity score ≥ 20 on the [SCALE_NAME].

Primary Efficacy Results
The primary endpoint was change from baseline in [PRIMARY_MEASURE] at Week 12.
- Treatment group: -8.2 ± 4.1 points (n=143)
- Placebo group: -2.1 ± 3.8 points (n=144)
- Difference: -6.1 points (95% CI: -7.8 to -4.4)
- p-value: <0.001

Safety Summary
Adverse events were reported in 65% of treatment group and 58% of placebo group.
Most common events were headache (12%), nausea (8%), and dizziness (6%).
No serious adverse events were reported.

Conclusion
[COMPOUND_NAME] demonstrated statistically significant efficacy over placebo in
reducing [PRIMARY_MEASURE]. The safety profile was consistent with prior studies.
"""

SAMPLE_METADATA = {
    "document_title": "Clinical Study Report - Phase 2b Efficacy and Safety Study",
    "document_type": "Clinical Study Report",
    "created_by": "Medical Writing Team",
    "created_date": "2025-06-15T10:30:00Z",
    "document_version": "1.0",
    "regulatory_standard": "ICH E3",
    "font_name": "Calibri",
    "body_font_size_pt": 11,
    "heading_font_size_pt": 14,
    "line_spacing": 1.15,
    "margins": {
        "top": 1.0,
        "bottom": 1.0,
        "left": 1.0,
        "right": 1.0
    }
}


# ═══════════════════════════════════════════════════════════════════════════════
# EXAMPLE: RUN COMPLIANCE VERIFICATION
# ═══════════════════════════════════════════════════════════════════════════════

async def main():
    """Run complete compliance verification example."""

    print("=" * 80)
    print("ACADIA MEDICAL WRITER - COMPLIANCE VERIFICATION EXAMPLE")
    print("=" * 80)
    print()

    # Get services
    verifier = get_compliance_verifier()

    print("📋 DOCUMENT DETAILS")
    print("─" * 80)
    print(f"Title: {SAMPLE_METADATA['document_title']}")
    print(f"Type: {SAMPLE_METADATA['document_type']}")
    print(f"Standard: {SAMPLE_METADATA['regulatory_standard']}")
    print(f"Created: {SAMPLE_METADATA['created_by']} on {SAMPLE_METADATA['created_date']}")
    print()

    print("📄 GENERATED CONTENT (Sample)")
    print("─" * 80)
    print(SAMPLE_GENERATED_CONTENT[:300] + "...\n")

    print("🔍 RUNNING TWO-PASS VERIFICATION")
    print("─" * 80)
    print()

    # Run the complete verification workflow
    result = await verifier.run_verification_workflow(
        document_id="acadia-csr-001",
        generated_content=SAMPLE_GENERATED_CONTENT,
        document_metadata=SAMPLE_METADATA,
        document_type="Clinical Study Report",
        regulatory_standard="ICH E3",
    )

    # ─────────────────────────────────────────────────────────────────────────────
    # PASS 1: GENERATION EVALUATION
    # ─────────────────────────────────────────────────────────────────────────────

    print("PASS 1: GENERATION EVALUATION")
    print("─" * 80)
    gen = result.generation_pass
    print(f"Timestamp: {gen.timestamp}")
    print(f"Compliance Score: {gen.compliance_score.score:.1%}")
    print(f"Checks Passed: {gen.compliance_score.passed_checks}/{gen.compliance_score.total_checks}")
    print(f"Category Breakdown:")
    for category, score in gen.compliance_score.breakdown.items():
        print(f"  • {category.capitalize()}: {score:.1%}")

    print(f"\nIssues Found: {len(gen.compliance_score.issues)}")
    critical = gen.compliance_score.get_critical_issues()
    warnings = gen.compliance_score.get_warnings()
    print(f"  • Critical: {len(critical)}")
    print(f"  • Warnings: {len(warnings)}")

    if critical:
        print(f"\n  Critical Issues:")
        for issue in critical[:3]:  # Show first 3
            print(f"    ⚠️  [{issue.category}] {issue.description}")
            if issue.suggestion:
                print(f"       → {issue.suggestion}")
    print()

    # ─────────────────────────────────────────────────────────────────────────────
    # PASS 2: VERIFICATION & CORRECTION
    # ─────────────────────────────────────────────────────────────────────────────

    print("PASS 2: VERIFICATION & CORRECTION")
    print("─" * 80)
    ver = result.verification_pass
    print(f"Timestamp: {ver.timestamp}")
    print(f"Compliance Score: {ver.compliance_score.score:.1%}")
    print(f"Checks Passed: {ver.compliance_score.passed_checks}/{ver.compliance_score.total_checks}")
    print(f"Corrections Applied: {ver.corrections_applied}")
    print(f"Issues Resolved: {ver.issues_resolved}")
    print(f"Category Breakdown:")
    for category, score in ver.compliance_score.breakdown.items():
        print(f"  • {category.capitalize()}: {score:.1%}")

    remaining_issues = len(ver.compliance_score.issues)
    print(f"\nRemaining Issues: {remaining_issues}")
    if remaining_issues > 0:
        for issue in ver.compliance_score.issues[:3]:  # Show first 3
            level_icon = "🟡" if issue.level.value == "warning" else "ℹ️ "
            print(f"  {level_icon} [{issue.category}] {issue.description}")
    print()

    # ─────────────────────────────────────────────────────────────────────────────
    # SUMMARY & IMPROVEMENT
    # ─────────────────────────────────────────────────────────────────────────────

    print("=" * 80)
    print("✅ VERIFICATION COMPLETE - SUMMARY")
    print("=" * 80)
    print()
    print(f"Execution ID: {result.execution_id}")
    print(f"Document ID: {result.document_id}")
    print()
    print("COMPLIANCE IMPROVEMENT:")
    print(f"  Pass 1: {result.generation_pass.compliance_score.score:.1%}")
    print(f"  Pass 2: {result.verification_pass.compliance_score.score:.1%}")
    print(f"  Improvement: {result.improvement:+.1%} ({result.improvement_percentage})")
    print()
    print(f"Total Corrections Applied: {result.total_corrections}")
    print(f"Total Issues Resolved: {result.total_issues_resolved}")
    print()
    print(f"Final Status: {result.verification_status.upper()}")
    print(f"Ready for Submission: {'✓ YES' if result.verification_status == 'compliant' else '✗ NO'}")
    print()

    # ─────────────────────────────────────────────────────────────────────────────
    # DETAILED JSON OUTPUT
    # ─────────────────────────────────────────────────────────────────────────────

    print("=" * 80)
    print("📊 DETAILED COMPLIANCE REPORT (JSON)")
    print("=" * 80)
    report = result.to_dict()
    print(json.dumps(report, indent=2))
    print()


if __name__ == "__main__":
    asyncio.run(main())
