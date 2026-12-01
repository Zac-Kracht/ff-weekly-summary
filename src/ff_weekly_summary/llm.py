"""OpenAI adapter for generating a weekly league recap."""

from openai import OpenAI


class LLMClient:
    def __init__(self, api_key: str | None, model: str) -> None:
        self.api_key = api_key
        self.model = model

    def summarize(self, prompt: str) -> str:
        """Generate a recap using the OpenAI Responses API."""
        if not self.api_key:
            raise ValueError("Set LLM_API_KEY to use prompt modes that call the LLM.")

        client = OpenAI(api_key=self.api_key)
        response = client.responses.create(model=self.model, input=prompt)
        return response.output_text.strip()
