"""
core/runner.py -- single-agent Codex executor.

Each agent is a `codex exec` call with the full ARS role definition + context.
Output is captured via --output-last-message and returned as text.
"""

import asyncio
import os
import re
import sys
from pathlib import Path
from typing import Optional

SKILLS_ROOT = Path.home() / ".codex" / "skills" / "academic-research-suite" / "ars"

# Models: heavy analysis -> o3, standard -> gpt-4.1
HEAVY_AGENTS = {
    "integrity_verification_agent",
    "claim_ref_alignment_audit_agent",
    "devils_advocate_agent",
    "devils_advocate_reviewer_agent",
    "editorial_synthesizer_agent",
    "report_compiler_agent",
}

# Model override: set ARS_MODEL env var to force a specific model for all agents.
# Leave unset to use the Codex default (recommended for ChatGPT accounts).
ARS_MODEL_OVERRIDE = os.environ.get("ARS_MODEL", "")


def agent_model(agent_name: str) -> Optional[str]:
    """Return model string or None to use Codex default."""
    if ARS_MODEL_OVERRIDE:
        return ARS_MODEL_OVERRIDE
    return None  # use Codex configured default


async def run_agent(
    agent_name: str,
    agent_path: str,
    task: str,
    context: str,
    output_path: Path,
    model: Optional[str] = None,
    verbose: bool = True,
) -> str:
    """
    Run one ARS agent via `codex exec` and return its output text.

    agent_name  -- human-readable name, e.g. "synthesis_agent"
    agent_path  -- path relative to SKILLS_ROOT, e.g. "deep-research/agents/synthesis_agent.md"
    task        -- what this agent must produce right now
    context     -- text from previous stages fed as input
    output_path -- where to write the agent's output file
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)

    role_def = _load_role(agent_path)
    prompt = _build_prompt(agent_name, role_def, context, task)
    selected_model = model or agent_model(agent_name)

    if verbose:
        print(f"  [{agent_name}] starting ({selected_model})", flush=True)

    # Run codex exec via subprocess.run inside a thread-pool executor.
    # This avoids asyncio subprocess issues on Windows while still allowing
    # true parallel execution via asyncio.gather -> multiple threads.
    import subprocess

    out_escaped = str(output_path).replace("\\", "/")
    model_flag = f" --model {selected_model}" if selected_model else ""

    def _run_sync():
        if sys.platform == "win32":
            # On Windows: use cmd /c so codex.cmd and node.exe are resolved correctly
            cmd_str = (
                f"codex exec"
                f"{model_flag}"
                f" --skip-git-repo-check"
                f" --dangerously-bypass-approvals-and-sandbox"
                f' --output-last-message "{out_escaped}"'
                f" -"
            )
            return subprocess.run(
                ["cmd", "/c", cmd_str],
                input=prompt.encode("utf-8"),
                capture_output=True,
                timeout=600,
                env={**os.environ},
            )
        else:
            bash_cmd = (
                f"codex exec"
                f"{model_flag}"
                f" --skip-git-repo-check"
                f" --dangerously-bypass-approvals-and-sandbox"
                f' --output-last-message "{out_escaped}"'
                f" -"
            )
            return subprocess.run(
                ["bash", "-c", bash_cmd],
                input=prompt.encode("utf-8"),
                capture_output=True,
                timeout=600,
                env={**os.environ},
            )

    loop = asyncio.get_event_loop()
    completed = await loop.run_in_executor(None, _run_sync)
    stdout = completed.stdout
    stderr = completed.stderr

    result = ""
    if output_path.exists() and output_path.stat().st_size > 0:
        result = output_path.read_text(encoding="utf-8")
    else:
        result = stdout.decode(errors="replace").strip()
        if result:
            output_path.write_text(result, encoding="utf-8")

    if verbose:
        preview = result[:80].replace("\n", " ")
        print(f"  [{agent_name}] done -- {len(result)} chars: {preview}...", flush=True)

    return result


def _load_role(agent_path: str) -> str:
    agent_file = SKILLS_ROOT / agent_path
    if not agent_file.exists():
        return f"# {Path(agent_path).stem.replace('_', ' ').title()}\n\nAct as a senior academic research specialist for this role."
    text = agent_file.read_text(encoding="utf-8")
    # Strip YAML frontmatter
    text = re.sub(r"^---.*?---\s*\n", "", text, flags=re.DOTALL)
    return text.strip()


def _build_prompt(agent_name: str, role_def: str, context: str, task: str) -> str:
    ctx_block = (
        f"<INPUT_FROM_PIPELINE>\n{context}\n</INPUT_FROM_PIPELINE>"
        if context.strip()
        else "<INPUT_FROM_PIPELINE>(no prior stage output -- this is Stage 1)</INPUT_FROM_PIPELINE>"
    )
    return f"""=== ARS PIPELINE -- AGENT: {agent_name} ===

You are acting as **{agent_name}** in the Academic Research Skills (ARS) multi-agent pipeline.

CRITICAL RULES:
- Do NOT ask clarifying questions.
- Do NOT execute shell commands.
- Produce your complete deliverable as your final response.
- Respond in Markdown.
- Stay strictly within your assigned phase boundary.

{role_def}

---

{ctx_block}

---

<YOUR_TASK>
{task}
</YOUR_TASK>

Write your complete deliverable now. Begin immediately."""
