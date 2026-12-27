# VSTrading agent operating rules

## Scope and authority

Start from the remote default branch (currently `codex/quant-evidence-v79`).
Before editing, check the repository, worktree, upstream, revision and local
changes. Preserve other work. Follow applicable directory and repository
instructions. If safety requirements conflict, stop the affected operation,
explain the conflict and continue independent work.

Independently inspect code and history, diagnose issues, fix routine defects,
refactor without changing behavior, write tests and documentation, create
isolated local branches and run offline validation. Keep changes focused.
Commit reviewed files locally. Push isolated branches and open draft PRs only
within authorized publication scope. Report changes, assumptions, test results,
remaining risks and rollback steps. Distinguish implemented from verified.

## Validation and safety

Use the existing stack. Install Python 3.11 dependencies from
`backend/requirements.lock` and keep `requirements.txt` aligned. Use
`frontend/` for the dashboard. Run the affected checks in
`.github/workflows/`. Use mock mode, isolated SQLite and synthetic data
for CI. Never weaken tests or safety checks to obtain a pass.

Keep broker submission disabled. Use offline, replay or simulated execution.
Keep credentials, tokens, private market data and journals out of Git, logs,
CI and reports. Keep Option Watch off. Never access its session as a fallback.
Agents may research changes offline. Obtain explicit approval before changing
active strategies, risk limits, execution or security policy. Never treat
approval of paper work as authorization to place a real order.

## Cross-repository changes

Identify producers, consumers, owners, schemas and dependency versions first.
Use separate branches and linked PRs within authorized scope. Prefer backward
compatibility. Before merging any dependent change, verify both sides' tests,
shared contracts, pinned versions, rollout order and rollback. If another
repository cannot be tested, record the gap and escalate before merge.

## Escalation

Obtain explicit approval for shared merges, production deployment, destructive
operations, paid services, credential-scope changes, external publication outside
standing authorization, repository rules, permissions and branch protections.
Explain the specific blocker, recommended action and consequences. Continue all
unaffected work without requesting repeat approval.
