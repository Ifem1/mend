# Recorded evidence

- `v3-mcp-custom-evidence.zip`: actual MCP SDK migration, 8/8 fixed unseen checks + 1/1 custom case, independently verified.
- `v3-http-control-evidence.zip`: actual HTTP and SQLite control, 3/3 unseen checks.
- `portable-invoice-run.zip`: local trusted invoice integration, 8/8 held-out checks; direct model and documented reference also passed.
- `ledger-verification-v3.json`: aggregate 695 graded operations from local checkpoint (includes rejected attempts; not 695 repairs).
- `trace-live-result.json`: actual local Future AGI FITracer and ALK run summary.

Unzip either MCP or HTTP bundle and run `python verify_bundle.py`. Extract portable bundle and run `python verify_portable.py .`. All operations use authored synthetic business data and disposable state. No hosted or real-user claims.
