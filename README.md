# ARS Codex Orchestrator

Full 10-stage academic research pipeline for [Codex CLI](https://github.com/openai/codex) — the same multi-agent experience as the Claude Code ARS plugin, but running entirely through Codex.

38 agents work in parallel and sequentially across 10 stages: deep research → paper writing → peer review → revision → re-review → final checks → LaTeX/Markdown output.

## Requirements

- [Node.js](https://nodejs.org) (LTS)
- [Codex CLI](https://github.com/openai/codex): `npm install -g @openai/codex`
- Codex account: `codex login`
- Python 3.10+
- [academic-research-suite](https://github.com/Imbad0202/academic-research-skills-codex) skill (installed automatically)

## Install

**Windows (PowerShell):**
```powershell
.\install.ps1
```

**Linux / macOS:**
```bash
chmod +x install.sh && ./install.sh
```

## Usage

```bash
# Full pipeline (interactive checkpoints)
python ars.py "Your research topic"

# Fully automatic, no prompts
python ars.py "Your research topic" --auto

# Start from writing stage (skip research)
python ars.py "Your topic" --entry 2 --auto

# Start from review stage
python ars.py "Your topic" --entry 3 --auto

# Resume interrupted run
python ars.py --resume ./ars-run-your-topic-20260525/

# Check status of a run
python ars.py --status ./ars-run-your-topic-20260525/
```

## Output

```
ars-run-<topic>-<timestamp>/
├── passport.yaml               # pipeline state
├── stage1/
│   └── p6_report_final.md      # research report
├── stage2/
│   └── p5_draft.md             # full paper draft
├── stage3/
│   └── p2_editorial_decision.md
├── stage4/
│   └── p2_revised_manuscript.md
└── stage5/
    ├── final_manuscript.md     # FINAL PAPER (Markdown)
    └── final_manuscript.tex    # FINAL PAPER (LaTeX)
```

Convert to DOCX:
```bash
pandoc stage5/final_manuscript.md -o paper.docx
```

## Pipeline Stages

| Stage | Agents | What happens |
|-------|--------|-------------|
| 1 Research | 13 | RQ + methodology + bibliography + synthesis + meta-analysis + bias check |
| 2 Write | 12 | Intake + structure + arguments + drafting + citations + abstract + review |
| 2.5 Integrity | 2 | Mandatory integrity + compliance gate |
| 3 Peer Review | 7 | Field analysis + 5 parallel reviewers + editorial synthesis |
| 4 Revision | 3 | Revision checklist + revised manuscript + response to reviewers |
| 3' Re-review | 4 | 3 reviewers + editorial synthesis |
| 4' 2nd Revision | 1 | Only if re-review requests it |
| 4.5 Final Check | 2 | Mandatory final integrity gate |
| 5 Finalize | 1 | Formatted Markdown + LaTeX output |
| 6 Summary | 2 | Collaboration depth + process record |

## Options

| Flag | Description |
|------|-------------|
| `--auto` / `-y` | Skip all confirmation prompts |
| `--quiet` / `-q` | Suppress per-agent progress output |
| `--entry N` | Entry stage: 1=research, 2=write, 3=review, 4=revision |
| `--work-dir DIR` | Custom output directory |
| `--resume DIR` | Resume from a previous run |
| `--status DIR` | Show run status |

## Environment Variables

| Variable | Effect |
|----------|--------|
| `ARS_MODEL=gpt-4.1` | Force a specific model for all agents |
| `ARS_CLAIM_AUDIT=1` | Enable claim-faithfulness audit at Stage 4.5 |

## Notes

- **ChatGPT account**: model selection is not supported — the orchestrator automatically uses the Codex default model. No configuration needed.
- **Resumable**: if a run is interrupted, resume with `--resume`. All completed stages are saved in `passport.yaml`.
- **Duration**: full pipeline ~40-90 minutes depending on API speed.

## Based on

[academic-research-suite](https://github.com/Imbad0202/academic-research-skills-codex) by [@Imbad0202](https://github.com/Imbad0202)
