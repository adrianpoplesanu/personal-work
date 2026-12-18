import torch

from ale4.models.backend import ScratchBackend, load_backend
from ale4.models.gpt import GPT, GPTConfig
from ale4.prompting import build_messages, fit_messages
from ale4.tokenizer.bpe import END, SPECIAL_TOKENS, render_chat, train_bpe

from conftest import SAMPLE_TEXT


def make_backend(block_size=128):
    tokenizer = train_bpe([SAMPLE_TEXT], vocab_size=400, min_frequency=1)
    model = GPT(GPTConfig(vocab_size=tokenizer.get_vocab_size(), block_size=block_size, n_layer=2, n_head=2, n_embd=32))
    return ScratchBackend(model, tokenizer, torch.device("cpu"))


def test_bpe_roundtrip_and_special_tokens():
    tokenizer = train_bpe([SAMPLE_TEXT], vocab_size=400, min_frequency=1)
    text = "Alice saw a White Rabbit."
    assert tokenizer.decode(tokenizer.encode(text).ids) == text
    for token in SPECIAL_TOKENS:
        assert len(tokenizer.encode(token).ids) == 1
    prompt = render_chat([{"role": "user", "content": "hi"}])
    assert tokenizer.token_to_id(END) in tokenizer.encode(prompt).ids


def test_gpt_forward_shape():
    model = GPT(GPTConfig(vocab_size=100, block_size=16, n_layer=2, n_head=2, n_embd=32))
    logits = model(torch.randint(0, 100, (3, 10)))
    assert logits.shape == (3, 10, 100)


def test_generate_returns_text():
    backend = make_backend()
    out = backend.generate("Alice was", max_new_tokens=5, temperature=1.0, top_p=0.9)
    assert isinstance(out, str)


def test_save_load_roundtrip(tiny_cfg, tmp_path):
    backend = make_backend()
    backend.save(tmp_path / "ckpt", {"stage": "test"})
    loaded = load_backend(tiny_cfg, tmp_path / "ckpt", torch.device("cpu"))
    x = torch.randint(0, 100, (1, 8))
    backend.model.eval()
    loaded.model.eval()
    assert torch.allclose(backend.logits(x), loaded.logits(x))


def test_fit_messages_respects_budget(tiny_cfg):
    backend = make_backend(block_size=256)
    contexts = [SAMPLE_TEXT, SAMPLE_TEXT]
    messages = fit_messages(tiny_cfg, backend, "Who is Alice?", contexts, reserve=32)
    assert len(backend.encode(backend.format_prompt(messages))) <= 256 - 32
    user = messages[-1]["content"]
    assert "[1]" in user and "[2]" not in user
    assert user.endswith("Question: Who is Alice?")


def test_build_messages_without_context(tiny_cfg):
    messages = build_messages(tiny_cfg, "Who?", [])
    assert messages[-1]["content"] == "Who?"
    assert "a test book" in messages[0]["content"]
