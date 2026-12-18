"""Command-line entry point: `ale4 <command> -c configs/<file>.yaml [--set key=value ...]`."""

from __future__ import annotations

import argparse

from ale4.config import STAGES, get_paths, is_checkpoint, load_config
from ale4.utils import read_jsonl


def status(cfg: dict) -> None:
    paths = get_paths(cfg)

    def mark(ok: bool) -> str:
        return "x" if ok else " "

    corpus = list(paths.corpus_dir.glob("*.txt")) if paths.corpus_dir.exists() else []
    rows = [
        ("input files", paths.input_dir, paths.input_dir.exists() and any(paths.input_dir.iterdir())),
        (f"corpus ({len(corpus)} docs)", paths.corpus_dir, bool(corpus)),
        (f"chunks ({len(read_jsonl(paths.chunks))})", paths.chunks, paths.chunks.exists()),
        (f"Q&A pairs ({len(read_jsonl(paths.qa))})", paths.qa, paths.qa.exists()),
        ("RAG index", paths.index_dir, (paths.index_dir / "embeddings.npy").exists()),
    ]
    if cfg["mode"] == "scratch":
        rows.append(("BPE tokenizer", paths.tokenizer, paths.tokenizer.exists()))
    rows += [(f"checkpoint: {s}", paths.stage(s), is_checkpoint(paths.stage(s))) for s in STAGES]
    rows.append((f"preferences ({len(read_jsonl(paths.prefs))})", paths.prefs, paths.prefs.exists()))

    model = f"{cfg['scratch']['preset']} GPT" if cfg["mode"] == "scratch" else cfg["pretrained"]["model_name"] + f" ({cfg['pretrained']['finetune']})"
    print(f"project: {cfg['project']} | mode: {cfg['mode']} | model: {model}")
    for label, path, ok in rows:
        print(f"  [{mark(ok)}] {label:<28} {path}")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="ale4", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name: str, help_text: str) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("-c", "--config", required=True, help="YAML config file")
        p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override a config value, e.g. --set sft.epochs=5")
        return p

    command("status", "show which pipeline artifacts exist")
    command("download", "download the Project Gutenberg books listed in the config into the input folder")
    command("ingest", "read input .txt/.pdf files, clean and chunk them")
    command("tokenizer", "train a byte-level BPE tokenizer on the corpus (scratch mode)")
    command("pretrain", "next-token training on the corpus")
    command("index", "build the RAG embedding index")
    command("gen-qa", "generate Q&A pairs from chunks with the OpenAI API")
    command("sft", "supervised fine-tuning on Q&A pairs")
    rate = command("rate", "compare pairs of answers in the terminal to collect preferences")
    rate.add_argument("--checkpoint", help="base | pretrain | sft | dpo | auto | path")
    command("dpo", "train on collected preferences with DPO")
    chat = command("chat", "interactive Q&A in the terminal")
    chat.add_argument("--checkpoint", help="base | pretrain | sft | dpo | auto | path")
    chat.add_argument("--no-rag", action="store_true", help="answer without retrieved passages")
    gen = command("generate", "continue a text prompt")
    gen.add_argument("prompt")
    gen.add_argument("--checkpoint")
    gen.add_argument("--max-new-tokens", type=int)
    web = command("web", "launch the local web UI (chat, continuation, rating)")
    web.add_argument("--checkpoint")
    web.add_argument("--share", action="store_true", help="create a public Gradio link")

    args = parser.parse_args(argv)
    cfg = load_config(args.config, args.set)

    if args.command == "status":
        status(cfg)
    elif args.command == "download":
        from ale4.data.download import download_gutenberg

        download_gutenberg(cfg)
    elif args.command == "ingest":
        from ale4.data.ingest import ingest

        ingest(cfg)
    elif args.command == "tokenizer":
        from ale4.tokenizer.bpe import train_tokenizer

        train_tokenizer(cfg)
    elif args.command == "pretrain":
        from ale4.train.pretrain import run_pretrain

        run_pretrain(cfg)
    elif args.command == "index":
        from ale4.rag.index import build_index

        build_index(cfg)
    elif args.command == "gen-qa":
        from ale4.qa.generate import generate_qa

        generate_qa(cfg)
    elif args.command == "sft":
        from ale4.train.sft import run_sft

        run_sft(cfg)
    elif args.command == "rate":
        from ale4.rate import rate_cli

        rate_cli(cfg, args.checkpoint)
    elif args.command == "dpo":
        from ale4.train.dpo import run_dpo

        run_dpo(cfg)
    elif args.command == "chat":
        from ale4.inference import chat_cli

        chat_cli(cfg, args.checkpoint, use_rag=False if args.no_rag else None)
    elif args.command == "generate":
        from ale4.inference import generate_cli

        generate_cli(cfg, args.prompt, args.checkpoint, args.max_new_tokens)
    elif args.command == "web":
        from ale4.ui.web import launch

        launch(cfg, args.checkpoint, args.share)


if __name__ == "__main__":
    main()
