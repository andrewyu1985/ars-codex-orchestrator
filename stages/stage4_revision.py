"""
Stage 4 -- REVISION (academic-paper, revision mode)

Agents:
  revision_coach_agent  -- parses reviewer comments into structured roadmap
  draft_writer_agent    -- writes revised manuscript
"""

from pathlib import Path

from core import AgentSpec, run_sequential, collect
from core.passport import Passport

AP_AGENTS = "academic-paper/agents"

STAGE = "4_revision"


async def run(passport: Passport, manuscript: str = "", review_decision: str = "", verbose: bool = True) -> str:
    work = passport.work_dir / "stage4"
    work.mkdir(parents=True, exist_ok=True)

    if not manuscript:
        s2_manuscript = passport.work_dir / "stage2" / "p8_manuscript.md"
        manuscript = s2_manuscript.read_text(encoding="utf-8") if s2_manuscript.exists() else ""

    if not review_decision:
        s3_decision = passport.work_dir / "stage3" / "p2_editorial_decision.md"
        review_decision = s3_decision.read_text(encoding="utf-8") if s3_decision.exists() else ""

    context = (
        f"ORIGINAL MANUSCRIPT:\n{manuscript}\n\n"
        f"EDITORIAL DECISION + REVISION ROADMAP:\n{review_decision}"
    )

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 4 -- REVISION", flush=True)
    print(f"{'='*60}", flush=True)

    results = await run_sequential([
        AgentSpec(
            name="revision_coach_agent",
            path=f"{AP_AGENTS}/revision_coach_agent.md",
            task=(
                "Parse the editorial decision and all reviewer comments into a "
                "structured revision checklist. "
                "Organize by priority: MANDATORY -> HIGH -> MEDIUM -> LOW. "
                "For each item: (1) Reviewer source, (2) Issue, "
                "(3) Specific revision action required, "
                "(4) Success criterion. "
                "Produce R&R Traceability Matrix template."
            ),
            output_filename="p1_revision_checklist.md",
        ),
        AgentSpec(
            name="draft_writer_agent",
            path=f"{AP_AGENTS}/draft_writer_agent.md",
            task=(
                "Write the COMPLETE revised manuscript addressing ALL items "
                "in the revision checklist. "
                "For each MANDATORY and HIGH item: make the revision and "
                "note the change inline with <!-- REVISED: ... --> markers. "
                "Apply Writing Quality Check. "
                "Output the full revised paper."
            ),
            output_filename="p2_revised_manuscript.md",
        ),
    ], work, context, verbose)

    # Generate response to reviewers
    revised_ms_path = work / "p2_revised_manuscript.md"
    revised_ms = revised_ms_path.read_text(encoding="utf-8") if revised_ms_path.exists() else ""

    checklist_ctx = (
        f"REVISION CHECKLIST:\n{collect(work, ['p1_revision_checklist.md'])}\n\n"
        f"REVISED MANUSCRIPT:\n{revised_ms}"
    )

    await run_sequential([
        AgentSpec(
            name="revision_coach_agent",
            path=f"{AP_AGENTS}/revision_coach_agent.md",
            task=(
                "Write the point-by-point Response to Reviewers letter. "
                "For each reviewer comment: "
                "(1) Reviewer's original comment, "
                "(2) Author's response (what was changed and where), "
                "(3) R&R Traceability: 'Author's Claim' vs 'Verified?' columns."
            ),
            output_filename="p3_response_to_reviewers.md",
        ),
    ], work, checklist_ctx, verbose)

    summary = (
        f"Revision completed.\n"
        f"Revised MS: stage4/p2_revised_manuscript.md\n"
        f"Response to reviewers: stage4/p3_response_to_reviewers.md"
    )
    passport.mark_stage_done(STAGE, summary)
    print(f"\n  [OK] Stage 4 complete. Revised manuscript: {revised_ms_path}", flush=True)
    return revised_ms
