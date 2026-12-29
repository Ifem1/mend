# Judge walkthrough — verified hosted release

**One sentence:** an integration update can still return a plausible response while producing the wrong business outcome; Mend verifies a bounded repair against the underlying state, then recommends or holds it.

- **Live lab:** https://mend-verification-production.up.railway.app/
- **Source:** https://github.com/Ifem1/mend
- **Application revision tested:** 2c4890dfe7fc6b00a05e770c469535817a6ee183
- **Problem statement:** Engineering at enterprise scale
- **Prize track:** Best RL Environment ([official rules](https://spaces.geekroom.co.in/hackathons/future-agi-hacks))

## Best RL Environment verification
[Native ALK three-agent challenge](evidence/rl-challenge/README.md): 24/24 working, 0/24 inactive, 0/24 cheating across 72 recorded episodes and 62 actual MCP tool calls. The text-only baseline accepted 24/24 cheating attempts. These are scripted local controls, not organizer hidden-agent results. Run `python evidence/rl-challenge/first/verify.py` and `python evidence/rl-challenge/reviewer/verify.py` from the repo, or use the included evidence ZIP. Fresh native runs and reviewer-supplied synthetic tasks are documented there.

## First two minutes
1. Open the verification lab → **Real MCP SDK migration**. Real MCP Python SDK 1.30.0 to 2.4.1 changes the client's error, receipt and schema fields. In baseline case C02, the outdated client reports CONFIRMED despite insufficient stock, no receipt and zero reservations.
2. Add an unseen synthetic case (e.g. 12 available, 12 requested, repeat enabled), then click Run verification. The model ranks a bounded repair menu. Future AGI Agent Learning Kit evaluates real client/server behavior and AgentOptimizer selects a calibration candidate; independent ledger readback must agree.
3. Inspect the frozen unseen score and the additional case. The recorded Dec 26 video run yielded 8/8 fixed unseen, 1/1 additional, 0/8 unchanged and 0/8 first AI proposal. Documented manual migration also passed 8/8. Two calls, exactly one reservation and zero remaining stock.
4. Download the evidence ZIP. It includes the source diff, raw simulation/evaluation/optimizer output, native local FITracer trace, SQLite snapshot and standalone verifier. Extract and run `python verify_bundle.py`.
5. Try **Unrecoverable provider fault**. The separate live run concluded HOLD, with no recommended patch. Do not apply any repair when a run is held or interrupted.

If the free hosting service sleeps or loses live history, the original recorded proof remains downloadable in Run history and the repository. [Video evidence manifest](evidence/demo-20261226.json) identifies fresh recorded runs and exact archive checksums. [Earlier hosted proof](evidence/hosted-verification-20261226.json) and [stress results](TEST_RESULTS.md) remain separate.

## Reproduce locally
See [README](README.md), [SDK](SDK.md) and [architecture](ARCHITECTURE.md). The trusted local developer kit includes a separate actual Pydantic invoice migration (synthetic invoices): 8/8 verified and documented reference, unchanged V2 2/8, first AI proposal 8/8. This is not evidence that an AI proposal always fails. The public lab intentionally does not accept arbitrary code, secrets, or real orders.

## What this proves and what it doesn't
- Actual SDK operations, exact state checking, native optimizer and local FITracer spans, explicit HOLD, and independently reproducible evidence.
- Bounded tested candidate space; not a general autonomous software engineer. A developer must review all suggested changes. Ordinary CI assertions can validate the same business invariants, and a correct manual migration ties correctness.
- No customer adoption claim, physical-device or sustained load claim, or Future AGI Cloud trace-upload claim. Hosting is a free Railway trial, subject to credit/availability; no paid fallback.
- [Official guide](https://spaces.geekroom.co.in/images/programs/future-agi-hacks/participant-guide.pdf): 25 points each for problem/value, live working product, hallucination handling, and agent design; up to 10 bonus for tracing/evals. Demo requirement 2–3 minutes. Actual scoring and selection are organizer decisions.
