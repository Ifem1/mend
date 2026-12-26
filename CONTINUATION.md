# Current continuation — December 26

Historical V3 source and proof checkpoint; real FITracer 23-span MCP trace and 3-span HTTP control verified. Restore ZIP, verify CHECKPOINT-MANIFEST.json, install Python 3.12 requirements and npm, download/checksum pinned GGUF (README). 
- V2 actual native MCP migration proof preserved; new custom input and request recovery implemented and reverified. 695 recorded app ledger checks, no discrepancies; includes rejected calibration attempts, not 601 successful repairs.
- Portable developer kit is independently tested on real Pydantic 2.14.4 and synthetic invoices, with 56 recorded operations across calibration/model/reference/held-out, 0 discrepancies, V1 compatibility 11/11 unchanged V2 2/8, direct model and verified and documented migration 8/8. Keep these separately reported.
- Public provider safety tests simulated responses only. Actual live OpenRouter catalogue shows zero model price. Model authentication and Render account not verified, Cloudflare permission reconnect pending, no spend. Fly trial seven days and Vercel AI Gateway card requirement are not a robust zero-cost fallback.
- User asked for public repo/free Render deployment authorization Dec26; approval was subsequently granted; public GitHub and Railway verified-trial hosting are active. No formal submission or video posting without separate authorization. Render was not submitted because it required card authorization. Railway was approved instead; Cloudflare inference is operational. Configure tokens only using approved secure server secret entry, never logs or source. Run public signed-out on exact release, fresh model and ALK, positive/negative, duplicate 409 and recovery, actual latency and evidence. Verify public cold start/history, all validation and no charges.
- Use `qa/v3_browser.py`, `qa/policy_tests.py`, `qa/remote_policy_tests.py`, `qa/public_mode_smoke.py`, `verify.py` and `verify_portable.py qa/portable-invoice-run`. Preserve historical v2/v3 evidence; the first v3 custom run's packaging did not retain separate frozen benchmark files, fixed/repeated. 
- Finish recorded demo per DEMO_STORYBOARD only against final verified version; prepare concise submission, review actual official rules. Do not claim completion based on local test alone.

## Hosted verification checkpoint
- Live app https://mend-verification-production.up.railway.app/. Executed release `6cd910b5a0d39af47fd2f64fbc1e2b8dc4e308ea`. No paid upgrade.
- The original Cloudflare model was retired; Qwen 3.8 exhausted its output budget. Tested Llama JSON mode against identical authored calibration data, then successfully verified 8/8 + 1/1 in the hosted browser. Standalone verifier reconciled 89 operations, zero discrepancies. Preserve the recorded ZIP even if Railway clears ephemeral run history.
- Superseded by final recording checkpoint below. Do not publish video or submit externally without separate authorization.

## Final live release and demo checkpoint

- Tested application revision `2c4890dfe7fc6b00a05e770c469535817a6ee183`; public live lab and stress evidence verified.
- Two fresh browser runs recorded for the 154-second private review video; [manifest](evidence/demo-20261226.json), [submission copy](SUBMISSION.md). All 121 operation records across the two distinct video runs independently reconciled, no discrepancies. No external posting or formal submission authorized.
- Keep Railway free-trial availability under review before the Jan 7 deadline and Jan 16 final; no payment upgrades.
