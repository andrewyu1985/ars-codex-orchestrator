"""
core/executor.py -- parallel and sequential agent execution.

run_parallel(agents)   -> runs all agents concurrently via asyncio.gather
run_sequential(agents) -> runs agents one by one, passing output forward
"""

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Awaitable, Optional

from .runner import run_agent


@dataclass
class AgentSpec:
    name: str
    path: str
    task: str
    output_filename: str
    model: Optional[str] = None
    # context_keys: list of output_filename from agents whose output this agent needs
    context_keys: list = field(default_factory=list)


async def run_parallel(
    specs: list[AgentSpec],
    work_dir: Path,
    shared_context: str = "",
    verbose: bool = True,
) -> dict[str, str]:
    """
    Run all AgentSpec entries in parallel.
    Returns dict {output_filename: output_text}.
    """
    if verbose:
        names = [s.name for s in specs]
        print(f"\n  >> Parallel: {names}", flush=True)

    tasks = [
        run_agent(
            agent_name=spec.name,
            agent_path=spec.path,
            task=spec.task,
            context=shared_context,
            output_path=work_dir / spec.output_filename,
            model=spec.model,
            verbose=verbose,
        )
        for spec in specs
    ]
    results = await asyncio.gather(*tasks)
    return {spec.output_filename: result for spec, result in zip(specs, results)}


async def run_sequential(
    specs: list[AgentSpec],
    work_dir: Path,
    initial_context: str = "",
    verbose: bool = True,
) -> dict[str, str]:
    """
    Run AgentSpec entries sequentially.
    Each agent receives the accumulated context from all previous agents.
    """
    outputs: dict[str, str] = {}
    accumulated_context = initial_context

    for spec in specs:
        if verbose:
            print(f"\n  >> Sequential: {spec.name}", flush=True)

        # Build context: shared initial + any specific upstream outputs
        if spec.context_keys:
            extra = "\n\n".join(
                f"=== {k} ===\n{outputs[k]}"
                for k in spec.context_keys
                if k in outputs
            )
            context = f"{accumulated_context}\n\n{extra}" if extra else accumulated_context
        else:
            context = accumulated_context

        result = await run_agent(
            agent_name=spec.name,
            agent_path=spec.path,
            task=spec.task,
            context=context,
            output_path=work_dir / spec.output_filename,
            model=spec.model,
            verbose=verbose,
        )
        outputs[spec.output_filename] = result
        accumulated_context = f"{accumulated_context}\n\n=== {spec.name} output ===\n{result}"

    return outputs


async def run_mixed(
    phase_groups: list[tuple[str, list[AgentSpec]]],
    work_dir: Path,
    initial_context: str = "",
    verbose: bool = True,
) -> dict[str, str]:
    """
    Run multiple phase groups.
    Each group is either 'parallel' or 'sequential'.
    Groups run sequentially; within each group agents run as specified.

    phase_groups: [("parallel", [spec1, spec2]), ("sequential", [spec3]), ...]
    """
    all_outputs: dict[str, str] = {}
    context = initial_context

    for group_type, specs in phase_groups:
        if group_type == "parallel":
            results = await run_parallel(specs, work_dir, context, verbose)
        else:
            results = await run_sequential(specs, work_dir, context, verbose)

        all_outputs.update(results)
        # Append all outputs from this group into context for next group
        group_text = "\n\n".join(
            f"=== {fname} ===\n{text}" for fname, text in results.items()
        )
        context = f"{context}\n\n{group_text}"

    return all_outputs


def collect(work_dir: Path, filenames: list[str]) -> str:
    """Concatenate multiple agent output files into a single context string."""
    parts = []
    for fname in filenames:
        p = work_dir / fname
        if p.exists():
            parts.append(f"=== {fname} ===\n{p.read_text(encoding='utf-8')}")
    return "\n\n".join(parts)
