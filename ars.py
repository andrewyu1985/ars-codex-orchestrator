#!/usr/bin/env python3
"""
ARS Codex Orchestrator -- Academic Research Skills for Codex CLI
Full 10-stage pipeline matching the Claude Code ARS experience.

Usage:
  python ars.py "Your research topic"
  python ars.py "Topic" --entry 3 --work-dir ./my-run
  python ars.py --resume ./my-run
  python ars.py --status ./my-run

Env vars:
  ARS_CLAIM_AUDIT=1    Enable L3 claim-faithfulness audit at Stage 4.5
  ARS_VERBOSE=0        Suppress per-agent progress output
"""

import argparse
import asyncio
import sys
import os
from datetime import datetime
from pathlib import Path

# -- dependency check ----------------------------------------------------------

def check_deps():
    missing = []
    try:
        import yaml
    except ImportError:
        missing.append("pyyaml")
    if missing:
        print(f"Missing dependencies: {', '.join(missing)}")
        print(f"Install with: pip install {' '.join(missing)}")
        sys.exit(1)

    import shutil
    if not shutil.which("codex"):
        print("ERROR: 'codex' CLI not found. Install with: npm install -g @openai/codex")
        sys.exit(1)

    skills_root = Path.home() / ".codex" / "skills" / "academic-research-suite"
    if not skills_root.exists():
        print("ERROR: academic-research-suite skill not installed.")
        print("Install with:")
        print('  python "$HOME/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py" \\')
        print('    --repo Imbad0202/academic-research-skills-codex \\')
        print('    --ref main --path skills/academic-research-suite --method git')
        sys.exit(1)


# -- checkpoint prompt ---------------------------------------------------------

def checkpoint(stage_name: str, passport, auto: bool = False) -> bool:
    """Ask user to confirm before proceeding. Returns False to abort."""
    passport.display_status()
    if auto:
        return True
    print(f"\n  Completed: {stage_name}")
    print("  Options: [Enter] continue  |  [s] skip to next  |  [q] quit\n")
    try:
        ans = input("  > ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("\nAborted.")
        return False
    return ans != "q"


# -- pipeline runner ------------------------------------------------------------

async def run_pipeline(
    topic: str,
    entry_stage: int,
    work_dir: Path,
    auto: bool,
    verbose: bool,
):
    from core.passport import Passport
    from stages import (
        stage1_research, stage2_write, stage25_integrity,
        stage3_review, stage4_revision, stage3prime_rereview,
        stage45_final_integrity, stage5_finalize, stage6_summary,
    )

    passport = Passport(work_dir)
    passport.topic = topic

    print(f"\n{'='*60}")
    print("  ARS CODEX ORCHESTRATOR -- Full Academic Pipeline")
    print(f"  Topic : {topic}")
    print(f"  Work  : {work_dir}")
    print(f"  Entry : Stage {entry_stage}")
    print(f"{'='*60}")

    research_output = ""
    manuscript = ""
    review_decision = ""
    revised_ms = ""

    # -- Stage 1: Research ------------------------------------------------------
    if entry_stage <= 1:
        if not passport.stage_done("1_research"):
            research_output = await stage1_research.run(topic, passport, verbose)
        else:
            print("\n  [Stage 1] Already completed -- skipping")
            research_output = passport.stage_summary("1_research")
        if not checkpoint("Stage 1: Research", passport, auto):
            return

    # -- Stage 2: Write ---------------------------------------------------------
    if entry_stage <= 2:
        if not passport.stage_done("2_write"):
            manuscript = await stage2_write.run(passport, research_output, verbose)
        else:
            print("\n  [Stage 2] Already completed -- skipping")
            ms_path = work_dir / "stage2" / "p8_manuscript.md"
            manuscript = ms_path.read_text(encoding="utf-8") if ms_path.exists() else ""
        if not checkpoint("Stage 2: Write", passport, auto):
            return

    # -- Stage 2.5: Integrity (mandatory) --------------------------------------
    if not passport.stage_done("2.5_integrity"):
        await stage25_integrity.run(passport, manuscript, verbose)
    else:
        print("\n  [Stage 2.5] Already completed -- skipping")
    if not checkpoint("Stage 2.5: Integrity", passport, auto):
        return

    # -- Stage 3: Review --------------------------------------------------------
    if entry_stage <= 3:
        if not passport.stage_done("3_review"):
            review_decision = await stage3_review.run(passport, manuscript, verbose)
        else:
            print("\n  [Stage 3] Already completed -- skipping")
            dec_path = work_dir / "stage3" / "p2_editorial_decision.md"
            review_decision = dec_path.read_text(encoding="utf-8") if dec_path.exists() else ""
        if not checkpoint("Stage 3: Peer Review", passport, auto):
            return

    # -- Stage 4: Revision ------------------------------------------------------
    if entry_stage <= 4:
        if not passport.stage_done("4_revision"):
            revised_ms = await stage4_revision.run(passport, manuscript, review_decision, verbose)
        else:
            print("\n  [Stage 4] Already completed -- skipping")
            rev_path = work_dir / "stage4" / "p2_revised_manuscript.md"
            revised_ms = rev_path.read_text(encoding="utf-8") if rev_path.exists() else ""
        if not checkpoint("Stage 4: Revision", passport, auto):
            return

    # -- Stage 3': Re-review ----------------------------------------------------
    if not passport.stage_done("3prime_rereview"):
        rereview_decision = await stage3prime_rereview.run(passport, revised_ms, verbose)
    else:
        print("\n  [Stage 3'] Already completed -- skipping")
        rereview_decision = passport.stage_summary("3prime_rereview")
    if not checkpoint("Stage 3': Re-review", passport, auto):
        return

    # Check if second revision is needed
    rereview_text = (work_dir / "stage3prime" / "rereview_decision.md")
    needs_second_revision = False
    if rereview_text.exists():
        text = rereview_text.read_text(encoding="utf-8").upper()
        needs_second_revision = "SECOND REVISION" in text or "MAJOR REVISION" in text

    if needs_second_revision and not passport.stage_done("4prime_rerevise"):
        print("\n  Re-review requests second revision...", flush=True)
        work_4p = work_dir / "stage4prime"
        work_4p.mkdir(exist_ok=True)
        rereview_ctx = (
            f"MANUSCRIPT:\n{revised_ms}\n\n"
            f"RE-REVIEW DECISION:\n{rereview_decision}"
        )
        from core import AgentSpec, run_sequential
        AP_AGENTS = "academic-paper/agents"
        results = await run_sequential([
            AgentSpec(
                name="draft_writer_agent",
                path=f"{AP_AGENTS}/draft_writer_agent.md",
                task=(
                    "Write the second revised manuscript addressing all "
                    "remaining issues from the re-review. "
                    "Output the complete revised paper."
                ),
                output_filename="p1_second_revision.md",
            ),
        ], work_4p, rereview_ctx, verbose)
        revised_ms_path = work_4p / "p1_second_revision.md"
        revised_ms = revised_ms_path.read_text(encoding="utf-8") if revised_ms_path.exists() else revised_ms
        passport.mark_stage_done("4prime_rerevise", "Second revision completed")
        if not checkpoint("Stage 4': Second revision", passport, auto):
            return

    # -- Stage 4.5: Final Integrity (mandatory) ---------------------------------
    if not passport.stage_done("4.5_final_integrity"):
        await stage45_final_integrity.run(passport, revised_ms, verbose)
    else:
        print("\n  [Stage 4.5] Already completed -- skipping")
    if not checkpoint("Stage 4.5: Final Integrity", passport, auto):
        return

    # -- Stage 5: Finalize ------------------------------------------------------
    if not passport.stage_done("5_finalize"):
        await stage5_finalize.run(passport, verbose)
    else:
        print("\n  [Stage 5] Already completed -- skipping")
    if not checkpoint("Stage 5: Finalize", passport, auto):
        return

    # -- Stage 6: Summary -------------------------------------------------------
    if not passport.stage_done("6_summary"):
        await stage6_summary.run(passport, verbose)

    passport.display_status()


# -- CLI ------------------------------------------------------------------------

def main():
    check_deps()

    parser = argparse.ArgumentParser(
        description="ARS Codex Orchestrator -- Full Academic Research Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "topic",
        nargs="?",
        help="Research topic or paper request",
    )
    parser.add_argument(
        "--entry", "-e",
        type=int,
        default=1,
        choices=[1, 2, 3, 4],
        metavar="{1,2,3,4}",
        help="Entry stage: 1=research, 2=write, 3=review, 4=revision (default: 1)",
    )
    parser.add_argument(
        "--work-dir", "-w",
        type=Path,
        default=None,
        help="Working directory (default: auto-named from topic)",
    )
    parser.add_argument(
        "--resume", "-r",
        type=Path,
        default=None,
        metavar="WORK_DIR",
        help="Resume a previous pipeline run from its work directory",
    )
    parser.add_argument(
        "--status",
        type=Path,
        default=None,
        metavar="WORK_DIR",
        help="Show status of a pipeline run",
    )
    parser.add_argument(
        "--auto", "-y",
        action="store_true",
        help="Auto-proceed through all checkpoints without prompting",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress per-agent progress output",
    )
    args = parser.parse_args()

    # Handle --status
    if args.status:
        from core.passport import Passport
        Passport(args.status).display_status()
        return

    # Handle --resume
    if args.resume:
        if not args.resume.exists():
            print(f"ERROR: Work directory not found: {args.resume}")
            sys.exit(1)
        import yaml
        passport_path = args.resume / "passport.yaml"
        with passport_path.open() as f:
            data = yaml.safe_load(f)
        topic = data.get("topic", "unknown")
        print(f"Resuming: {topic}")
        asyncio.run(run_pipeline(
            topic=topic,
            entry_stage=1,
            work_dir=args.resume,
            auto=args.auto,
            verbose=not args.quiet,
        ))
        return

    # Normal run
    if not args.topic:
        parser.print_help()
        sys.exit(1)

    # Auto-generate work directory
    if args.work_dir:
        work_dir = args.work_dir
    else:
        slug = args.topic[:40].lower()
        slug = "".join(c if c.isalnum() else "-" for c in slug).strip("-")
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        work_dir = Path(f"ars-run-{slug}-{ts}")

    work_dir.mkdir(parents=True, exist_ok=True)
    print(f"\nWork directory: {work_dir.resolve()}")

    asyncio.run(run_pipeline(
        topic=args.topic,
        entry_stage=args.entry,
        work_dir=work_dir,
        auto=args.auto,
        verbose=not args.quiet,
    ))


if __name__ == "__main__":
    main()
