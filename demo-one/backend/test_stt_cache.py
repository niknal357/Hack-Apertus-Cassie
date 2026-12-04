"""Check fresh conversions, pre-migration caches and offline startup without model weights."""
import json
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import stt_local


def test_fresh_conversion_and_cache_repair():
    with tempfile.TemporaryDirectory() as root:
        repo = Path(root) / "flix"
        repo.mkdir()
        config = {"feature_size": 128}
        (repo / "processor_config.json").write_text(json.dumps({"feature_extractor": config}))
        (repo / "model.safetensors").touch()
        (repo / "tokenizer.json").write_text("{}")

        def convert(source, *, copy_files):
            assert copy_files == ["preprocessor_config.json", "tokenizer.json"]
            assert json.loads((Path(source) / copy_files[0]).read_bytes()) == config

            class Converter:
                def convert(self, out, quantization):
                    out = Path(out)
                    out.mkdir()
                    (out / "model.bin").touch()
                    for asset in copy_files:
                        (out / asset).write_bytes((Path(source) / asset).read_bytes())
            return Converter()

        with patch.object(stt_local, "CACHE", Path(root) / "cache"), \
             patch("ctranslate2.converters.TransformersConverter", side_effect=convert) as converter:
            cache = stt_local._ct2_path(str(repo))
            assert not (repo / "preprocessor_config.json").exists()
            (cache / "preprocessor_config.json").unlink()
            assert stt_local._ct2_path(str(repo)) == cache
            assert json.loads((cache / "preprocessor_config.json").read_bytes()) == config
            assert converter.call_count == 1


def test_offline_missing_model():
    for flag in ("HF_HUB_OFFLINE", "STT_OFFLINE"):
        with patch.dict(os.environ, {flag: "1"}), \
             patch("huggingface_hub.snapshot_download", side_effect=FileNotFoundError) as download:
            try:
                stt_local.model_files("missing/checkpoint", ["*.json"])
            except RuntimeError as exc:
                assert "offline" in str(exc) and "missing/checkpoint" in str(exc)
            else:
                raise AssertionError("missing offline checkpoint was accepted")
            assert download.call_args.kwargs["local_files_only"] is True


def test_bin_mismatch_is_rejected_before_warmup():
    model = SimpleNamespace(model=SimpleNamespace(n_mels=128),
                            feature_extractor=SimpleNamespace(mel_filters=SimpleNamespace(shape=(80, 201))))
    with patch.object(stt_local, "_ct2_path", return_value=Path("model")), \
         patch("faster_whisper.WhisperModel", return_value=model) as load, \
         patch.dict(os.environ, STT_WORKERS="3"), patch.object(stt_local.FasterWhisperBackend, "_warm") as warm:
        try:
            stt_local.FasterWhisperBackend("model")
        except RuntimeError as exc:
            assert "expects 128 mel bins, feature extractor uses 80" in str(exc)
        else:
            raise AssertionError("mismatched model and feature extractor accepted")
        assert load.call_args.kwargs["num_workers"] == 3 and stt_local.workers("mlx") == 1
        warm.assert_not_called()


if __name__ == "__main__":
    test_fresh_conversion_and_cache_repair()
    test_offline_missing_model()
    test_bin_mismatch_is_rejected_before_warmup()
    print("3 STT cache checks passed")
