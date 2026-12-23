"""Offline suite defaults, even on a machine configured for live inference."""

import pytest

from app.config import settings
from app.main import app


@pytest.fixture(autouse=True)
def offline_defaults(monkeypatch):
    monkeypatch.setattr(settings, "llm_mode", "demo")
    monkeypatch.setitem(app.state._state, "adapters", ())
