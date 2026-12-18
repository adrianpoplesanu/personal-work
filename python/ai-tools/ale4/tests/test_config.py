import json

import pytest

from ale4.config import get_paths, load_config, resolve_checkpoint


def test_overrides_parse_yaml_values():
    cfg = load_config(None, ["sft.epochs=5", "sft.lr=1e-4", "qa.max_chunks=null", "title=hello world"])
    assert cfg["sft"]["epochs"] == 5
    assert cfg["sft"]["lr"] == pytest.approx(1e-4)
    assert cfg["qa"]["max_chunks"] is None
    assert cfg["title"] == "hello world"
    assert cfg["dpo"]["beta"] == 0.1


def test_invalid_mode_rejected():
    with pytest.raises(ValueError):
        load_config(None, ["mode=other"])


def test_resolve_checkpoint_auto(tiny_cfg):
    paths = get_paths(tiny_cfg)
    assert resolve_checkpoint(tiny_cfg, "auto", "sft") is None
    assert resolve_checkpoint(tiny_cfg, "base", "sft") is None

    for stage in ("pretrain", "sft"):
        paths.stage(stage).mkdir(parents=True)
        (paths.stage(stage) / "meta.json").write_text(json.dumps({"kind": "scratch"}))

    assert resolve_checkpoint(tiny_cfg, "auto", "sft") == paths.stage("pretrain")
    assert resolve_checkpoint(tiny_cfg, "auto", "dpo") == paths.stage("sft")
    assert resolve_checkpoint(tiny_cfg, "auto") == paths.stage("sft")
    with pytest.raises(FileNotFoundError):
        resolve_checkpoint(tiny_cfg, "dpo")
