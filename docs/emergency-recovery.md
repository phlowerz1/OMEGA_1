# OMEGA emergency recovery — integrated local preview

Recovery checkpoint: d99d1d195ee80fa19614ac0ab29135ff88ca99f2. Additive only; earlier experiments unchanged.

## Reproduce
From repository root, Python 3.12 with SQLite FTS5 and secure-delete support (tested SQLite 3.55.0):
```sh
python3 experiments/hippocampus_smoke.py
python3 experiments/homeostasis_smoke.py
python3 experiments/sentinel_smoke.py
python3 experiments/omega_recovery.py --test
```
Verified locally: 7 memory, 5 recovery, 11 authorization/event assertions and 4 integrated unittest cases (including HTTP requests, restart, cross-project denial, and specialist routing). Source fetched from remote commit and compared byte-for-byte.

## Run locally
Set three distinct high-entropy secrets through a private shell environment or secret manager: OMEGA_TOKEN_OMEGA, OMEGA_TOKEN_MUSE, OMEGA_TOKEN_ACADEMY (32 characters minimum). Do not commit or share them. Use a private database path outside the repository. Run:
```sh
python3 experiments/omega_recovery.py --db /private/path/omega.db --port 8765
```
Open http://127.0.0.1:8765 on that machine. Enter one project token and synthetic data. Execute Remember, Recall, or Status. Task IDs, specialist and durable event evidence are real; this is a local deterministic workflow, not a model-backed agent. The UI is a responsive Sherbet Cosmos shell, not a full conversational companion.

## Limits and rollback
Local loopback only. Do not expose this Python development server to the internet. Production TLS, credential rotation, durable hosting, authenticated deletion, persistent failure records, model providers, voice, 3D, full companion modes, accessible mobile deployment and actual MUSE/Academy service integration remain incomplete. Replit discovery returned no editable apps; no paid hosting was provisioned. Direct git CLI encountered certificate verification errors; the authenticated GitHub connector worked instead. Searches for memory-core.md did not locate it.

Rollback: stop the local server, retain the database securely if needed, and revert the additive recovery commit if necessary. Do not delete existing memory or change other projects. Prioritize deployment with a suitable authenticated service and zero-cost approval verification; then expand specialist routing and tests. The December 27 target remains conditional.
