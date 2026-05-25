"""
Stage 2.5 -- INTEGRITY CHECK (mandatory, cannot be skipped)

Agents:
  integrity_verification_agent  -- 100% reference verification
  compliance_agent              -- PRISMA-trAIce + RAISE principles
"""

from pathlib import Path

from core import AgentSpec, run_parallel, collect
from core.passport import Passport

STAGE = "2.5_integrity"
PIPELINE_AGENTS = "academic-pipeline/agents"
SHARED_AGENTS = "shared/agents"


async def run(passport: Passport, manuscript: str = "", verbose: bool = True) -> str:
    work = passport.work_dir / "stage25"
    work.mkdir(parents=True, exist_ok=True)

    # Get manuscript from stage 2 if not passed directly
    if not manuscript:
        s2_manuscript = passport.work_dir / "stage2" / "p8_manuscript.md"
        if s2_manuscript.exists():
            manuscript = s2_manuscript.read_text(encoding="utf-8")
        else:
            manuscript = passport.stage_summary("2_write")

    context = f"MANUSCRIPT TO VERIFY:\n{manuscript}"

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 2.5 -- INTEGRITY CHECK (mandatory)", flush=True)
    print(f"{'='*60}", flush=True)

    await run_parallel([
        AgentSpec(
            name="integrity_verification_agent",
            path=f"{PIPELINE_AGENTS}/integrity_verification_agent.md",
            task=(
                "Perform 100% integrity verification of all references and citations. "
                "For EVERY citation: (1) Verify existence via WebSearch, "
                "(2) Classify as VERIFIED / NOT_FOUND / MISMATCH, "
                "(3) Flag hallucination patterns (TF, PAC, IH, PH, SH). "
                "Produce integrity verification report with pass/fail verdict."
            ),
            output_filename="integrity_report.md",
            model="o3",
        ),
        AgentSpec(
            name="compliance_agent",
            path=f"{SHARED_AGENTS}/compliance_agent.md",
            task=(
                "Run RAISE compliance check: "
                "(1) Responsibility -- is AI use appropriately disclosed? "
                "(2) Accuracy -- are claims supported by cited evidence? "
                "(3) Integrity -- are data representations honest? "
                "(4) Safety/Ethics -- does content meet ethical standards? "
                "Produce compliance report with tier-based findings."
            ),
            output_filename="compliance_report.md",
        ),
    ], work, context, verbose)

    results = collect(work, ["integrity_report.md", "compliance_report.md"])

    # Check for blocking issues
    integrity_text = (work / "integrity_report.md").read_text(encoding="utf-8") \
        if (work / "integrity_report.md").exists() else ""

    has_failures = any(kw in integrity_text.upper() for kw in [
        "NOT_FOUND", "MISMATCH", "FABRICATED", "FAIL"
    ])

    if has_failures:
        print("\n  [!] Integrity issues detected -- review stage25/integrity_report.md", flush=True)
        print("    The orchestrator will continue, but review is strongly recommended.", flush=True)
    else:
        print("\n  [OK] Integrity check passed.", flush=True)

    summary = f"Integrity check completed.\nIssues detected: {has_failures}\nFiles: stage25/"
    passport.mark_stage_done(STAGE, summary)
    return results
