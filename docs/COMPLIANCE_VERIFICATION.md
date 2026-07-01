# FDA/HIPAA Compliance Verification System

## Overview

The Compliance Verification system implements a **two-pass verification workflow** for medical documents, ensuring FDA/HIPAA compliance while minimizing manual QA overhead.

**Architecture:**
```
Generated Content (85-90% compliant)
         ↓
    [PASS 1: EVALUATOR]
      Measure compliance against:
      • Formatting (fonts, sizing, spacing)
      • Metadata (required fields, authorship, dates)
      • Structure (sections, numbering, tables)
      • Regulatory (CFR Part 11, HIPAA, ICH E3)
         ↓
    [PASS 2: VERIFICATION AGENT]
      Review output, correct edge cases:
      • Apply formatting fixes
      • Complete missing metadata
      • Standardize structure
      • Add regulatory markers
         ↓
    Final Content (95-99% compliant)
```

---

## Components

### 1. Compliance Evaluator (`compliance_evaluator.py`)

**Purpose:** Objective evaluation framework for FDA/HIPAA compliance.

**Key Classes:**

- `ComplianceEvaluator` - Main evaluation engine
- `ComplianceScore` - Result with breakdown by category
- `ComplianceIssue` - Individual violation/warning
- `ComplianceLevel` - Severity (critical, warning, info)

**Evaluation Categories:**

| Category | What It Checks | Example Rules |
|----------|---|---|
| **Formatting** | Fonts, sizing, spacing, margins | Font must be Calibri/TNR/Arial; 10-12pt body text; 1.0-1.5" margins |
| **Metadata** | Required fields, authorship, dates | Must have: title, type, creator, date, version, standard |
| **Structure** | Sections, numbering, tables | ICH E3 sections present; proper numbering; table headers formatted |
| **Regulatory** | Compliance requirements | CFR Part 11 markers; HIPAA statements; regulatory standard declared |

**Usage:**

```python
from app.services.compliance_evaluator import get_compliance_evaluator

evaluator = get_compliance_evaluator()

score = await evaluator.evaluate(
    document_content="...",
    document_metadata={...},
    document_type="Clinical Study Report",
    regulatory_standard="ICH E3"
)

print(f"Score: {score.score:.1%}")  # e.g., 0.87 (87%)
print(f"Issues: {len(score.issues)}")
for issue in score.get_critical_issues():
    print(f"  {issue.description}")
```

---

### 2. Compliance Verifier (`compliance_verifier.py`)

**Purpose:** Orchestrates two-pass verification and tracks improvements.

**Key Classes:**

- `ComplianceVerifier` - Workflow coordinator
- `VerificationPass` - Single pass result (generation or verification)
- `ComplianceVerificationResult` - Complete workflow result

**Workflow:**

```python
from app.services.compliance_verifier import get_compliance_verifier

verifier = get_compliance_verifier()

result = await verifier.run_verification_workflow(
    document_id="acadia-csr-001",
    generated_content="...",
    document_metadata={...},
    document_type="Clinical Study Report",
    regulatory_standard="ICH E3"
)

# Result includes:
# - Pass 1: Generation evaluation (~85-90%)
# - Pass 2: Verification with corrections (~95-99%)
# - Improvement metrics
# - Compliance status
```

**Result Structure:**

```python
result.generation_pass.compliance_score.score  # ~0.85-0.90
result.verification_pass.compliance_score.score  # ~0.95-0.99
result.improvement  # +0.10 (improvement amount)
result.improvement_percentage  # "85% → 97%"
result.total_corrections  # Number of corrections applied
result.verification_status  # "compliant" | "partially_compliant" | "non_compliant"
```

---

### 3. Orchestration Integration

The compliance verification is integrated into the main orchestration workflow.

**In `orchestration.py`:**

```python
# After content generation, automatically run verification
verification_result = await verifier.run_verification_workflow(
    document_id=document_id,
    generated_content=full_content,
    document_metadata=plan.get("metadata", {}),
    document_type=plan.get("document_type", "Clinical Study Report"),
    regulatory_standard=plan.get("regulatory_standard", "ICH E3"),
)

# Emits real-time compliance events
await self._emit_event(execution_id, "compliance_verification_started", {...})
await self._emit_event(execution_id, "compliance_verification_completed", {...})
```

---

## Usage Examples

### Basic Evaluation

Evaluate a document's compliance without correction:

```python
evaluator = get_compliance_evaluator()

score = await evaluator.evaluate(
    document_content=content,
    document_metadata=metadata,
    document_type="Clinical Study Report",
    regulatory_standard="ICH E3"
)

print(f"Compliance: {score.score:.1%}")
print(f"Critical Issues: {len(score.get_critical_issues())}")
print(f"Breakdown: {score.breakdown}")
```

### Full Two-Pass Verification

Run complete verification workflow with automatic correction:

```python
verifier = get_compliance_verifier()

result = await verifier.run_verification_workflow(
    document_id="acadia-csr-001",
    generated_content=generated_content,
    document_metadata=metadata,
    document_type="Clinical Study Report",
    regulatory_standard="ICH E3"
)

print(f"Pass 1: {result.generation_pass.compliance_score.score:.1%}")
print(f"Pass 2: {result.verification_pass.compliance_score.score:.1%}")
print(f"Improvement: {result.improvement_percentage}")
```

### Export Compliance Report

Generate JSON report for regulatory submission:

```python
report = result.to_dict()

# Save to file
import json
with open("compliance_report.json", "w") as f:
    json.dump(report, f, indent=2)

# Use in API response
return {"compliance_verification": report}
```

---

## Evaluation Rules

### Formatting Rules

| Rule | Criteria | Impact |
|------|----------|--------|
| `body_font_valid` | Font in [Calibri, Times New Roman, Arial] | Warning if invalid |
| `body_font_size_valid` | 10-12pt | Warning if outside range |
| `heading_font_size_valid` | 14-18pt | Warning if outside range |
| `line_spacing_valid` | 1.0-1.5x | Info if outside range |
| `margins_valid` | 1.0-1.5 inches all sides | Warning if invalid |
| `consistent_styling` | All styles applied uniformly | Warning if inconsistent |

### Metadata Rules

| Rule | Criteria | Impact |
|------|----------|--------|
| `required_fields_present` | All of: title, type, creator, date, version, standard | **Critical** if missing |
| `author_attribution` | Created by field set | **Critical** (CFR Part 11 § 11.10(d)) |
| `date_timestamp_present` | Creation date recorded | **Critical** (CFR Part 11 § 11.10(e)) |
| `version_control` | Version number set | Warning if missing |
| `regulatory_standard_declared` | Standard declared in metadata | Warning if missing |

### Structure Rules

| Rule | Criteria | Impact |
|------|----------|--------|
| `required_sections_present` | All ICH E3 sections present | Warning if missing |
| `proper_section_numbering` | Numbered format (1., 1.1, 2., etc.) | Warning if incorrect |
| `table_formatting` | Headers, borders, padding set | Warning if incorrect |
| `table_footnotes` | Footnotes properly referenced | Warning if missing |
| `list_formatting` | Ordered/unordered consistently | Info if inconsistent |

### Regulatory Rules

| Rule | Criteria | Impact |
|------|----------|--------|
| `cfr_part_11_compliance` | CFR Part 11 audit markers present | Info if missing |
| `hipaa_compliance` | HIPAA compliance statements | Info if missing |
| `ich_e3_structure` | ICH E3 structure followed | Warning if incorrect |
| `data_integrity_markers` | Data integrity proof markers | Info if missing |

---

## Compliance Standards Supported

### 21 CFR Part 11 (FDA Electronic Records/Signatures)

Key requirements checked:
- § 11.10(a) - System validation
- § 11.10(c) - Record protection
- § 11.10(d) - Access control (creator attribution)
- § 11.10(e) - Audit trail (timestamps)
- § 11.50 - Electronic signature requirements
- § 11.70 - Signature/record linking

### HIPAA Technical Safeguards (§ 164.312)

Key requirements checked:
- Access controls
- Audit trails
- Integrity controls
- Transmission security

### ICH E3 (Structure and Content of Clinical Study Reports)

Checked sections:
- Executive Summary
- Study Methods
- Study Results
- Safety Results
- Discussion
- Conclusion
- Appendices

---

## Performance & Scoring

### Compliance Score Calculation

```
Overall Score = (Total Checks - Critical Issues) / Total Checks - (Warnings × 0.02)

Where:
- Total Checks: Sum of all rules across categories (formatting, metadata, structure, regulatory)
- Critical Issues: Violations that block compliance
- Warning Penalty: Each warning reduces score by 2%
- Info Level: No penalty (best practice suggestions)
```

### Typical Pass 1 Results (Generation)

Generation pass typically achieves **85-90% compliance** because:
- ✓ Content is well-formed and accurate
- ✓ Basic structure is present
- ✗ Some metadata may be incomplete
- ✗ Minor formatting inconsistencies
- ✗ Some structural elements may need refinement

### Typical Pass 2 Results (Verification)

Verification pass typically achieves **95-99% compliance** by:
- ✓ Completing missing metadata
- ✓ Standardizing formatting
- ✓ Ensuring all required sections
- ✓ Adding regulatory compliance markers
- ✓ Fixing table and list formatting

---

## Real-Time Monitoring

The verification system integrates with the orchestration event stream:

### Events Emitted

```
compliance_verification_started
  - Signals verification workflow start

compliance_verification_completed
  - Final compliance score
  - Improvement metrics
  - Total corrections applied

[In orchestration_completed]
  - Full compliance report included
  - Compliance status in response
```

### Event Payload Example

```json
{
  "event_type": "compliance_verification_completed",
  "data": {
    "execution_id": "...",
    "final_compliance_score": 0.97,
    "improvement_percentage": "87% → 97%",
    "total_corrections": 5,
    "verification_status": "compliant",
    "timestamp": "2025-06-15T10:45:23Z"
  }
}
```

---

## Testing

### Run Compliance Verification Example

```bash
# From project root
python example_acadia_compliance_verification.py
```

Output shows:
- Pass 1: Generation evaluation
- Pass 2: Verification results
- Compliance improvement summary
- Detailed compliance report (JSON)

### Run Jupyter Notebook

```bash
jupyter notebook notebooks/03_compliance_verification.ipynb
```

Interactive walkthrough of:
- Evaluation framework
- Two-pass workflow
- Improvement metrics
- Compliance reporting

---

## Integration Points

### With Orchestration Service

The verification is automatically called after content generation:

```python
# In orchestration.py
verification_result = await verifier.run_verification_workflow(...)
await self._emit_event(..., "compliance_verification_completed", ...)
```

### With API Responses

Include compliance verification in task completion:

```python
@router.get("/tasks/{task_id}/result")
async def get_task_result(task_id):
    task = await task_service.get_task(task_id)
    
    return {
        "task_id": task_id,
        "content": task.output_content,
        "compliance_verification": task.verification_result.to_dict(),
        "status": "completed"
    }
```

### With Document Models

Store verification results in document records:

```python
document.compliance_score = verification_result.final_compliance_score
document.verification_status = verification_result.verification_status
document.compliance_report = verification_result.to_dict()
await db.commit()
```

---

## Future Enhancements

### Phase 3 (Planned)

- [ ] LLM-based verification agent (Claude, GPT-4)
- [ ] Custom compliance rule sets per client
- [ ] Compliance audit trail storage
- [ ] Compliance dashboard/reporting UI
- [ ] Integration with regulatory submission systems (eCTD)
- [ ] Machine learning-based compliance prediction

---

## References

- **FDA 21 CFR Part 11** - Electronic Records; Electronic Signatures
- **HIPAA § 164.312** - Technical Safeguards
- **ICH E3** - Structure and Content of Clinical Study Reports
- **ICH E6** - Good Clinical Practice

---

## Support & Questions

See the example code and Jupyter notebook for detailed usage patterns:
- `example_acadia_compliance_verification.py`
- `notebooks/03_compliance_verification.ipynb`
