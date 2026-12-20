# Clockfold

**What happens when a tool succeeds with the wrong answer?** A local language model chooses how to convert a fictional deadline. On the morning New York switches back to standard time, 01:30 maps to both 05:30 and 06:30 UTC. The first implementation quietly returns the earlier one.

[Watch the 36-second demo](demo.mp4) · [See the measured results](results.json) · [Read the time conversion code](time_tools.py)

## Reproduce the experiment

Use Python 3.11 or newer in a clean virtual environment and Node 22 or newer with full ICU support. The recorded run used Python 3.11 and Node 24.12. Run these commands from the checkout.

```sh
python -m pip install -r requirements.txt
npm ci --ignore-scripts --no-audit --no-fund
python get_model.py
python test_clocks.py
python demo.py
python study.py
```

The first three commands fetch packages and public model data. The two model files total about 139 MB. [get_model.py](get_model.py) checks the pinned sizes and SHA-256 digests. You can put the same files in `.model/` yourself and the command will verify them. No API key, subscription or cloud model is required. The tests, demo and study run offline. [audit_spans.py](audit_spans.py) supplies a memory transport to Sentry's Python SDK. Nothing you run here sends events to a shared project.

The demo runs three examples with both implementations. The experiment rotates the execution order across 24 fixed examples, checks the resulting span trees, then writes a new pair of reports into `.run/`. The video replays actual demo outputs at reading speed. The summary in its last panel comes from the full study. Timings change with the hardware.

## How the agent chooses a tool

[SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) runs locally using [these ONNX weights](https://huggingface.co/onnx-community/SmolLM2-135M-Instruct-ONNX/tree/b8a5c0f183b78c55955a5364f610c36668b5e681) and a single WebAssembly thread. It sees a natural-language question, a minute-resolution timestamp and an IANA zone. The decoder picks the larger next-token logit of two permitted labels. A means wall time to UTC. B means UTC to local time. There is no free-form date generation.

The input contract is deliberately narrow. An absolute time ends in `Z`. A local wall time has no suffix. The deterministic guard can therefore identify the only valid conversion direction. The model still runs in the guarded versions so we can measure disagreement and isolate the two repairs. For this exact input contract, a deterministic router alone is sufficient. Its output also passes all 24 examples.

## Three runs on the same inputs

| Version | Correct | Rejected tool calls | Silent errors | Model calls | Tokens | Median / p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 9/24 | 16 | 8 | 33 | 2,570 | 297 / 693 |
| Check source type | 16/24 | 0 | 8 | 24 | 1,782 | 282 / 319 |
| Also round-trip local time | 24/24 | 0 | 0 | 24 | 1,782 | 282 / 326 |

A rejected call used the wrong conversion direction. The baseline retries once after a rejection. Nine first choices failed, two retries recovered and seven failed again. A silent error means the tool returned one timestamp for a case with zero or two valid instants. The two counts measure different things.

The last version tests both values of Python's `fold`, converts each candidate to UTC and back, discards mismatches, and deduplicates the survivors. Zero matches requires a new time. Two requires an offset or a choice. This handles Lord Howe Island's 30-minute jump and Apia's skipped date without assuming a transition lasts one hour.

The 24 fixtures deliberately stress clock changes. [reference.cjs](reference.cjs) independently enumerates 28,816 UTC minutes for the 16 local inputs using Node Intl, and checks eight absolute times directly. Correctness requires the exact status and the full ordered result. The figures describe this fixture set, with one warmed run per case and version. They do not estimate general accuracy. No metered inference API was used. CPU time and electricity are outside the cost calculation.

## What gets traced

Each run contains one `gen_ai.invoke_agent` span, one `gen_ai.chat` span per model call, and one `gen_ai.execute_tool` span per tool call. The recorded study checked 234 spans in 72 traces. A call to `sentry_sdk.new_trace()` separates agent requests in the long-running Python process. The tests require independent trace IDs and a matching sampling context in every SDK envelope. Each chat span includes actual tokenizer input length and one output token. [study.py](study.py) verifies parentage, operation counts and token totals, then compares the result to the independent fixtures. The tracer never sees the expected answer.

## Replaying a trace safely

For the challenge, the SDK first buffered its envelopes in memory. A separate local step validated the synthetic messages and spans, then sent the individual envelopes to a dedicated Sentry project. Each envelope kept the sampling context the SDK had generated for that trace. Our first export had flattened the spans into one batch. The ingestion endpoint returned HTTP 200, but the usage report rejected them with `missing_dsc`. Check accepted and indexed span counts before trusting a transport response. The code in this checkout stops after local validation and never needs a project DSN.

## Disclosure

Codex created the project, experiment, demo and explanatory text for the DEV Sentry Agent Tracing Challenge under the account holder's direction. All schedules are synthetic. The repository contains no third-party weights, private links, API credentials, project identifiers or raw traces. See the linked publishers for the upstream licenses.

