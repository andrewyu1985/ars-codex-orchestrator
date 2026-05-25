"""
Stage 1 -- RESEARCH (deep-research)

13-agent research team in 6 phases:
  Phase 1  (parallel) : research_question_agent + research_architect_agent
  Phase 2  (parallel) : bibliography_agent + source_verification_agent
  Phase 3  (parallel) : synthesis_agent + meta_analysis_agent
                        + risk_of_bias_agent + timeline_extraction_agent
  Phase 4  (single)   : report_compiler_agent
  Phase 5  (parallel) : editor_in_chief_agent + ethics_review_agent
                        + devils_advocate_agent
  Phase 6  (single)   : report_compiler_agent (revision pass)
"""

import asyncio
from pathlib import Path

from core import AgentSpec, run_parallel, run_sequential, collect
from core.passport import Passport

DR = "deep-research/agents"
AP = "academic-pipeline/agents"

STAGE = "1_research"


async def run(topic: str, passport: Passport, verbose: bool = True) -> str:
    work = passport.work_dir / "stage1"
    work.mkdir(parents=True, exist_ok=True)

    topic_ctx = f"Research topic / request:\n{topic}"

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 1 -- DEEP RESEARCH", flush=True)
    print(f"  Topic: {topic}", flush=True)
    print(f"{'='*60}", flush=True)

    # -- Phase 1: Scoping ------------------------------------------------------
    print("\n[Phase 1] Scoping -- formulating RQ + methodology blueprint", flush=True)
    phase1 = await run_parallel([
        AgentSpec(
            name="research_question_agent",
            path=f"{DR}/research_question_agent.md",
            task=(
                "Formulate a clear, focused, answerable research question for this topic. "
                "Produce: (1) Primary RQ, (2) 2-3 sub-questions, (3) scope boundaries, "
                "(4) key constructs. Output as Markdown."
            ),
            output_filename="p1_rq.md",
        ),
        AgentSpec(
            name="research_architect_agent",
            path=f"{DR}/research_architect_agent.md",
            task=(
                "Design the methodological blueprint: research paradigm, method, "
                "data strategy, analytical framework, validity criteria. "
                "Justify each choice in relation to the topic."
            ),
            output_filename="p1_methodology.md",
        ),
    ], work, topic_ctx, verbose)

    scoping_ctx = collect(work, ["p1_rq.md", "p1_methodology.md"])

    # -- Phase 2: Investigation ------------------------------------------------
    print("\n[Phase 2] Investigation -- literature search + source verification", flush=True)
    phase2 = await run_parallel([
        AgentSpec(
            name="bibliography_agent",
            path=f"{DR}/bibliography_agent.md",
            task=(
                "Conduct a systematic literature search for this research question. "
                "Produce: (1) Search strategy (databases, keywords, date range), "
                "(2) Annotated bibliography of 15-25 key sources in APA 7.0, "
                "(3) Inclusion/exclusion criteria."
            ),
            output_filename="p2_bibliography.md",
            context_keys=["p1_rq.md", "p1_methodology.md"],
        ),
        AgentSpec(
            name="source_verification_agent",
            path=f"{DR}/source_verification_agent.md",
            task=(
                "Design a source verification protocol for the research. "
                "Identify: (1) primary databases to cross-check, "
                "(2) known hallucination risk patterns for this domain, "
                "(3) verification checklist for each source type."
            ),
            output_filename="p2_verification.md",
            context_keys=["p1_rq.md"],
        ),
    ], work, scoping_ctx, verbose)

    investigation_ctx = scoping_ctx + "\n\n" + collect(work, ["p2_bibliography.md", "p2_verification.md"])

    # -- Phase 3: Analysis -----------------------------------------------------
    print("\n[Phase 3] Analysis -- synthesis + bias check + timeline", flush=True)
    phase3 = await run_parallel([
        AgentSpec(
            name="synthesis_agent",
            path=f"{DR}/synthesis_agent.md",
            task=(
                "Synthesize findings across the bibliography. "
                "Produce: (1) Thematic synthesis (3-5 themes), "
                "(2) Evidence conflict map, (3) Knowledge gaps, "
                "(4) Theoretical framework connections."
            ),
            output_filename="p3_synthesis.md",
        ),
        AgentSpec(
            name="meta_analysis_agent",
            path=f"{DR}/meta_analysis_agent.md",
            task=(
                "Assess quantitative evidence quality. "
                "Produce: (1) Effect size patterns if available, "
                "(2) Study heterogeneity assessment, "
                "(3) Statistical evidence summary."
            ),
            output_filename="p3_meta.md",
        ),
        AgentSpec(
            name="risk_of_bias_agent",
            path=f"{DR}/risk_of_bias_agent.md",
            task=(
                "Assess risk of bias across the literature. "
                "Produce: (1) Bias type assessment per key study, "
                "(2) Overall evidence quality rating, "
                "(3) Limitations to flag in the report."
            ),
            output_filename="p3_bias.md",
        ),
        AgentSpec(
            name="timeline_extraction_agent",
            path=f"{DR}/timeline_extraction_agent.md",
            task=(
                "Extract the chronological development of this research area. "
                "Produce: (1) Timeline of key events/publications, "
                "(2) Temporal citation integrity notes, "
                "(3) Field evolution narrative."
            ),
            output_filename="p3_timeline.md",
        ),
    ], work, investigation_ctx, verbose)

    analysis_ctx = investigation_ctx + "\n\n" + collect(work, [
        "p3_synthesis.md", "p3_meta.md", "p3_bias.md", "p3_timeline.md"
    ])

    # -- Phase 4: Composition --------------------------------------------------
    print("\n[Phase 4] Composition -- compiling full APA 7.0 research report", flush=True)
    await run_sequential([
        AgentSpec(
            name="report_compiler_agent",
            path=f"{DR}/report_compiler_agent.md",
            task=(
                "Compile the complete APA 7.0 research report from all analysis phases. "
                "Include: Executive Summary, Background, Methodology, Literature Review, "
                "Synthesis & Discussion, Knowledge Gaps, Conclusion, Full Bibliography. "
                "Apply Writing Quality Check: avoid AI-typical terms, vary sentence length, "
                "no throat-clearing openers."
            ),
            output_filename="p4_report_draft.md",
        ),
    ], work, analysis_ctx, verbose)

    draft_ctx = analysis_ctx + "\n\n" + collect(work, ["p4_report_draft.md"])

    # -- Phase 5: Review -------------------------------------------------------
    print("\n[Phase 5] Review -- editorial + ethics + devil's advocate", flush=True)
    await run_parallel([
        AgentSpec(
            name="editor_in_chief_agent",
            path=f"{DR}/editor_in_chief_agent.md",
            task=(
                "Editorial review of the research report. "
                "Assess: (1) Argument coherence, (2) Evidence-claim alignment, "
                "(3) Citation accuracy signals, (4) Structural clarity. "
                "Provide specific revision instructions."
            ),
            output_filename="p5_editorial.md",
        ),
        AgentSpec(
            name="ethics_review_agent",
            path=f"{DR}/ethics_review_agent.md",
            task=(
                "Ethics review of the research report. "
                "Check: (1) Research ethics compliance, (2) Data representation ethics, "
                "(3) AI disclosure requirements, (4) Bias in framing."
            ),
            output_filename="p5_ethics.md",
        ),
        AgentSpec(
            name="devils_advocate_agent",
            path=f"{DR}/devils_advocate_agent.md",
            task=(
                "Challenge the report's core arguments. "
                "Using the Concession Threshold Protocol: "
                "(1) Identify the 3 strongest counter-arguments, "
                "(2) Score each argument's vulnerability (1-5), "
                "(3) Suggest how to address each vulnerability."
            ),
            output_filename="p5_devils_advocate.md",
            model="o3",
        ),
    ], work, draft_ctx, verbose)

    review_ctx = draft_ctx + "\n\n" + collect(work, [
        "p5_editorial.md", "p5_ethics.md", "p5_devils_advocate.md"
    ])

    # -- Phase 6: Revision -----------------------------------------------------
    print("\n[Phase 6] Revision -- final polished report", flush=True)
    await run_sequential([
        AgentSpec(
            name="report_compiler_agent",
            path=f"{DR}/report_compiler_agent.md",
            task=(
                "Revise the research report based on editorial, ethics, and "
                "devil's advocate feedback. Address ALL review points. "
                "Produce the final polished APA 7.0 report."
            ),
            output_filename="p6_report_final.md",
        ),
    ], work, review_ctx, verbose)

    # -- Collect final output --------------------------------------------------
    final_report_path = work / "p6_report_final.md"
    final_report = final_report_path.read_text(encoding="utf-8") if final_report_path.exists() else ""

    # Save summary to passport
    summary = f"Research report on: {topic}\n\nKey files in stage1/:\n"
    for f in sorted(work.glob("*.md")):
        summary += f"  - {f.name}\n"
    summary += f"\nFinal report: stage1/p6_report_final.md ({len(final_report)} chars)"

    passport.mark_stage_done(STAGE, summary)
    print(f"\n  [OK] Stage 1 complete. Report: {final_report_path}", flush=True)
    return final_report
