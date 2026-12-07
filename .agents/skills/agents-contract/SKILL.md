---
name: agents-contract
description: Use for software engineering tasks, bug fixes, refactors, verification discipline, parallel builder fan-out, or session handover.
license: MIT
metadata:
  version: "2.0.0"
---

# Agents Contract

Execution router for the lean `lowheat` operating contract.

## When to Load References

- Read `references/contract.md` for full precedence, task sizing, safety gates, and engineering standards.
- Read `references/loop.md` for multi-step work loops, 3-attempt retry limits, parallel `builder` fan-out, and session handover format.

## Execution Checklist

1. **Read context first:** Check project `RULES.md` (if present) and target source files before editing.
2. **Size the task:**
   - **Trivial:** Execute directly and verify; skip extra process.
   - **Standard / High-Risk:** State concise plan -> apply smallest complete diff -> run fresh verification after final edit.
3. **Honor safety gates:** Ask explicit user approval before `git commit`, `git push`, destructive operations, or credential changes. Trigger `ship-check-contract` on Security STOP boundaries or shared-branch merges.
4. **Use tools pragmatically:** Native `Read`/`Grep`/`Glob` for exact content; optional `rtk` for noisy command output and `semble` for semantic discovery if installed; check `--help` instead of guessing flags.
5. **Report clearly:** Name modified files, exact verification commands/results, and any deferred risks. For mid-task pauses, emit the 5-part handover from `references/loop.md`.
