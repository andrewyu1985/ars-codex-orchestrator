"""
Stage 6 -- PROCESS SUMMARY

collaboration_depth_agent + AI Self-Reflection Report.
Auto-generates the paper creation process record.
"""

from pathlib import Path
from datetime import datetime

from core import AgentSpec, run_parallel, collect
from core.passport import Passport

PIPELINE_AGENTS = "academic-pipeline/agents"

STAGE = "6_summary"


async def run(passport: Passport, verbose: bool = True) -> str:
    work = passport.work_dir / "stage6"
    work.mkdir(parents=True, exist_ok=True)

    # Collect pipeline timeline from passport
    checkpoints = passport._data.get("checkpoints", [])
    timeline = "\n".join(
        f"  - Stage {cp['stage']}: completed at {cp['completed_at']}"
        for cp in checkpoints
    )

    # Collect all stage summaries
    all_summaries = "\n\n".join(
        f"=== Stage {s} ===\n{passport.stage_summary(s)}"
        for s in ["1_research", "2_write", "2.5_integrity", "3_review",
                  "4_revision", "3prime_rereview", "4.5_final_integrity", "5_finalize"]
        if passport.stage_done(s)
    )

    context = (
        f"PAPER TOPIC: {passport.topic}\n\n"
        f"PIPELINE TIMELINE:\n{timeline}\n\n"
        f"STAGE SUMMARIES:\n{all_summaries}"
    )

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 6 -- PROCESS SUMMARY", flush=True)
    print(f"{'='*60}", flush=True)

    await run_parallel([
        AgentSpec(
            name="collaboration_depth_agent",
            path=f"{PIPELINE_AGENTS}/collaboration_depth_agent.md",
            task=(
                "Evaluate the human-AI collaboration depth across the pipeline. "
                "Score on 4 dimensions (1-100 each): "
                "(1) Delegation Intensity -- how much was delegated vs guided, "
                "(2) Cognitive Vigilance -- human oversight quality, "
                "(3) Cognitive Reallocation -- productive use of AI, "
                "(4) Zone Classification (Zone 1/2/3). "
                "Anti-sycophancy rule: scores >= 70 require specific evidence. "
                "Produce honest assessment."
            ),
            output_filename="collaboration_assessment.md",
        ),
        AgentSpec(
            name="pipeline_orchestrator_agent",
            path=f"{PIPELINE_AGENTS}/pipeline_orchestrator_agent.md",
            task=(
                "Generate the AI Self-Reflection Report. Include: "
                "(1) Pipeline completion statistics (stages completed, total agents run), "
                "(2) Key quality gates passed/flagged, "
                "(3) Sycophancy risk self-assessment (LOW/MEDIUM/HIGH), "
                "(4) Known limitations of this AI-assisted process, "
                "(5) Recommendations for the human researcher. "
                "Include the irony caveat: this self-reflection is itself produced by AI."
            ),
            output_filename="ai_self_reflection.md",
        ),
    ], work, context, verbose)

    # Combine into process record
    collab = collect(work, ["collaboration_assessment.md"])
    reflection = collect(work, ["ai_self_reflection.md"])
    date_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")

    process_record = f"""# Paper Creation Process Record

**Topic:** {passport.topic}
**Generated:** {date_str}
**Pipeline:** ARS Codex Orchestrator v1.0

---

## Pipeline Timeline

{timeline}

---

## Stage Summaries

{all_summaries}

---

## Collaboration Quality Evaluation

{collab}

---

## AI Self-Reflection Report

{reflection}
"""

    record_path = work / "process_record.md"
    record_path.write_text(process_record, encoding="utf-8")

    passport.mark_stage_done(STAGE, f"Process record: stage6/process_record.md")
    print(f"\n  [OK] Stage 6 complete. Process record: {record_path}", flush=True)

    # Final pipeline summary
    print(f"\n{'='*60}", flush=True)
    print("  PIPELINE COMPLETE", flush=True)
    print(f"{'='*60}", flush=True)
    print(f"  Work directory : {passport.work_dir}", flush=True)
    print(f"  Final paper    : stage5/final_manuscript.md", flush=True)
    print(f"  LaTeX source   : stage5/final_manuscript.tex", flush=True)
    print(f"  Process record : stage6/process_record.md", flush=True)
    print(f"  DOCX           : pandoc stage5/final_manuscript.md -o paper.docx", flush=True)
    print(f"{'='*60}\n", flush=True)

    return process_record
