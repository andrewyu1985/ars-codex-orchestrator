"""
Stage 5 -- FINALIZE (academic-paper, format-convert mode)

formatter_agent produces the final publication-ready manuscript.
Outputs: Markdown (always) + LaTeX (if requested) + DOCX instructions.
"""

from pathlib import Path

from core import AgentSpec, run_sequential, collect
from core.passport import Passport

AP_AGENTS = "academic-paper/agents"

STAGE = "5_finalize"


async def run(passport: Passport, verbose: bool = True) -> str:
    work = passport.work_dir / "stage5"
    work.mkdir(parents=True, exist_ok=True)

    # Get the latest manuscript (revised if available)
    manuscript = ""
    for candidate in [
        passport.work_dir / "stage4prime" / "p1_second_revision.md",
        passport.work_dir / "stage4" / "p2_revised_manuscript.md",
        passport.work_dir / "stage2" / "p8_manuscript.md",
    ]:
        if candidate.exists():
            manuscript = candidate.read_text(encoding="utf-8")
            break

    # Get citation corrections from stage 2
    citations = collect(passport.work_dir / "stage2", ["p6_citations.md"])
    abstract = collect(passport.work_dir / "stage2", ["p6_abstract.md"])

    context = (
        f"FINAL MANUSCRIPT:\n{manuscript}\n\n"
        f"CITATION CORRECTIONS:\n{citations}\n\n"
        f"BILINGUAL ABSTRACT:\n{abstract}"
    )

    citation_format = passport.options.get("citation_format", "APA 7.0")

    print(f"\n{'='*60}", flush=True)
    print("  STAGE 5 -- FINALIZE", flush=True)
    print(f"{'='*60}", flush=True)

    results = await run_sequential([
        AgentSpec(
            name="formatter_agent",
            path=f"{AP_AGENTS}/formatter_agent.md",
            task=(
                f"Produce the final publication-ready manuscript. "
                f"Citation format: {citation_format}. "
                f"1. Apply all citation corrections. "
                f"2. Insert bilingual abstract at the front. "
                f"3. Format in clean Markdown (Pandoc-compatible). "
                f"4. Add YAML frontmatter. "
                f"5. After Markdown, produce a LaTeX version "
                f"   using the `apa7` document class with XeCJK for bilingual support. "
                f"   Font stack: Times New Roman + Source Han Serif TC + Courier New. "
                f"6. Add AI disclosure statement."
            ),
            output_filename="final_manuscript.md",
        ),
        AgentSpec(
            name="formatter_agent",
            path=f"{AP_AGENTS}/formatter_agent.md",
            task=(
                "Produce the LaTeX source for this paper. "
                "Use apa7 document class, man mode. "
                "Include XeCJK for bilingual abstract. "
                "Include complete bibliography in BibTeX format at the end. "
                "The LaTeX must be compilable with tectonic or xelatex."
            ),
            output_filename="final_manuscript.tex",
        ),
    ], work, context, verbose)

    final_path = work / "final_manuscript.md"
    final_ms = final_path.read_text(encoding="utf-8") if final_path.exists() else ""

    summary = (
        f"Final manuscript produced.\n"
        f"Markdown: stage5/final_manuscript.md\n"
        f"LaTeX: stage5/final_manuscript.tex\n"
        f"DOCX: run `pandoc stage5/final_manuscript.md -o paper.docx`"
    )
    passport.mark_stage_done(STAGE, summary)

    print(f"\n  [OK] Stage 5 complete.", flush=True)
    print(f"    Markdown : {work / 'final_manuscript.md'}", flush=True)
    print(f"    LaTeX    : {work / 'final_manuscript.tex'}", flush=True)
    print(f"    DOCX     : pandoc stage5/final_manuscript.md -o paper.docx", flush=True)
    return final_ms
