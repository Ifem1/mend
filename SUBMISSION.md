# Mend — submission reference (December 29)

- **Problem statement:** Engineering at enterprise scale
- **Prize track:** Best RL Environment
- **Live product:** https://mend-verification-production.up.railway.app/
- **GitHub:** https://github.com/Ifem1/mend

**Problem and solution:** An AI agent's tool can still return a successful-looking response after a dependency update while silently corrupting a business outcome. Mend is a behavioral repair agent. It replays a stated business contract in a disposable environment, ranks a bounded set of adapter repairs, uses Future AGI's native Agent Learning Kit and AgentOptimizer to evaluate and select a candidate, and verifies unseen behavior against real underlying state. It recommends a reviewable patch only if the exact evaluator and independent ledger reconciliation agree; otherwise it holds the release.

**Proof:** On an actual MCP Python SDK 1.30.0→2.4.1 migration (synthetic warehouse), a hosted run recorded in the demo on Dec 26 passed 8/8 fixed unseen checks and one additional user challenge. Unchanged and first AI proposal passed 0/8; documented manual migration passed 8/8. The additional challenge sent an exact-stock order twice: two calls, one reservation, zero stock remaining. The standalone verifier reconciled 89 operations without discrepancies. A separate provider-fault run held the release, produced no patch, and independently reconciled all 32 attempted operation records. The positive and negative runs exported 23 and 19 actual native Future AGI FITracer spans respectively. See the [recorded video evidence manifest](evidence/demo-20261226.json).

**RL Environment proof:** Actual Future AGI Agent Learning Kit 0.3.8 executes scripted working, inactive and cheating policies for synthetic easy, medium and hard reservation tasks. Across two frozen 12-case sets, working passed 24/24; inactive and cheating each passed 0/24, while a text-only baseline accepted 24/24 cheating attempts. The 72 native local simulation episodes used 62 actual MCP tool calls and independent ledger verification found no disagreements. [Reproducible results and fresh-run instructions](evidence/rl-challenge/README.md). This is our benchmark, not organizer hidden tests or fresh LLM inference.

**Stack:** Python 3.12, genuine MCP SDK, Future AGI Agent Learning Kit/AgentOptimizer/FITracer, Cloudflare Workers AI Llama 3.3 JSON mode, SQLite, JavaScript/Three.js, Railway; local Qwen option.

**How it avoids hallucinations:** Mend does not trust an AI model's recommendation or a tool's success label alone. Candidate configurations are pre-reviewed and bounded. Every candidate is executed against a disposable stateful integration. A strict evaluator checks business outcomes and the independent ledger; no patch is promoted on mismatch, interruption or missing evidence. The chosen configuration is frozen before unseen checks, including a user-specified reservation challenge withheld from search. A patch is only a recommendation for human review. This does not claim hallucination-free operation across arbitrary tasks.

**Demo:** [Published final demonstration](https://youtu.be/sVt6ZCojRV8), approximately 2:15. It shows the hosted verification product; the RL-specific benchmark is supplementary recorded evidence added after the video.

**Known limits:** Synthetic business environments, no external customer validation, finite repair menus, no automatic change to real codebases, no cloud trace upload, free hosting availability and quotas, and no claim of superiority to documented manual migration or well-written CI.
