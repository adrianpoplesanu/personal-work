# ale4

Train custom LLM "agents" that answer questions about your own documents (`.txt`, `.md`, `.pdf`),
using PyTorch, BPE tokenization, supervised fine-tuning, retrieval (RAG) and reinforcement learning
from human preferences (DPO).

Two model modes, selected by `mode:` in the YAML config:

| mode         | model                                          | tokenizer                                 |
|--------------|------------------------------------------------|-------------------------------------------|
| `scratch`    | own GPT (presets tiny ~7M / small ~30M / medium ~90M) | byte-level BPE trained on your corpus (HF `tokenizers`) |
| `pretrained` | Qwen2.5-0.5B-Instruct (configurable), LoRA or full fine-tuning | the model's own tokenizer |

## Setup

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
export OPENAI_API_KEY=sk-...        # only needed for `ale4 gen-qa`
```

Training runs on the Apple Silicon GPU (MPS) automatically; override with `--set device=cpu`.

## Pipeline

Every step is a command: `ale4 <command> -c <config> [--set key=value ...]`.
`ale4 status -c <config>` shows which artifacts exist.

```bash
C=configs/alice-scratch.yaml     # or configs/alice-qwen.yaml

ale4 download -c $C              # books listed under download.gutenberg -> input/alice/
ale4 ingest -c $C                # clean + chunk input files       -> data/alice/{corpus/,chunks.jsonl}
ale4 tokenizer -c $C             # BPE tokenizer (scratch only)    -> data/alice/tokenizer.json
ale4 pretrain -c $C              # next-token training on the book -> checkpoints/<run>/pretrain
ale4 index -c $C                 # RAG embeddings (local, NumPy)   -> data/alice/index/
ale4 gen-qa -c $C                # Q&A pairs via OpenAI            -> data/alice/qa.jsonl
ale4 sft -c $C                   # fine-tune on Q&A with passages  -> checkpoints/<run>/sft
ale4 rate -c $C                  # pick the better of 2 answers    -> checkpoints/<run>/prefs.jsonl
ale4 dpo -c $C                   # learn from your preferences     -> checkpoints/<run>/dpo

ale4 chat -c $C                  # terminal Q&A (/rag on|off, /sources, /quit)
ale4 generate -c $C "Alice was beginning to"
ale4 web -c $C                   # Gradio UI at http://127.0.0.1:7860 (chat, continuation, rating)
```

The data folder (`chunks`, `qa.jsonl`, index) is shared between the two Alice configs, so Q&A pairs
are generated (and paid for) only once. Checkpoints and preferences are per run.

### What each stage does

- **ingest**: reads `.txt`/`.md` (strips Project Gutenberg header/license, unwraps hard-wrapped
  lines) and `.pdf` (converted to Markdown with `pymupdf4llm`, preserving code blocks and
  structure), then packs paragraphs into overlapping ~1000-character chunks.
- **pretrain**: language modeling on the full corpus, validating on the last 10% of each
  document. For `scratch` this is where the model learns the language; the best checkpoint by
  validation loss is kept and training stops early after `early_stopping_patience` evaluations
  without improvement (small corpora overfit quickly). For `pretrained` it is optional domain
  adaptation.
- **gen-qa**: for each chunk, the OpenAI model (`qa.model`, default `gpt-5-mini`) writes grounded
  question/answer pairs. Resumable: progress is tracked in `qa_progress.json`; cap cost with
  `--set qa.max_chunks=50`.
- **sft**: trains the model to answer a question given passages. Each example's prompt contains
  the passage the pair came from plus `context_k - 1` retrieved passages, the same layout used at
  inference, so the model learns to use RAG context. Only answer tokens are supervised.
- **rate / dpo** (the RL stage): the model samples two answers per question; you choose the better
  one, or write your own when both are bad. DPO then raises the probability of preferred answers
  relative to the starting model (reference log-probs are computed once up front).
  Collect at least ~50–100 preferences before running `dpo`. You can repeat the loop: rate the DPO
  model and run `ale4 dpo --set dpo.init_from=dpo` again.

Checkpoint selection: stages use `init_from: auto` (the latest earlier stage, or the base model);
`chat`/`web`/`rate` use the latest of `dpo` > `sft` > `pretrain`. Pass `--checkpoint sft` (or
`base`, a stage name, or a path) to choose explicitly.

## Expectations

- **Scratch mode** needs much more text than one book: on Alice alone (~38k tokens) the tiny
  model memorizes the book and validation loss bottoms out after ~200 steps. The Alice configs
  therefore also download Through the Looking-Glass, The Hunting of the Snark, Sylvie and Bruno,
  Peter Pan, The Wonderful Wizard of Oz and The Jungle Book. Even so, scratch Q&A is limited
  because the model never saw general English.
- **Qwen2.5-0.5B + RAG + SFT** gives the most useful, grounded answers. Qwen2.5-1.5B fits on
  16 GB with LoRA (`--set pretrained.model_name=Qwen/Qwen2.5-1.5B-Instruct`); full fine-tuning
  on 16 GB is only realistic for 0.5B.

## New documents (CLRS, Goodrich, design patterns…)

```bash
cp configs/template-pdf.yaml configs/clrs.yaml   # edit project/title/paths
mkdir -p input/clrs && cp /path/to/clrs.pdf input/clrs/
ale4 ingest -c configs/clrs.yaml
# then index, gen-qa, sft, rate, dpo as above
```

## Layout

```
ale4/
  cli.py              commands
  config.py           defaults, YAML loading, paths, checkpoint resolution
  data/               download + ingest/chunking
  tokenizer/bpe.py    BPE training + scratch chat template
  models/gpt.py       from-scratch transformer
  models/backend.py   common interface over scratch GPT and HF models (LoRA via peft)
  train/              loop.py, pretrain.py, sft.py, dpo.py
  qa/generate.py      OpenAI Q&A generation
  rag/index.py        embeddings + NumPy search
  inference.py        Assistant (RAG + generation), terminal chat
  rate.py             preference collection
  ui/web.py           Gradio UI
configs/              run configs
tests/                pytest suite (`pytest`)
```
