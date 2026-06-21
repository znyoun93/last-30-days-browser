from __future__ import annotations

from openai import AsyncOpenAI

from app.synthesis.prompt import SYSTEM_PROMPT, build_user_prompt


class SynthesisService:
    def __init__(self, provider: str, api_key: str, model: str):
        self.provider = provider
        self.api_key = api_key
        self.model = model

    async def synthesize(self, query: str, compact_output: str, raw_markdown: str) -> str:
        if self.provider == "anthropic":
            return await self._synthesize_anthropic(query, compact_output, raw_markdown)
        return await self._synthesize_openai(query, compact_output, raw_markdown)

    async def _synthesize_openai(self, query: str, compact_output: str, raw_markdown: str) -> str:
        client = AsyncOpenAI(api_key=self.api_key)
        response = await client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": build_user_prompt(query, compact_output, raw_markdown)},
            ],
            temperature=0.4,
        )
        return response.choices[0].message.content.strip()

    async def _synthesize_anthropic(self, query: str, compact_output: str, raw_markdown: str) -> str:
        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=self.api_key)
        response = await client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": build_user_prompt(query, compact_output, raw_markdown)}],
        )
        return response.content[0].text.strip()
