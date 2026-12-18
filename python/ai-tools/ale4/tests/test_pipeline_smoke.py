"""End-to-end smoke test of the scratch pipeline on a tiny model (no network, CPU only)."""

from ale4.config import get_paths, is_checkpoint
from ale4.data.ingest import ingest
from ale4.inference import Assistant
from ale4.tokenizer.bpe import train_tokenizer
from ale4.train.dpo import run_dpo
from ale4.train.pretrain import run_pretrain
from ale4.train.sft import run_sft
from ale4.utils import read_jsonl, write_jsonl


def test_scratch_pipeline(tiny_cfg):
    paths = get_paths(tiny_cfg)

    ingest(tiny_cfg)
    chunks = read_jsonl(paths.chunks)
    assert chunks and all("START OF" not in c["text"] for c in chunks)

    train_tokenizer(tiny_cfg)
    run_pretrain(tiny_cfg)
    assert is_checkpoint(paths.stage("pretrain"))

    write_jsonl(paths.qa, [
        {"chunk_id": chunks[0]["id"], "source": "book.txt", "question": "Who ran by Alice?", "answer": "A White Rabbit with pink eyes."},
        {"chunk_id": chunks[0]["id"], "source": "book.txt", "question": "Was Alice tired?", "answer": "Yes, very tired."},
        {"chunk_id": chunks[-1]["id"], "source": "book.txt", "question": "What did the Rabbit say?", "answer": "Oh dear! I shall be late!"},
    ])
    run_sft(tiny_cfg)
    assert is_checkpoint(paths.stage("sft"))

    assistant = Assistant(tiny_cfg)
    answer, _, messages = assistant.answer("Who ran by Alice?", use_rag=False, max_new_tokens=5)
    assert isinstance(answer, str)

    write_jsonl(paths.prefs, [
        {"question": "Who ran by Alice?", "messages": messages, "chosen": "A White Rabbit.", "rejected": "A cat."},
    ])
    run_dpo(tiny_cfg)
    assert is_checkpoint(paths.stage("dpo"))
