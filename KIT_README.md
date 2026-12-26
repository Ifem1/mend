# Mend developer kit

Run an integration-specific behavior contract locally and prove a bounded repair with Future AGI Agent Learning Kit. This ZIP does not contain the web server. It contains the portable runner and a working fictional invoice example using real Pydantic validation.

Requires Python 3.12, Node 24, local CPU/RAM sufficient for a 2.4GB quantized model, and internet for dependency/model installation. No API keys or paid tools.

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
npm ci
curl -L --fail -o Qwen3-4B-Instruct-2507-Q4_K_M.gguf 'https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf'
sha256sum -c qwen3.sha256
AGENT_LEARNING_SYNC=local LITELLM_LOCAL_MODEL_COST_MAP=True .venv/bin/python portable_runner.py examples/invoice-contract invoice-run --i-understand-local-code
.venv/bin/python verify_portable.py invoice-run
```

Expected: verified 8/8 held-out cases for the included contract, with actual model ranking and native optimizer results. The first direct proposal can vary; do not assume it fails. See SDK.md for the trusted hook interface. Never run untrusted source or use real customer data. The deployed application is separate.
