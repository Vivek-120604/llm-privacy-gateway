# ShieldProxy

![Python 3.12](https://img.shields.io/badge/Python-3.12-306998) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![Tests](https://img.shields.io/badge/tests-74%20passed-08765e) [![Benchmark](https://img.shields.io/badge/held--out-1000%20documents-184acb)](eval/REAL_BENCHMARK.md)

*Fail-closed, multi-region LLM privacy gateway (`US-HIPAA` · `UK/EU-GDPR` · `IN-DPDP`)*

> [!TIP]
> **60-Second HR / Recruiter Verification**
>
> [Vercel demo placeholder](https://shieldproxy.vercel.app) · [Existing project](https://llm-privacy-gateway.vercel.app) · [Local console](http://127.0.0.1:8000/)
>
> 1. **Proxy Playground** — Choose IN-DPDP Hinglish, leave Mock selected and click **Run Through Gateway**. Compare the raw input, the PAN and UPI tokens, and the restored text. Mock uses no API quota.
> 2. **Agent Tool Resolver** — Click **Run tool resolution**. The format check uses the original PAN inside the gateway. The receipt shows only the token, tool name and result.
> 3. **Audit & Erasure** — Look for masked, completed and resolved events. Check that no values, keys, prompts or user IDs appear. Trigger erasure for the generated demo user. Refresh to see the erased event on the same instance.
>
> **45-second walkthrough** — GIF/video placeholder. The ShieldProxy link is a placeholder until the domain is assigned. Use the existing project after deployment or run locally.

## Why put a gateway in front of a model?

An HR assistant can draft a reply about an employee without sending the model every identifier in the original prompt. ShieldProxy detects structured values, substitutes request-specific tokens and restores recognized tokens when the reply comes back. A detector failure blocks forwarding with HTTP 503. A detection miss can still expose text. Use synthetic data in this demo.

~~~mermaid
flowchart TD
    A[Application or agent] --> B{Policy header}
    B --> U[US-HIPAA]
    B --> E[UK/EU-GDPR]
    B --> I[IN-DPDP]
    U --> G[ShieldProxy detection and tokenization]
    E --> G
    I --> G
    G -->|Processing failure| X[503 before forwarding]
    G --> V[(Mapping vault)]
    G --> R{Masked chat}
    R --> M[Mock echo]
    R --> N[Gemini or Groq]
    R --> C[OpenAI or Claude via compatible adapter]
    M --> D[Restore current request tokens]
    N --> D
    C --> D
    V --> D
    V --> T[Local tool and scrubbed receipt]
    G -.-> L[Metadata audit]
~~~

## Verified benchmark

The original hybrid detector and untuned Presidio were evaluated on the same 1,000 held-out Hugging Face documents. India used 500 [IndicPIIDetX](https://huggingface.co/datasets/CobuildX-AI/IndicPIIDetX) documents. The European and US policies shared 500 [Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) documents.

| Policy | ShieldProxy F1 | Presidio F1 | Difference |
|---|---:|---:|---:|
| IN-DPDP | **77.83%** | 48.59% | +29.24 pp |
| EU-GDPR | **71.37%** | 70.01% | +1.36 pp |
| US-HIPAA | 56.27% | **63.57%** | −7.30 pp |

**Scope matters.** These are micro F1 scores for supported categories. For each policy, sum exact typed matches, predictions and gold counts over its supported labels for both detectors. F1 equals twice the matches divided by predictions plus gold. The European slice had no labeled IBAN or VAT examples. On all labels, including unsupported categories, the gateway scored 27.79%, 8.01% and 15.72% respectively. The benchmark measures detection, independent of provider inference.

[Full held-out report](eval/REAL_BENCHMARK.md) · [Synthetic development results](eval/RESULTS.md) · [Scoring code](eval/eval_real_datasets.py)

## Run locally

~~~sh
uv venv --python 3.12
source .venv/bin/activate
uv pip install -r requirements.txt
uvicorn app.main:app --no-access-log
~~~

Open [the console](http://127.0.0.1:8000/) or [OpenAPI docs](http://127.0.0.1:8000/docs). Mock is the default. The HTML, Tailwind CDN stylesheet and vanilla JavaScript require no build step.

## Drop-in integration

For an existing Python OpenAI client using non-streaming text Chat Completions, change the base URL, set the required headers and select a model. In this example, `messages` contains the synthetic prompt and `subject` is an opaque application ID.

~~~python
client.base_url = "http://127.0.0.1:8000/v1/"
headers = {"X-Region-Policy": "IN-DPDP", "X-User-Id": subject, "X-Consent-Purpose": "support"}
reply = client.chat.completions.create(model="mock", messages=messages, extra_headers=headers)
~~~

Use `EU-GDPR` for the shared UK/EU policy. There is no separate UK pack. Send the provider key only via `X-Upstream-Api-Key` on HTTPS or trusted localhost. The SDK bearer token, when required, authenticates to the gateway separately. Keep completion IDs inside the application.

| Model or X-Upstream-Provider | Route | Key fallback |
|---|---|---|
| mock | Local echo | None |
| gemini | [Gemini Developer API](https://ai.google.dev/api/generate-content), gemini-3.1-flash-lite | GEMINI_API_KEY |
| groq | [Groq Chat Completions](https://console.groq.com/docs/api-reference), openai/gpt-oss-20b | GROQ_API_KEY |

BYOK takes precedence for the request. The browser clears the field on submission. The application never writes the key to the vault, audit events or browser storage. Unauthenticated Vercel deployments restrict server-funded calls to the built-in samples. Edited live prompts require BYOK there. Set provider budgets before enabling server keys. Legacy Groq sample routes cache masked responses per instance.

The provider deadline is 8 seconds, the API deadline is 9 seconds and the browser aborts after 10 seconds. A provider quota failure returns 429. Detector failures, timeouts and unavailable Gemini/Groq services return 503 without an automatic switch to Mock. The preview badge applies only to fixed samples matched against their full expected masked text.

### Agent and erasure hooks

When a trusted application receives a PAN token in the latest IN-DPDP completion, it can pass that token and completion ID to the resolver. Only the scrubbed receipt belongs in the agent context. The tool validates format without contacting an external service.

~~~python
import httpx

base = str(client.base_url).rstrip("/")
receipt = httpx.post(f"{base}/tools/resolve", headers=headers, json={
    "completion_id": reply.id, "tool": "validate_pan", "token": "<PAN_1>"
}).raise_for_status().json()["receipt"]
# On an authorized erasure request
httpx.delete(f"{base}/users/{subject}/data", headers=headers).raise_for_status()
~~~

Erasure removes the latest mapping, consent purpose and bounded history in one operation on the active store. A generation check blocks stale writes and restoration after deletion. Provider copies and backups are outside this operation. `GET /v1/audit/logs` shows the latest 100 metadata events. `GET /v1/audit/summary` returns action counts. Serverless memory is instance-local, so events and tool mappings can be missing across invocations.

## Deployment and verification

Vercel routes all paths to `app/main.py`. The five-package runtime uses regex. Keep the default gateway mode for the console, including Gemini and Groq. Use Vercel sensitive environment variables, or leave both keys unset and use BYOK. Do not commit secrets.

For a separate authenticated regional deployment, `GATEWAY_MODE=live` requires Presidio, Redis over TLS, `GATEWAY_MODEL`, a gateway bearer key of at least 32 characters in `GATEWAY_KEY` and regional HTTPS endpoints. Set URL and KEY variables for each prefix, such as `IN_DPDP_URL` and `IN_DPDP_KEY`, plus `EU_GDPR` and `US_HIPAA`. This mode locks routing to the configured OpenAI-compatible endpoint. Claude requires a compatible adapter. External services and production Redis remain unverified.

~~~sh
uv pip install -r requirements.txt -r requirements-eval.txt -r requirements-redis.txt
ruff check .
pytest -v
~~~

For a clean local evaluation environment with pip, use the following commands. Run evaluations in a disposable checkout because the scripts write reports. Never tune on either test split.

~~~sh
pip install -r requirements.txt -r requirements-eval.txt
python -m spacy download en_core_web_sm
python eval/eval_real_datasets.py --dataset all --limit 500
~~~

## v1 Scope & v2 Roadmap

**v1** covers selected structured identifiers, reversible masking, one allowlisted PAN format tool, provider routing, metadata-only audit and gateway erasure. The public demo has no end-user authentication. A trusted service must verify identity, purpose and erasure rights. Disable body and header capture at ingress. The policy names do not establish compliance or data residency.

**v2** targets inline NER for names, addresses and medical records, shared Redis verification under concurrent load, and production controls for BAA review and SOC 2 assessment. No BAA or SOC 2 attestation is claimed.
