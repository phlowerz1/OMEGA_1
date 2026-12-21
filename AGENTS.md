# Development operating rules

Effective 2026-12-21. Apply these project-local rules to automated and human development. They augment existing acceptance contracts; they do not authorize spending or deployment.

## Engineering policy — activated
- Ponytail-inspired: inspect affected code and callers first; prefer existing helpers, standard library and existing dependencies. Implement the smallest complete change. Never remove validation, error handling, accessibility or security to reduce lines.
- Agent Skills-inspired: specify acceptance and rollback, establish a baseline, implement a small slice, reproduce defects with failing tests, verify regression tests, then review correctness, clarity, architecture, security and performance. Report exact commands/results, unchanged features, and untested claims. No empty passing checks, fabricated evidence or silent test bypasses.
- Use small additive commits and verify the remote diff. Do not accept benchmark savings until measured on this project. No automatic upstream plugin hooks, global installation, or approval bypass.

## Graphify — opt-in local developer integration
Verified isolated Python 3.12 smoke with graphifyy==0.9.132; upstream requires Python >=3.11.5,<3.15. Use a disposable virtual environment, not project runtime dependencies. Review dependency lock and advisories before persistent deployment.
1. Copy only explicitly reviewed code files (no secrets, private content, symlinks or credentials) to a disposable directory outside the tracked checkout.
2. In a disposable virtualenv install the pinned release: `python -m pip install --only-binary=:all: graphifyy==0.9.132`.
3. From that disposable source directory, run `env -i PATH="$PATH" HOME="$PWD" GRAPHIFY_BACKEND=none /absolute/path/to/venv/bin/graphify extract . --code-only --max-workers 1`.
4. Inspect graphify-out/graph.json locally; use `graphify callers SYMBOL` or `graphify def SYMBOL` with the same clean environment. Cross-check with source. Keep outputs outside repositories; do not merge private project graphs or enable global indexes, semantic backends, hooks, watchdog services, or external graph exports.
5. Record corpus, version, actual node/edge counts and query correctness. An inferred edge is not proof; use source and tests. Stale graphs are not authoritative.

## OmniRoute — hold, not installed
Candidate v3.8.56 is a separate OpenAI-compatible gateway (Node >=22.22.2 <23 or >=24 <27); no direct replacement for existing LiteLLM/routing. No automatic provider enrollment, credential import, paid fallback, TLS interception, quota circumvention or external routing. Before activation, review exact package and dependency security, license, provider terms and data handling; benchmark against existing routing in loopback with mock providers, explicit allowlist, no paid fallback, max request budget, redacted logs, auth and fail-closed behavior. Free-tier claims are not guaranteed free usage. Require verified isolated test and owner approval for external credential use.

## Audit sources and scope
- https://github.com/DietrichGebert/ponytail — MIT, skill blob d64edd32265ba21cbf5270158f04e97d96925f27.
- https://github.com/addyosmani/agent-skills — MIT, review skill blob 24607e441094e345150cdf714bc86c11f928d987; TDD blob aa28050a4533a06fdd02e50102649705878e0b24.
- https://github.com/Graphify-Labs/graphify — Apache-2.0 package declaration; pyproject blob 4d2a8e8b6e33d66089b44c0839f6d727abc60516.
- https://github.com/cheaper-inference/OmniRoute — MIT declaration, package blob 6db2f539135f551cf6ca0d1b4a56bea0990d1440, security policy blob e3b12170f9454bc95c3ed2066c0366a7d8db87da.
These are reviewed upstream artifacts and independently written policy adaptations, not a complete source/security audit, native plugin install or measured performance guarantee.

## Project-specific verification
Read docs/preview-handoff.md and docs/omega-11-acceptance.md. Preserve existing task, memory, event and cost interfaces; do not modify FanDuel or execute live trades. Graphify smoke corpus: experiments/context_trial.py (13 nodes, 12 edges on 2026-12-21; syntax compile passed, MCP integration was not rerun). Context-mode is complementary, not replaced.
