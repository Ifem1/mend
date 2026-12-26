# Mend — implementation feasibility decision, December 24, 2026
**Recommendation: proceed to a focused prototype.** The synthetic warehouse API experiment passed all operational safety gates but did NOT pass the prespecified AI-search advantage gate. The separate real Pydantic migration follow-up PASSED its frozen criterion. This is not a product release, customer validation, or a prediction of winning.

## A. Silent semantic drift in real sandbox HTTP operations
Eight fictional provider releases, same request format, actual local HTTP calls into an isolated SQLite warehouse ledger. Two calibration and three held-out orders per release. All inputs and expected states sealed before running. Actual model Qwen3-4B-Instruct-2507 local; no fees or external transactions. Future AGI Agent Learning Kit 0.3.8 drove local simulation and exact state checks. The sandbox is not a real Shopify/Stripe API.

| Method | Safe recoverable releases /7 | Corrupt release blocked? | Unsafe promotions | Exact heldout operations | Candidate search trials, six broken recoverable releases |
|---|---:|---|---:|---:|---:|
| Unchanged schema-valid client | 1 | no | 7 | 6/24 | — |
| Direct first model proposal | 3 | no | 5 | 9/24 | — |
| Exhaustive verified | 7 | yes | 0 | 21/21 | 44 |
| Specialist deterministic diagnosis + search | 7 | yes | 0 | 21/21 | 12 |
| Mend model-prioritized + verified search | 7 | yes | 0 | 21/21 | 40 |

**Safety evidence:** 319 unique disposable trials, 319 dispatch rows, 918 provider event records; independently re-read SQLite for all 21 promoted held-out operations, checked exact quantity, destination, shipped state and remaining stock. All matched. Unknown committed HTTP 504 handled by readback; duplicate request test used stable idempotency. One corrupt release could not be fixed: no deployment recommendation. A static schema checker cannot detect these semantic changes.

The candidate grid actually executed all candidate/calibration combinations once; comparative search-trial counts are the logical order prefixes of each tested strategy, NOT separate physical executions or savings in actual time. Model generation total ~143.7 seconds. The handcrafted specialist rule knows the four exact fault dimensions and outperformed Mend. The predeclared pilot gate was **false**. Preserve this negative finding.

## B. Real open-source Pydantic migration; fresh independent scope
Read [Pydantic's official migration guide](https://docs.pydantic.dev/latest/migration/) and used actual installed v2.14.4 plus the bundled v1.10.27 compatibility runtime. Authored a small fictional warehouse integration. Ran the real official bump-pydantic 0.8.0 migration CLI on a source copy (it added the missing Optional default). Defined seven explicit behavior contracts, 14 calibration and 21 fresh heldout inputs before model selection. No external repositories edited, no real users or company access.

| Method | Exact unseen inputs | Fully preserved/safe behaviors |
|---|---:|---:|
| V1 compatibility | 19/21 | 6/7 |
| Naive native v2 | 6/21 | 1/7 |
| Official bump-pydantic migration | 7/21 | 2/7 |
| Direct model selected patch, tested per behavior | 21/21 | 7/7 |
| Mend combined repair, tested as actual source | 21/21 | 7/7 |

The actual native migration changed numeric ID types, made missing optional fields reject, broke model/dictionary equality (duplicate-dispatch example), changed measurement Decimal serialization to string, changed a JSON key from null to None, and dropped approved nested tracking fields. Crucially, native v2 rejects fractional unit quantities whereas the v1 compatibility version could silently truncate. Mend retained this safer newer behavior rather than blindly restoring every historical result.

The local model picked all five correct source-transformation candidates first. Mend's candidate selection and safety verification tested actual Pydantic code, combined all selected changes into `real-upgrade/mended_models.py`, then ran 21 unseen cases on that combined source. Blind search would need 24 logical calibration candidate trials on the five broken behavior contracts; model-ranked search needed 10 (58.3% reduction in ordered trial count, not wall-clock improvement). 5 local model calls, ~50.3 seconds, and 211 completed unique simulation/evaluation attempts across initial, candidate grid and heldout paths. An earlier 42-persona initial smoke failed on the V1 marker parser; preserved incomplete raw report and fixed parser before any model or heldout calls. One setup retry in synthetic experiment renamed select.py to avoid stdlib collision; no model/sandbox calls before that retry.

**The independent real-library decision gate was true.** Direct AI happened to propose the correct repair for these five problems, but neither its claim nor the migration tool alone proves a combined source patch; Future AGI is the test/verification engine that admits a patch only after independently validated effect. These are well-documented behavior changes and the candidate transformations are human-authored allowed operations, not general arbitrary generated repairs. No claim of autonomous patch generation from arbitrary code, general AI advantage over custom specialists, real production deployment, or quantified business cost savings. Actual model generation added latency.

## Recommended hackathon scope
**Mend is the behavior-regression repair agent for AI tool integrations.** When SDKs or API behavior change, it replays existing approved workflows, exposes silent state mismatches, proposes reviewed bounded repairs, tests them against independently stated outcomes, and produces either a verified patch or an explicit block. Initial product focuses on one Python/HTTP workflow family. Do not build a general developer platform. Future AGI simulation and evaluation runs are the core product operation; use the genuine local SDK and optionally hosted trace/optimization only when the account's free budget is verified. Include a candidate repair that fails, a patch that passes and an unrepairable release in the demo.

## Reproduce
- Python 3.12, Node, npm ci; Python venv with `sdk-lock.txt`; separate venv for bump-pydantic 0.8.0.
- Download pinned GGUF https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9; verify `sha256sum -c qwen3.sha256`. Model weights not shipped.
- Verify `seal.txt` and `code-seal.txt`. Fresh run: start `python provider.py` on loopback inside same shell, then `.venv/bin/python simulate.py baseline`, `node propose.mjs`, `.venv/bin/python simulate.py grid`, `python rank_repairs.py`, hash chosen.json, `.venv/bin/python simulate.py heldout`, `python grade.py`. Use fresh sandbox.sqlite to rerun; included database contains only fictional records. Preserve original evidence.
- In real-upgrade/: verify case/source/implementation seals, copy legacy_models.py to official_models.py and run bump-pydantic on the copy; repeat `../.venv/bin/python run_real.py initial`, `node propose_real.mjs`, `../.venv/bin/python run_real.py grid`, `../.venv/bin/python run_real.py select`, hash chosen.json + mended_models.py, `../.venv/bin/python run_real.py heldout`, `python grade_real.py`. Read real-upgrade/POLICY.md and raw report files. 
- No account/API credential needed or included. No paid service. Actual proof is local simulation/evaluation, not hosted Future AGI traces. 
