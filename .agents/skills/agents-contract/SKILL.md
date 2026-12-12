---
name: agents-contract
description: Use for software engineering tasks, bug fixes, refactors, verification discipline, parallel builder fan-out, or session handover.
license: MIT
metadata:
  version: "2.0.4"
---

# Agents Contract

Execution router for the lean `lowheat` operating contract.

## Skip or Apply

| Situation | Do |
|---|---|
| Typo, one-line tweak, factual question, nothing written to disk | Execute directly; skip this skill and its references |
| Ordinary bug fix or scoped change | Checklist below; if `AGENTS.md` is not already in context, read `references/contract.md` first |
| Multi-step work, fan-out, retry loop, or a pause/handover | Checklist + `references/loop.md` |
| High-Risk change, security boundary, shared-branch merge, pre-ship | Stop; hand off to `ship-check-contract` |

## Reference by Symptom

| Symptom | Read |
|---|---|
| Unsure of precedence, sizing, gates, or engineering standards | `references/contract.md`, only if `AGENTS.md` is not already in context |
| Do not know the step order, retry cap, fan-out rules, or handover shape | `references/loop.md` |
| Dispatching or briefing a builder unit | `references/builder.md` |
| Choosing between competing designs | `references/loop.md` §5 |
| Need a review verdict or ship gate | `ship-check-contract` skill |

## Checklist

1. **Read first:** project `RULES.md` (if present) and the target files before editing.
2. **Size:** Trivial -> execute and verify. Standard/High-Risk -> plan, smallest complete diff, verify after the final edit. Escalate to High-Risk the moment scope grows.
3. **Gates:** explicit user approval before `git commit`, `git push`, branch deletion or history rewrites, destructive actions, credential handling or exposure, or changes outside the target workspace; approving a plan is not approving the commit.
4. **Tools:** harness-native read/search for exact content; `rtk` for noisy output and `semble` for discovery if installed; read `--help` instead of guessing flags.
5. **Report:** `Changed -> Verified -> Risks -> Next`. On a mid-task pause, emit the 5-part handover from `references/loop.md`.
