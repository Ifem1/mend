# mend.
**Repair behavioral regressions in AI tool integrations.** A tool may still return HTTP 200 with the expected schema, while quietly producing the wrong business result. Mend tests the resulting state instead of trusting the response.

**[Live verification lab](https://mend-verification-production.up.railway.app/)** · **[Final public demo](https://youtu.be/sVt6ZCojRV8)** · **[Recorded hosted evidence](evidence/hosted-verification-20261226.json)**

## Future AGI Hacks — Best RL Environment

**Problem statement:** Engineering at enterprise scale · **Prize track:** Best RL Environment ([official competition and requirements](https://spaces.geekroom.co.in/hackathons/future-agi-hacks)).

[**RL Environment judging proof — raw evidence, standalone download and fresh-run instructions**](evidence/rl-challenge/README.md). Mend uses Future AGI Agent Learning Kit 0.3.8 and the actual MCP SDK 2.4.1 to score actions, not just plausible reports. Across 24 synthetic tasks spanning easy, medium and hard cases, the scripted working control passed 24/24; inactive and cheating controls each passed 0/24. A text-only baseline accepted all 24 cheating attempts. The 72 recorded native simulation episodes include 62 actual MCP tool calls with independently reconciled state. This is our local judging-style benchmark, not organizer hidden tests or fresh LLM inference.

Judges can verify the recorded proof without credentials or installing SDKs:

```sh
python evidence/rl-challenge/first/verify.py
python evidence/rl-challenge/reviewer/verify.py
```

Each command should report 36 episodes, 31 MCP calls, 12/12 working, 0/12 inactive and 0/12 cheating, and full reconciliation. [Download the standalone evidence](evidence/rl-challenge/download.zip) or use the linked instructions to run fresh tasks with the pinned SDK. The separate hosted application and earlier receipts are unchanged.

Mend is a working hosted and reproducible local prototype for Future AGI Hacks, Engineering at enterprise scale. It targets a real MCP Python SDK 1.30.0→2.4.1 migration and an authored synthetic order-dispatch HTTP integration. Every attempted repair executes real SDK/client-server or HTTP operations against disposable SQLite state. No real customer orders, payments or deployments occur. The hosted Cloudflare Workers AI model (Llama 3.3 70B JSON mode) or pinned local Qwen model ranks a limited set of four configuration dimensions; Future AGI Agent Learning Kit executes and evaluates candidates and its native AgentOptimizer selects the best calibration candidate. A separate ordinary ledger check agrees with the exact evaluator. A candidate must pass calibration then unseen scenarios; no promotion on failure or interruption. It recommends reviewable adapter settings only, not arbitrary code or a live deployment.

## Local setup
Python 3.12, Node 24, a machine with enough RAM for the local model. No paid API keys.

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
npm ci
curl -L --fail -o Qwen3-4B-Instruct-2507-Q4_K_M.gguf 'https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
sha256sum -c qwen3.sha256
AGENT_LEARNING_SYNC=local MEND_MODEL="$PWD/Qwen3-4B-Instruct-2507-Q4_K_M.gguf" .venv/bin/python server.py
```
Navigate to http://127.0.0.1:8765. Open the verification lab from the cinematic WebGL landing page. Try Real MCP SDK migration (default), Combined behavior change and Unrecoverable provider fault. A verified candidate has a downloadable evidence file. Runs remain in `runs/`; the synthetic ledger lives at `sandbox.sqlite`. `python verify.py` checks saved evidence against the ledger. Earlier feasibility results live in `fixtures/RESULTS.md`, separate from fresh product runs. For the actual v1 SDK baseline install `mcp==1.30.0` in a separate Python venv and run `mcp_migration/v1_baseline.py`. Both versions are real published SDKs; the business fixture is synthetic.

## Scope and honest limitations
- Future AGI is installed locally; native optimizer and locally collected FITracer evidence are saved as `future-agi-optimizer.json`. The public Railway deployment and a live browser-initiated MCP run are verified. FITracer spans are collected locally in each run and exported in its evidence ZIP; Future AGI Cloud trace sync has not been demonstrated. See HOSTING.md. No real-world adoption claims.
- No arbitrary URLs, user code, customer data or unreviewed changes; only authored, bounded warehouse scenarios. A specialist deterministic baseline matched prior synthetic results, and ordinary assertions can validate the same outcomes. The documented MCP migration also passed 8/8; the direct model first proposal failed 0/8 here. The differentiator is an automated, independently verified repair recommendation with real source diff and replay evidence, not superiority over ordinary exact assertions or the documented migration.
- The first real Pydantic migration proof is separate from the HTTP product journey; see the earlier validation pack.
- Model downloading is one-time and requires internet. Local inference has no API bill but consumes compute and time. The model is not distributed with this source.
- Test cases and provider scenarios are synthetic; evidence can be reproduced, not generalized to arbitrary integrations.

## Add your own integration contract (local developer kit)

Mend is not limited to the hosted stock-reservation example. Supply a **trusted local** folder with `contract.json` (calibration and held-out inputs with explicitly defined expected outcomes), `candidates.json` (bounded repair configurations), and `candidate.py` (your own disposable execution hook and independent state-reader). The public app does not accept executable code, secrets, arbitrary URLs or customer records. See [SDK.md](SDK.md) for the interface.

```sh
AGENT_LEARNING_SYNC=local LITELLM_LOCAL_MODEL_COST_MAP=True .venv/bin/python portable_runner.py examples/invoice-contract qa/my-invoice-run --i-understand-local-code
.venv/bin/python verify_portable.py qa/my-invoice-run
```

The included invoice integration uses real Pydantic v2 model validation and SQLite bookkeeping, based on documented V1→V2 behavior changes. The first run verified 8/8 unseen cases; unchanged V2 passed 2/8, the first local AI proposal and documented reference both passed 8/8. The V1-compatible module passed 11/11 separately. Native Future AGI evaluated eight candidates. The developer kit is a reviewable, bounded local tool, not an automatic patch generator for arbitrary applications.

The browser lab also accepts an extra fictional reservation test, withheld from both candidate selection and the model. A lost network response is reconciled with an idempotent request identifier rather than automatically creating duplicate jobs. Downloaded evidence includes a standard-Python verifier and per-run ledger snapshot, so no account or server is needed to inspect it.

## Independent recorded evidence

The [evidence directory](evidence/) contains the recorded MCP and HTTP case evidence ZIPs, verifier results, a local Future AGI trace summary, and the portable invoice example. The MCP/HTTP ZIPs include the per-run SQLite ledger and standard Python verifier. Extract a ZIP and run `python verify_bundle.py`; for the portable ZIP, run `python verify_portable.py .`. These include separately labeled historical local and hosted runs.

On December 26, the hosted browser MCP run verified 8/8 frozen unseen cases and 1/1 additional user case, compared with 0/8 unchanged and 0/8 first AI proposal; the documented manual migration scored 8/8. The standalone verifier reconciled 89 attempted operations with zero discrepancies. See [hosted evidence](evidence/hosted-verification-20261226.json) and [download the recorded proof](evidence/hosted-mcp-20261226.zip).

The separate hosted unrecoverable provider-fault scenario ended **HOLD**, produced no patch, and reconciled 32 operation rows with zero discrepancies ([recorded HOLD evidence](evidence/hosted-hold-20261226.zip)).

**Release stress proof:** [results and reproducible checks](TEST_RESULTS.md) · [recorded stress bundle](evidence/stress-proof-20261226.zip).

**Final recording evidence (Dec 26):** [MCP and HOLD manifest](evidence/demo-20261226.json) · [judge walkthrough](JUDGES.md) · [submission copy](SUBMISSION.md). Two fresh hosted browser runs recorded for the original 154-second review cut; positive 8/8 + 1/1, 89 independently reconciled records, 23 native spans; negative HOLD, no patch, 32 records, 19 native spans. The final public cut is linked above. No customer adoption claimed.
