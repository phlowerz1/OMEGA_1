# Architecture candidates

Source: user-provided screenshots, unverified upstream claims. Evaluate before installing; no paid commitments.

## Routing policy
Use the simplest adequate pattern: single call, routing, RAG, prompt chain, parallel fan-out, map-reduce, reflection, tool-use loop, agent loop, multi-agent. Escalate based on task complexity, measured quality, latency and cost. Bound loops and retries. Use Ruflo for complex coordination when available. Require evidence of execution.

## Candidate backlog
- honojs/hono: API layer
- pocketbase/pocketbase: persistent backend; requires suitable hosting
- firecrawl/anydoc: compare document conversion with Docling
- OpenWorker: verify canonical upstream, desktop/runtime requirements and licensing
- OpenWhispr: verify canonical upstream and local transcription requirements
- kritt-ai/open-kritt: defensive security testing on authorized code only; verify license and runtime
- img2threejs/img2threejs: optional visualization

All candidates pending upstream verification, license/security review and isolated tests. Do not interrupt the original 20-repository audit. No credentials or personal data in this public repository.

Weighted routing is a possible future experiment; benchmark against deterministic routing before introducing ML. Biological neuron diagrams are conceptual inspiration, not implementation specifications.
