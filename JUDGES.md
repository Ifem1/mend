# Judge walkthrough (draft; public deployment pending)

**One sentence:** When an AI tool upgrade continues returning plausible responses but changes the business outcome, Mend tests the actual effect, verifies a bounded repair and blocks unverified recommendations.

## First minute
1. Open verification lab → **Real MCP SDK migration**. An insufficient-stock reservation is reported CONFIRMED by the outdated client after an actual MCP v1→v2 type change, even though the ledger has no reservation. The first AI proposal in recorded runs was also wrong.
2. The genuine Future AGI Agent Learning Kit runs the adapter in local simulations, grades exact outcomes with independent SQLite readback and selects a candidate using AgentOptimizer.
3. A reviewed source patch reaches 8/8 unseen cases. Choose your own synthetic stock/quantity/repeat test to add a new unseen condition. Fully funded (exact stock) and insufficient stock cases have been independently tested.
4. Download the evidence ZIP, extract and run `python verify_bundle.py`; inspect the actual ledger, simulation manifests, evaluations, native optimizer and local trace. Ordinary documented migration also passed 8/8. The benefit is verified repair/rejection, not superiority over an expert who already knows the fix.
5. Try the **Unrecoverable provider fault**. No verified candidate; HOLD. No external actions are taken.

## What judges can reproduce locally
Follow README and SDK.md; the reusable developer kit includes a separate real Pydantic invoice integration. It gets 8/8 unseen while unchanged V2 gets 2/8. The first direct Qwen proposal also gets 8/8; this is why we never imply AI alone always fails. Native optimizer and exact state validation provide the gate. A recorded run is not a new live run.

## Submission audit
Official Future AGI score weights are 25 each for real-world value, working product, detecting/preventing hallucinations and agent design, with up to 10 additional tracing/evaluation points. Verify the final dashboard requirements before submission. This build currently works locally, has no confirmed public judge URL, and should not be submitted until live signed-out checks and the final demo are completed. No guarantee of a prize. The strongest objections: finite pre-reviewed mappings and lack of genuine user adoption; a product with proven real customer use or broader verified repair coverage can beat it. Native Future AGI is central to testing and candidate selection, but specialist deterministic checks can tie correctness. 
