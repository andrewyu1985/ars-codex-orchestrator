"""
Stage 3 -- PEER REVIEW (academic-paper-reviewer, full mode)

7-agent review panel in 2 phases:
  Phase 0  (single)     : field_analyst_agent -> configures reviewer identities
  Phase 1  (parallel)   : eic_agent + methodology_reviewer_agent
                          + domain_reviewer_agent + perspective_reviewer_agent
                          + devils_advocate_reviewer_agent
  Phase 2  (single)     : editorial_synthesizer_agent
"""

from pathlib import Path

from core import AgentSpec, run_parallel, run_sequential, collect
from core.passport import Passport

APR = "academic-paper-reviewer/agents"

STAGE = "3_review"


async def run(passport: Passport, manuscript: str = "", verbose: bool = True) -> str:
    work = passport.work_dir / "stage3"
    work.mkdir(parents=True, exist_ok=True)

    if not manuscript:
        s2_manuscript = passport.work_dir / "stage2" / "p8_manuscript.md"
        manuscript = s2_manuscript.read_text(encoding="utf-8") if s2_manuscript.exists() else ""

    paper_ctx = f"PAPER FOR REVIEW:\n{manuscript}"

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 3 -- PEER REVIEW (5 reviewers + editorial synthesis)", flush=True)
    print(f"{'='*60}", flush=True)

    # -- Phase 0: Field Analysis ------------------------------------------------
    print("\n[Phase 0] Field analysis -- configuring reviewer identities", flush=True)
    await run_sequential([
        AgentSpec(
            name="field_analyst_agent",
            path=f"{APR}/field_analyst_agent.md",
            task=(
                "Read the paper and analyze: (1) Primary discipline, "
                "(2) Secondary disciplines, (3) Research paradigm, "
                "(4) Methodology type, (5) Target venue type. "
                "Then generate 4 specific Reviewer Configuration Cards "
                "(EIC + R1 methodology + R2 domain + R3 cross-disciplinary). "
                "Make reviewers highly specific -- not generic."
            ),
            output_filename="p0_field_analysis.md",
        ),
    ], work, paper_ctx, verbose)

    reviewer_ctx = paper_ctx + "\n\n" + collect(work, ["p0_field_analysis.md"])

    # -- Phase 1: Parallel reviews ---------------------------------------------
    print("\n[Phase 1] Five parallel reviews", flush=True)
    await run_parallel([
        AgentSpec(
            name="eic_agent",
            path=f"{APR}/eic_agent.md",
            task=(
                "Editor-in-Chief review: assess journal fit, originality, "
                "overall scholarly contribution, and publication readiness. "
                "Score 0-100. Make editorial decision recommendation."
            ),
            output_filename="p1_eic.md",
        ),
        AgentSpec(
            name="methodology_reviewer_agent",
            path=f"{APR}/methodology_reviewer_agent.md",
            task=(
                "Methodology peer review: assess research design validity, "
                "statistical methods (if any), reproducibility, and limitations. "
                "Score 0-100. Provide specific methodological revision requests."
            ),
            output_filename="p1_methodology.md",
        ),
        AgentSpec(
            name="domain_reviewer_agent",
            path=f"{APR}/domain_reviewer_agent.md",
            task=(
                "Domain expert review: assess literature coverage, "
                "theoretical grounding, domain-specific accuracy, "
                "and contribution to the field. "
                "Score 0-100. Flag missing key references."
            ),
            output_filename="p1_domain.md",
        ),
        AgentSpec(
            name="perspective_reviewer_agent",
            path=f"{APR}/perspective_reviewer_agent.md",
            task=(
                "Cross-disciplinary perspective review: assess from an adjacent "
                "discipline's viewpoint. Identify blind spots, "
                "unexplored interdisciplinary connections, "
                "and broader impact. Score 0-100."
            ),
            output_filename="p1_perspective.md",
        ),
        AgentSpec(
            name="devils_advocate_reviewer_agent",
            path=f"{APR}/devils_advocate_reviewer_agent.md",
            task=(
                "Devil's advocate review: challenge the core argument. "
                "Apply Concession Threshold Protocol: "
                "score each vulnerability 1-5 before conceding. "
                "Find the 3 strongest counter-arguments. "
                "Do NOT soften under pushback. Score 0-100."
            ),
            output_filename="p1_devils.md",
            model="o3",
        ),
    ], work, reviewer_ctx, verbose)

    all_reviews_ctx = reviewer_ctx + "\n\n" + collect(work, [
        "p1_eic.md", "p1_methodology.md", "p1_domain.md",
        "p1_perspective.md", "p1_devils.md"
    ])

    # -- Phase 2: Editorial Synthesis ------------------------------------------
    print("\n[Phase 2] Editorial synthesis -- decision + revision roadmap", flush=True)
    await run_sequential([
        AgentSpec(
            name="editorial_synthesizer_agent",
            path=f"{APR}/editorial_synthesizer_agent.md",
            task=(
                "Synthesize all 5 review reports. "
                "Step 1: Build cross-reviewer scoring matrix. "
                "Step 2: Identify consensus and disagreements. "
                "Step 3: Make editorial decision (Accept / Minor Revision / "
                "Major Revision / Reject) with justification. "
                "Step 4: Produce prioritized Revision Roadmap with "
                "MANDATORY, HIGH, MEDIUM, LOW priority items."
            ),
            output_filename="p2_editorial_decision.md",
            model="o3",
        ),
    ], work, all_reviews_ctx, verbose)

    # -- Collect output ---------------------------------------------------------
    decision_path = work / "p2_editorial_decision.md"
    decision = decision_path.read_text(encoding="utf-8") if decision_path.exists() else ""

    summary = (
        f"Peer review completed.\n"
        f"Decision: stage3/p2_editorial_decision.md\n"
        f"Reviewer reports: p1_eic, p1_methodology, p1_domain, p1_perspective, p1_devils"
    )
    passport.mark_stage_done(STAGE, summary)
    print(f"\n  [OK] Stage 3 complete. Decision: {decision_path}", flush=True)
    return decision
