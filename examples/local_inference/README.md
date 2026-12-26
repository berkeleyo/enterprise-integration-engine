# Local Ollama inference

This demonstration uses the existing simulated cloud provider and sends its
fixed synthetic diagnostics to Ollama on `127.0.0.1`. It uses
[Ollama's local generate API](https://docs.ollama.com/api/generate) and
`smollm2:135m`, an [Apache-2.0 licensed 271 MB model](https://ollama.com/library/smollm2:135m).
It does not use a cloud model or submit customer data.

An enterprise use case is exploring an offline drafting assistant for
diagnostic summaries before selecting an approved model and governance model.
This is not a production model evaluation or a claim that generated answers
are reliable.

## Run and test

Install the project's normal dependencies, run an existing local Ollama
service and download the model once:

```bash
ollama pull smollm2:135m
.venv/bin/python -m pytest -o addopts= examples/local_inference/test_local_inference.py
.venv/bin/python examples/local_inference/local_inference_demo.py
```

The tests mock HTTP and do not require Ollama. The demonstration uses a fixed
loopback URL, ignores proxy environment variables, limits output and unloads
the model after the request. Model output is nondeterministic and untrusted.

## Security and cost boundaries

The example sends synthetic data only and cannot perform infrastructure changes.
Do not treat generated text as an instruction, approval or diagnosis. Protect
the local Ollama service from other users, and assess model provenance,
licensing, data handling and output quality before adapting this example.
Downloading the model uses local storage and bandwidth; no paid API or
cloud infrastructure is used by this example.
