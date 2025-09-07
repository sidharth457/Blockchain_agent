# Blockchain End-Block AI Agent (Scaffold)

This repository contains a minimal scaffold for the "Blockchain End-Block AI Agent" described in `project_report.md`.

Quick start

1. Create a Python environment (recommended Python 3.10+)

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Run tests

```powershell
pytest -q
```

What is included

- `src/agent.py`: minimal agent orchestration skeleton
- `src/tools.py`: placeholder implementations for blockchain tool interfaces
- `tests/test_agent.py`: basic unit test for the agent orchestration
- `requirements.txt`: minimal dependencies

Next steps

- Implement real RPC connectors (Infura/Alchemy)
- Plug an LLM provider for `summarize_block`
- Add CLI or FastAPI front-end

Environment variables (optional)

To use a real RPC endpoint instead of the default `https://eth.llamarpc.com/`, set the `RPC_URL` environment variable. In PowerShell:

```powershell
$env:RPC_URL = 'https://eth.llamarpc.com/'
```

To enable Gemini (Google) summarization, set `GEMINI_API_KEY` and optionally `GEMINI_MODEL` (default: `gemini-2.0-flash`):

```powershell
$env:GEMINI_API_KEY = '<YOUR_API_KEY>'
$env:GEMINI_MODEL = 'gemini-2.0-flash'
```

Important: Never commit API keys to source control. Keep them in environment variables or a secrets manager.
