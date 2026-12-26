# Mend local integration kit

## Why this exists

The hosted lab has two prepared families; the local kit makes the same verify-or-hold approach reusable for a developer-owned integration. It is deliberately not a hosted arbitrary-code runner. Only run trusted source in your own disposable environment, never against production data, live money, or customer accounts.

## Contract folder

- **contract.json:** list of objects with unique IDs C01…C99 and T01…T99, split `calibration` or `heldout`, JSON input, and the independently declared expected output. Freeze expectations before running; do not use held-out data to tune a candidate.
- **candidates.json:** `baseline` and `reference` (human-documented reference configuration) drawn from `mappings`, a finite unique list of 1–6 bit strings. `dimensions` gives the semantics of each bit, 0 unchanged and 1 proposed adaptation. No arbitrary generated code. Use a reference even if it is identical to the baseline, and disclose that choice.
- **candidate.py:** trusted local functions `run(mapping, data, db_path)` -> `{"trial": "unique id", "output": JSON-compatible result}`; `inspect(trial, db_path)` -> the independently read result. In the example, execution actually invokes Pydantic validation and writes a SQLite record; the independent reader queries the persisted result. A production integration should use a separate trusted checker, not simply return the response as its own evidence.

## Run

Install requirements and the pinned local model as in README. Use a new output directory, then execute the two commands in README. The runner freezes input-file checksums, invokes genuine Future AGI ALK simulations and exact evaluations for each candidate, selects using native AgentOptimizer, freezes the chosen configuration and executes unseen cases. If no calibration candidate meets the contract or any unseen case fails, do not promote. Output JSON includes direct model, unchanged and documented reference comparisons, all grades and separate SQLite evidence. Model receives calibration only. The offline verifier reopens the ledger and checks the frozen files; it intentionally loads the developer's trusted reader.

## Example

`examples/invoice-contract` demonstrates numeric identifiers (V1 union coercion), omitted nullable memo and wire aliases. The [official Pydantic migration guide](https://docs.pydantic.dev/latest/migration/#changes-to-handling-of-standard-types) documents the actual dependency behavior. The invoices and contract are authored synthetic cases, not customer incidents. No claim of outperforming the documented migration or the direct AI proposal in this example.

## Limits

This CLI verifies candidate configuration mappings, not arbitrary source edits. Its trust boundary is the developer-owned local hook and the separately specified contract. Untrusted code must be isolated in a separate controlled environment; never expose this interface as a public code-execution endpoint. A test can only verify the business outcome it actually checks. Review before deploying.
