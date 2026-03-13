import pytest

from core.ai_processor import AIConfigurationError, AIProcessor


def test_ai_processor_requires_google_api_key(monkeypatch):
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with pytest.raises(AIConfigurationError):
        AIProcessor()
