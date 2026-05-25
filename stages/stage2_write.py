"""
Stage 2 -- WRITE (academic-paper, full mode)

12-agent pipeline in 8 phases:
  Phase 1  (sequential) : intake_agent
  Phase 2  (single)     : literature_strategist_agent
  Phase 3  (single)     : structure_architect_agent (outline)
  Phase 4  (parallel)   : argument_builder_agent + visualization_agent
  Phase 5  (single)     : draft_writer_agent
  Phase 6  (parallel)   : citation_compliance_agent + abstract_bilingual_agent
  Phase 7  (single)     : peer_reviewer_agent (internal)
  Phase 8  (single)     : formatter_agent -> final MS
"""

import asyncio
from pathlib import Path

from core import AgentSpec, run_parallel, run_sequential, collect
from core.passport import Passport

AP_AGENTS = "academic-paper/agents"

STAGE = "2_write"


async def run(passport: Passport, research_output: str = "", verbose: bool = True) -> str:
    work = passport.work_dir / "stage2"
    work.mkdir(parents=True, exist_ok=True)

    # Context: topic + Stage 1 research report
    base_ctx = f"Paper topic: {passport.topic}\n\n"
    if research_output:
        base_ctx += f"=== Stage 1 Research Report ===\n{research_output}"
    elif passport.stage_done("1_research"):
        base_ctx += passport.stage_summary("1_research")

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 2 -- WRITE PAPER", flush=True)
    print(f"{'='*60}", flush=True)

    # -- Phase 1: Intake -------------------------------------------------------
    print("\n[Phase 1] Intake -- configuration", flush=True)
    await run_sequential([
        AgentSpec(
            name="intake_agent",
            path=f"{AP_AGENTS}/intake_agent.md",
            task=(
                "Perform the paper intake configuration. "
                "Determine: (1) Paper type (IMRaD / Literature Review / Theoretical / Case Study / Policy Brief / Conference), "
                "(2) Target discipline and venue, "
                "(3) Citation format (default APA 7.0), "
                "(4) Target word count (default 8000-12000), "
                "(5) Output format requirements. "
                "Produce a Configuration Summary."
            ),
            output_filename="p1_intake.md",
        ),
    ], work, base_ctx, verbose)

    intake_ctx = base_ctx + "\n\n" + collect(work, ["p1_intake.md"])

    # -- Phase 2: Literature Strategy ------------------------------------------
    print("\n[Phase 2] Literature strategy", flush=True)
    await run_sequential([
        AgentSpec(
            name="literature_strategist_agent",
            path=f"{AP_AGENTS}/literature_strategist_agent.md",
            task=(
                "Build the literature strategy for the paper. "
                "Produce: (1) Source selection rationale (which sources from Stage 1 to use), "
                "(2) Citation density plan per section, "
                "(3) Evidence-to-argument mapping, "
                "(4) Any gaps requiring additional search."
            ),
            output_filename="p2_lit_strategy.md",
        ),
    ], work, intake_ctx, verbose)

    lit_ctx = intake_ctx + "\n\n" + collect(work, ["p2_lit_strategy.md"])

    # -- Phase 3: Structure ----------------------------------------------------
    print("\n[Phase 3] Structure -- outline + word count allocation", flush=True)
    await run_sequential([
        AgentSpec(
            name="structure_architect_agent",
            path=f"{AP_AGENTS}/structure_architect_agent.md",
            task=(
                "Design the complete paper structure. "
                "Produce: (1) Full section/subsection outline with titles, "
                "(2) Word count allocation per section, "
                "(3) Argument flow map (how sections connect), "
                "(4) Visualization plan (which figures/tables are needed)."
            ),
            output_filename="p3_structure.md",
        ),
    ], work, lit_ctx, verbose)

    struct_ctx = lit_ctx + "\n\n" + collect(work, ["p3_structure.md"])

    # -- Phase 4: Argument + Visualization (parallel) -------------------------
    print("\n[Phase 4] Argument construction + visualization (parallel)", flush=True)
    await run_parallel([
        AgentSpec(
            name="argument_builder_agent",
            path=f"{AP_AGENTS}/argument_builder_agent.md",
            task=(
                "Build detailed claim-evidence-reasoning (CER) chains for each main argument. "
                "Produce: (1) CER chain per major claim, "
                "(2) Counter-argument acknowledgments, "
                "(3) Evidence quality assessment per claim."
            ),
            output_filename="p4_arguments.md",
        ),
        AgentSpec(
            name="visualization_agent",
            path=f"{AP_AGENTS}/visualization_agent.md",
            task=(
                "Plan all figures, tables, and visualizations. "
                "Produce: (1) Figure/table list with descriptions, "
                "(2) Data to display in each, "
                "(3) Markdown representations of key tables, "
                "(4) Figure captions in APA format."
            ),
            output_filename="p4_visualizations.md",
        ),
    ], work, struct_ctx, verbose)

    content_ctx = struct_ctx + "\n\n" + collect(work, ["p4_arguments.md", "p4_visualizations.md"])

    # -- Phase 5: Draft --------------------------------------------------------
    print("\n[Phase 5] Full-text drafting", flush=True)
    await run_sequential([
        AgentSpec(
            name="draft_writer_agent",
            path=f"{AP_AGENTS}/draft_writer_agent.md",
            task=(
                "Write the complete paper draft section by section. "
                "Use the outline, arguments, visualizations, and literature strategy. "
                "Follow the paper type format. "
                "Apply Writing Quality Check: no AI-typical terms, "
                "vary sentence length, no throat-clearing openers. "
                "Include all citations in APA 7.0 with <!--ref:slug--> markers."
            ),
            output_filename="p5_draft.md",
        ),
    ], work, content_ctx, verbose)

    draft_ctx = content_ctx + "\n\n" + collect(work, ["p5_draft.md"])

    # -- Phase 6: Citation compliance + Abstract (parallel) -------------------
    print("\n[Phase 6] Citation compliance + bilingual abstract (parallel)", flush=True)
    await run_parallel([
        AgentSpec(
            name="citation_compliance_agent",
            path=f"{AP_AGENTS}/citation_compliance_agent.md",
            task=(
                "Audit all citations in the draft for APA 7.0 compliance. "
                "Produce: (1) Citation format issues list, "
                "(2) Missing DOI / page numbers, "
                "(3) Corrected citation list."
            ),
            output_filename="p6_citations.md",
        ),
        AgentSpec(
            name="abstract_bilingual_agent",
            path=f"{AP_AGENTS}/abstract_bilingual_agent.md",
            task=(
                "Write the bilingual abstract (English + Traditional Chinese). "
                "Each: 150-250 words, covering background, method, findings, implications. "
                "Also write 5 keywords in both languages."
            ),
            output_filename="p6_abstract.md",
        ),
    ], work, draft_ctx, verbose)

    post_draft_ctx = draft_ctx + "\n\n" + collect(work, ["p6_citations.md", "p6_abstract.md"])

    # -- Phase 7: Internal peer review -----------------------------------------
    print("\n[Phase 7] Internal peer review", flush=True)
    await run_sequential([
        AgentSpec(
            name="peer_reviewer_agent",
            path=f"{AP_AGENTS}/peer_reviewer_agent.md",
            task=(
                "Conduct an internal pre-submission peer review. "
                "Score on 5 dimensions (0-100 each): Originality, Methodology, "
                "Argument Quality, Citation Integrity, Writing Quality. "
                "Produce specific revision recommendations."
            ),
            output_filename="p7_internal_review.md",
        ),
    ], work, post_draft_ctx, verbose)

    review_ctx = post_draft_ctx + "\n\n" + collect(work, ["p7_internal_review.md"])

    # -- Phase 8: Format -------------------------------------------------------
    print("\n[Phase 8] Final formatting", flush=True)
    await run_sequential([
        AgentSpec(
            name="formatter_agent",
            path=f"{AP_AGENTS}/formatter_agent.md",
            task=(
                "Produce the final formatted manuscript. "
                "Incorporate the bilingual abstract and citation corrections. "
                "Format as clean Markdown suitable for Pandoc/LaTeX conversion. "
                "Add YAML frontmatter with title, authors (TBD), date, citation-style."
            ),
            output_filename="p8_manuscript.md",
        ),
    ], work, review_ctx, verbose)

    # -- Collect final output --------------------------------------------------
    manuscript_path = work / "p8_manuscript.md"
    manuscript = manuscript_path.read_text(encoding="utf-8") if manuscript_path.exists() else ""

    summary = (
        f"Paper draft for: {passport.topic}\n"
        f"Manuscript: stage2/p8_manuscript.md ({len(manuscript)} chars)\n"
        f"Key files: p1_intake, p2_lit_strategy, p3_structure, p4_arguments, "
        f"p4_visualizations, p5_draft, p6_citations, p6_abstract, p7_internal_review, p8_manuscript"
    )
    passport.mark_stage_done(STAGE, summary)
    print(f"\n  [OK] Stage 2 complete. Manuscript: {manuscript_path}", flush=True)
    return manuscript
