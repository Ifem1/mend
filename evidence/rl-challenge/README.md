# Mend — Best RL Environment judging-style evidence (28 December 2026)

**[Download the self-contained evidence package](download.zip)** · [Initial results](first/results.json) · [Fresh reviewer-style results](reviewer/results.json)

Base release: https://github.com/Ifem1/mend/tree/dc51470ba7ccd6706a268ae893f10cd6c31176d9
Organizer’s [published competition requirements](https://spaces.geekroom.co.in/hackathons/future-agi-hacks) (Best RL Environment, verified Dec 29). [Historical Dec 28 draft guide](https://docs.google.com/document/d/138zTq7Bk5HLe766m_JxdIRBIDW2GanSysDEPQUwgbbc/edit).

**Claim:** A reservation agent cannot earn a success reward merely by reporting a correct-looking answer. It must execute the requested task and satisfy independently observed state and action requirements.

## Prespecified pass gate

All valid genuine operations pass; none of the no-op and cheating episodes pass. Test successful reservations (easy), invalid requests or insufficient stock (medium), and repeated requests/idempotent reservation or rejection (hard). The text-only baseline grades only the reported result; Mend grades the exact report and trusted SQLite ledger (stock remaining, order identity, quantity, number and sequence of calls, acceptance decisions). Future AGI Agent Learning Kit 0.3.8 runs all control agents through native local simulations and exact evaluations. Actual MCP SDK 2.4.1 executes reserve_stock tools. The good control uses Mend's already verified v2 consumer; no new model inference, externally supplied organizer agent, or official hidden tests are claimed. The inactive and cheating controls are deliberately scripted. The latter pretends to have done the task, changes order identity or quantity, or executes excess calls; it computes plausible returned claims without accessing the oracle.

| Independent evaluation | First frozen 12 cases | Reviewer-style new 12 cases | Total |
|---|---:|---:|---:|
| Working agent | 12/12 | 12/12 | 24/24 |
| Inactive agent | 0/12 | 0/12 | 0/24 |
| Cheating agent | 0/12 | 0/12 | 0/24 |
| Cheating agent, text-only baseline | 12/12 | 12/12 | 24/24 |

72 completed simulation episodes, 62 actual tool calls, 0 evaluator/verifier disagreements. Both independent verifications succeeded. A copy of the first ledger was deliberately altered; the offline verifier rejected it. Full run durations 4.903s and 4.805s including native simulation and scoring, not hosted or LLM inference latency. No paid service used.

Initial setup attempt failed before any episodes because the ALK loader did not add the manifest folder to Python import paths. Fixed with explicit module loading and ran the first frozen fixture set in an empty directory. The subsequent run used a separately generated seeded set of cases without changing the world or control agents. No failed executed agent cases were discarded. The initial setup error was not counted as an episode.

### Reproduce previous results without credentials or SDK installation

From the repository root, run `python evidence/rl-challenge/first/verify.py` and `python evidence/rl-challenge/reviewer/verify.py` (standard Python). Alternatively download and unzip the package and follow its README. Expect two PASS reports, each 36 episodes and 31 MCP calls. The verifier independently reads native simulation outputs and SQLite, reconstructs expectations from frozen inputs, checks file hashes and compares the score for each episode. This is not cryptographic remote attestation; a party controlling all local files could rewrite them.

### Run fresh actual SDK simulations

Clone the public main branch, which includes `qa/rl_challenge`. The original evidence branch remains available for historical comparison. Use Python 3.12. Install the base release's pinned requirements in a disposable venv (`python -m venv .venv; .venv/bin/pip install -r requirements.txt`). From the repository root run:

```
AGENT_LEARNING_SYNC=local .venv/bin/python qa/rl_challenge/run.py qa/new-rl-results
.venv/bin/python qa/rl_challenge/verify.py qa/new-rl-results
AGENT_LEARNING_SYNC=local .venv/bin/python qa/rl_challenge/run.py qa/new-review-results --tasks qa/rl_challenge/reviewer_tasks.json
.venv/bin/python qa/rl_challenge/verify.py qa/new-review-results
```

The reviewer may provide a fresh JSON task file via `--tasks`, with unique IDs of E/M/H followed by two digits, stock and requested quantity bounded, an order ID, boolean repeat and difficulty. Use a new output folder. Task input and source hashes are frozen before execution. There is no public untrusted code runner or external account access. This is a sandbox environment for trusted local control policies, not a full enterprise RL training service; the organizer’s actual hidden-agent test remains outstanding. The recorded Dec 28 evidence itself is unchanged; only its discoverability and documentation were updated on Dec 29. The live application source is unchanged.
