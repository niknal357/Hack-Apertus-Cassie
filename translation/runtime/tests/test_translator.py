"""Translator adapter resolution (no model is loaded)."""
import os
import warnings

import pytest

from dialect_voice import translator as T


def test_explicit_adapter_expands_user(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    d = tmp_path / "ad"
    d.mkdir()
    (d / "adapters.safetensors").write_bytes(b"")
    assert T.resolve_adapter("~/ad") == str(d)


def test_explicit_missing_adapter_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        T.resolve_adapter(str(tmp_path / "nope"))


def test_default_adapter_used_when_present(tmp_path, monkeypatch):
    (tmp_path / "adapters.safetensors").write_bytes(b"")
    monkeypatch.setattr(T, "DEFAULT_ADAPTER", str(tmp_path))
    assert T.resolve_adapter(None) == str(tmp_path)


def test_default_adapter_missing_warns(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "DEFAULT_ADAPTER", str(tmp_path / "missing"))
    with pytest.warns(UserWarning, match="BASE model"):
        assert T.resolve_adapter(None) is None


def test_base_model_on_purpose_no_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert T.resolve_adapter("") is None


def test_default_adapter_path_expanded():
    assert "~" not in T.DEFAULT_ADAPTER and os.path.isabs(T.DEFAULT_ADAPTER)


def test_translation_result_has_finish_reason():
    r = T.TranslationResult("x", 0.1, 3, 1, False, "length")
    assert r.finish_reason == "length"
