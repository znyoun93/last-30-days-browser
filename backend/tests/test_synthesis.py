from unittest.mock import AsyncMock, patch

import pytest

from app.synthesis.service import SynthesisService


@pytest.mark.asyncio
async def test_synthesize_returns_model_text():
    service = SynthesisService(provider="openai", api_key="test", model="gpt-4.1-mini")
    mock_response = AsyncMock()
    mock_response.choices = [AsyncMock(message=AsyncMock(content="🌐 last30days v3.7.0 · synced 2026-06-21\n\nWhat I learned:\nTest"))]
    with patch("app.synthesis.service.AsyncOpenAI") as mock_client:
        mock_client.return_value.chat.completions.create = AsyncMock(return_value=mock_response)
        result = await service.synthesize("OpenClaw", compact_output="engine context", raw_markdown="# raw")
    assert result.startswith("🌐 last30days")
    assert "What I learned:" in result
