# Recorded evidence

- `v3-mcp-custom-evidence.zip`: actual MCP SDK migration, 8/8 fixed unseen checks + 1/1 custom case, independently verified.
- `v3-http-control-evidence.zip`: actual HTTP and SQLite control, 3/3 unseen checks.
- `portable-invoice-run.zip`: local trusted invoice integration, 8/8 held-out checks; direct model and documented reference also passed.
- `ledger-verification-v3.json`: aggregate 695 graded operations from local checkpoint (includes rejected attempts; not 695 repairs).
- `trace-live-result.json`: actual local Future AGI FITracer and ALK run summary.

Unzip either MCP or HTTP bundle and run `python verify_bundle.py`. Extract portable bundle and run `python verify_portable.py .`. All operations use authored synthetic business data and disposable state. No real-user or real-order claims.

## Hosted public browser runs, December 26
- `hosted-mcp-20261226.zip`: first AI proposal 0/8, verified 8/8 and an extra duplicate reservation case 1/1; 89 independently checked operations with zero discrepancies.
- `hosted-verification-20261226.json`: run ID, exact source revision, model/usage, trace count and SHA-256.
These are recorded hosted results, not current fresh executions.
- `hosted-hold-20261226.zip`: actual browser run of unrecoverable provider fault, HOLD with no patch; 32 independently reconciled operations, zero discrepancies.

## Bounded stress verification
- `stress-results-20261226.json`: exact sample sizes, actual outcomes, limitations, archive SHA-256.
- `stress-proof-20261226.zip`: hosted evidence (nested ZIP), sanitized concurrency results, local restart evidence, fixture ledger and standalone property verifier, test logs.

## Best RL Environment challenge, December 28
- [Native ALK evidence, standalone download, and fresh-run commands](rl-challenge/README.md): 72 scripted local simulations (24 cases each for working, inactive and cheating agents), 62 genuine MCP calls, outcomes 24/24, 0/24, 0/24 respectively. These are not organizer hidden tests.
