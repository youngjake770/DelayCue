# Offline model operation

The base profile needs no weights. Use the optional CPU profile only after reviewing [the pinned encoder manifest](../config/encoder.json), obtaining those exact assets and checking them with the project setup tool. Weights belong in build/models outside Git. Run setup from the project directory with the locked AI environment. No application mode fetches weights or allows remote model code.

```sh
make setup-ai
.venv/bin/python tools/encoder.py --import-dir /local/directory/with/encoder/files
# Optional one-time public dependency fetch instead of importing local files
.venv/bin/python tools/encoder.py --fetch
```

The Apache-2.0 MiniLM encoder is an int8 ONNX graph. The loader reads checked bytes without enabling custom operators or external graph files. Document and ephemeral query embeddings use the same pinned tokenizer with truncation disabled. The token budget includes CLS and SEP. The mean over the attention mask is normalized to unit length. Non-finite or zero-length outputs fail. A separate database dimension requires a migration and explicit generation switch. Never mix model spaces.

Only the approved checklist fields enter the index. No chat, source-case identifiers, employee names, performance events or private draft text are eligible. The query vocabulary is bounded. The deployment uses exact cosine ordering because the corpus is small. HNSW is deferred pending evidence that exact search misses its latency budget. Under selective filters, compare both methods against the scoped exact reference before changing that choice.

The common eligible relation is materialized before either search channel. Each produces at most 20 versions. Reciprocal rank fusion adds 1/(60 + one-based rank) per present channel and breaks ties by stable ID. The deterministic symptom mapping accepts a single eligible SPLIT procedure within the first three candidates. Additional versions of that mapping cause abstention. A score is a retrieval aid, never a probability. This narrow decision rule and a minimum synthetic corpus are important limits on the usefulness of a top-three result.

## Generation boundary

The generator is an instruct model with a finite JSON grammar. It decodes a rationale from combinations of approved clauses, evidence references, one allowed step and its expected observation and stop rule. There is also an abstention option. This deliberately limits what can be learned from the generation trial. It measures a constrained wording and selection task. It cannot demonstrate general-purpose troubleshooting or independent discovery of a fix.

The application constructs an evidence packet from a closed question vocabulary, verified counts and a single authorized checklist. Steps are allowlisted exactly. A server validator checks IDs, rejects extra fields and accepts only grounded clauses. Incorrect or unavailable generation keeps the deterministic checklist where safe. A successful answer has two independent authorization reads with no transaction held during inference. The release transaction compares the session, scoped clock and epoch, private turn state, incident revision and selected parent again. Nothing is streamed before these checks. The citation is rendered from the server's current source. A changed grant or revoked edition suppresses the entire recommendation.

The inference_trace table in migration 008 stores a per-tenant random ID, procedure pointer, mode, model revisions, elapsed milliseconds, result category and simulated decision time. It has no prompt, answer transcript or query vector. The response has no debug information. The current CPU profile runs model inference in the application process and the encoder also runs inside its private worker. No model has access to a command executor.

The pinned [SmolLM2 135M Instruct manifest](../config/generator.json) includes the ONNX and tokenizer digests, license, thread settings and budgets. For offline installation use `.venv/bin/python tools/generator.py --import-dir /path/to/files`. An optional one-time setup uses `.venv/bin/python tools/generator.py --fetch`. Run `make models-prepare` to verify both sets without a network request. The local loader limits input to 1,024 tokens including ChatML and output to 128 tokens. The int8 graph decodes at each branch of a token trie and consumes fixed spans in blocks. It frees request-specific key and value tensors between calls. The 192-dimensional migration drill is a separate normalized prefix projection of the pinned encoder output, not a second independently trained encoder.

## Migration rehearsal

In C12, a separate CPU encoder pipeline takes the CLS token state from the same verified MiniLM graph and applies unit normalization. The test loads that implementation inside a disposable process and builds generation 3 after generation 1. Incomplete generations cannot be selected. No incompatible vectors are ranked. After switching, the trial searches the same six eligible versions and records [the observed top-three rank](evidence/reports/replacement.json). It restores the original pipeline, rolls the active generation back to 1, and retires the article in both spaces. The test uses genuine ONNX inference in both pipelines. It tests index migration, without evidence of better quality or different trained weights. Generation 1 remains the only normal startup choice. See [asset notices](model-notices.md).
