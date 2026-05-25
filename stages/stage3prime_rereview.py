"""
Stage 3' -- RE-REVIEW (academic-paper-reviewer, re-review mode)

Focused verification that all MANDATORY/HIGH revision items were addressed.
Uses a lean 3-agent panel (not the full 5-reviewer team).
"""

from pathlib import Path

from core import AgentSpec, run_parallel, run_sequential, collect
from core.passport import Passport

APR = "academic-paper-reviewer/agents"

STAGE = "3prime_rereview"


async def run(passport: Passport, revised_ms: str = "", verbose: bool = True) -> str:
    work = passport.work_dir / "stage3prime"
    work.mkdir(parents=True, exist_ok=True)

    if not revised_ms:
        s4_ms = passport.work_dir / "stage4" / "p2_revised_manuscript.md"
        revised_ms = s4_ms.read_text(encoding="utf-8") if s4_ms.exists() else ""

    # Get original review decision for comparison
    s3_decision = passport.work_dir / "stage3" / "p2_editorial_decision.md"
    original_decision = s3_decision.read_text(encoding="utf-8") if s3_decision.exists() else ""

    # Get response to reviewers
    s4_response = passport.work_dir / "stage4" / "p3_response_to_reviewers.md"
    rtr = s4_response.read_text(encoding="utf-8") if s4_response.exists() else ""

    context = (
        f"ORIGINAL EDITORIAL DECISION + REVISION ROADMAP:\n{original_decision}\n\n"
        f"RESPONSE TO REVIEWERS:\n{rtr}\n\n"
        f"REVISED MANUSCRIPT:\n{revised_ms}"
    )

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 3' -- RE-REVIEW (verifying revisions)", flush=True)
    print(f"{'='*60}", flush=True)

    # Run focused verification reviews in parallel
    await run_parallel([
        AgentSpec(
            name="methodology_reviewer_agent",
            path=f"{APR}/methodology_reviewer_agent.md",
            task=(
                "Re-review mode: verify that the MANDATORY and HIGH methodology "
                "revision items from the original review were addressed. "
                "For each item: 'Author claimed X -- Verified: YES/PARTIAL/NO'. "
                "Identify any residual issues."
            ),
            output_filename="rereview_methodology.md",
        ),
        AgentSpec(
            name="domain_reviewer_agent",
            path=f"{APR}/domain_reviewer_agent.md",
            task=(
                "Re-review mode: verify that citation, literature, and domain "
                "accuracy issues from the original review were addressed. "
                "Check response-to-reviewers claims. "
                "Report: addressed / not addressed / introduced new issues."
            ),
            output_filename="rereview_domain.md",
        ),
        AgentSpec(
            name="devils_advocate_reviewer_agent",
            path=f"{APR}/devils_advocate_reviewer_agent.md",
            task=(
                "Re-review mode: verify the core argument is stronger after revision. "
                "Confirm original DA concerns were addressed. "
                "Apply Concession Threshold Protocol for any new challenges."
            ),
            output_filename="rereview_devils.md",
            model="o3",
        ),
    ], work, context, verbose)

    all_rereview_ctx = context + "\n\n" + collect(work, [
        "rereview_methodology.md", "rereview_domain.md", "rereview_devils.md"
    ])

    await run_sequential([
        AgentSpec(
            name="editorial_synthesizer_agent",
            path=f"{APR}/editorial_synthesizer_agent.md",
            task=(
                "Synthesize the re-review reports. "
                "Produce: (1) Verification verdict for each original MANDATORY/HIGH item, "
                "(2) Updated editorial decision, "
                "(3) Any remaining issues requiring a second revision."
            ),
            output_filename="rereview_decision.md",
        ),
    ], work, all_rereview_ctx, verbose)

    decision_path = work / "rereview_decision.md"
    decision = decision_path.read_text(encoding="utf-8") if decision_path.exists() else ""

    passport.mark_stage_done(STAGE, f"Re-review decision: stage3prime/rereview_decision.md")
    print(f"\n  [OK] Stage 3' complete. Re-review decision: {decision_path}", flush=True)
    return decision
