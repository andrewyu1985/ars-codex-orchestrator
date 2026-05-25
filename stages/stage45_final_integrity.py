"""
Stage 4.5 -- FINAL INTEGRITY CHECK (mandatory, cannot be skipped)

Same agents as Stage 2.5 but runs on the REVISED manuscript.
If ARS_CLAIM_AUDIT=1 env var is set, also runs claim_ref_alignment_audit_agent.
"""

import os
from pathlib import Path

from core import AgentSpec, run_parallel, run_sequential, collect
from core.passport import Passport

PIPELINE_AGENTS = "academic-pipeline/agents"
SHARED_AGENTS = "shared/agents"

STAGE = "4.5_final_integrity"


async def run(passport: Passport, revised_ms: str = "", verbose: bool = True) -> str:
    work = passport.work_dir / "stage45"
    work.mkdir(parents=True, exist_ok=True)

    if not revised_ms:
        # Try stage 4' re-revision first, then stage 4
        for p in [
            passport.work_dir / "stage4prime" / "p1_second_revision.md",
            passport.work_dir / "stage4" / "p2_revised_manuscript.md",
        ]:
            if p.exists():
                revised_ms = p.read_text(encoding="utf-8")
                break

    context = f"FINAL MANUSCRIPT FOR INTEGRITY CHECK:\n{revised_ms}"

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 4.5 -- FINAL INTEGRITY CHECK (mandatory)", flush=True)
    print(f"{'='*60}", flush=True)

    claim_audit_enabled = os.environ.get("ARS_CLAIM_AUDIT", "0") == "1"

    agents = [
        AgentSpec(
            name="integrity_verification_agent",
            path=f"{PIPELINE_AGENTS}/integrity_verification_agent.md",
            task=(
                "FINAL integrity check. This is the last gate before publication. "
                "Verify 100% of references via WebSearch. "
                "Zero tolerance: any NOT_FOUND or MISMATCH blocks the output. "
                "Compare against Stage 2.5 report -- flag any regressions. "
                "Produce FINAL INTEGRITY VERDICT: PASS or FAIL with specifics."
            ),
            output_filename="final_integrity.md",
            model="o3",
        ),
        AgentSpec(
            name="compliance_agent",
            path=f"{SHARED_AGENTS}/compliance_agent.md",
            task=(
                "Final RAISE compliance check on the revised manuscript. "
                "Compare against Stage 2.5 compliance report. "
                "Confirm all previous compliance issues were resolved."
            ),
            output_filename="final_compliance.md",
        ),
    ]

    if claim_audit_enabled:
        print("  [ARS_CLAIM_AUDIT=1] Running claim-faithfulness audit (L3 gate)", flush=True)
        agents.append(AgentSpec(
            name="claim_ref_alignment_audit_agent",
            path=f"{PIPELINE_AGENTS}/claim_ref_alignment_audit_agent.md",
            task=(
                "L3 claim-faithfulness audit. "
                "For a sample of 10-15 cited claims: "
                "(1) State the exact claim in the paper, "
                "(2) Fetch the cited source text, "
                "(3) Judge: SUPPORTED / NOT_SUPPORTED / PARTIALLY_SUPPORTED. "
                "Report HIGH-WARN classes: CLAIM-NOT-SUPPORTED, FABRICATED-REFERENCE."
            ),
            output_filename="claim_audit.md",
            model="o3",
        ))

    await run_parallel(agents, work, context, verbose)

    # Check for FAIL verdict
    integrity_text = (work / "final_integrity.md").read_text(encoding="utf-8") \
        if (work / "final_integrity.md").exists() else ""

    verdict = "PASS" if "PASS" in integrity_text.upper() and "FAIL" not in integrity_text.upper() else "REVIEW NEEDED"
    print(f"\n  Final integrity verdict: {verdict}", flush=True)

    summary = (
        f"Final integrity check completed.\n"
        f"Verdict: {verdict}\n"
        f"Claim audit: {claim_audit_enabled}\n"
        f"Files: stage45/"
    )
    passport.mark_stage_done(STAGE, summary)
    return collect(work, [f.name for f in work.glob("*.md")])
