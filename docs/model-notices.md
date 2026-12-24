# Third-party model assets

The optional offline package contains unmodified upstream ONNX int8 files and tokenizer JSON for these two model repositories. Its contents are separate from the application source. See the included Apache License 2.0 and the linked upstream cards for attribution, limitations and license terms.

| Files | Origin | Revision |
|---|---|---|
| models/encoder | [Xenova conversion of sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/Xenova/all-MiniLM-L6-v2/blob/751bff37182d3f1213fa05d7196b954e230abad9/README.md) | 751bff37182d3f1213fa05d7196b954e230abad9 |
| models/generator | [Hugging Face, SmolLM2-135M-Instruct](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/blob/12fd25f77366fa6b3b4b768ec3050bf629380bac/README.md) | 12fd25f77366fa6b3b4b768ec3050bf629380bac |

Both model sources identify Apache-2.0. The original ONNX directory is flattened to the model folder for import. Only pinned files listed in the matching manifests are used. This license notice applies to the third-party model assets. It makes no assertion about ownership of DelayCue artwork or the project name.

Extract the optional package outside the source checkout. From the application's root, after `make setup` and `make setup-ai`, run the following with the actual extraction path.

```sh
.venv/bin/python tools/encoder.py --import-dir /path/to/models/encoder
.venv/bin/python tools/generator.py --import-dir /path/to/models/generator
make models-prepare
```
