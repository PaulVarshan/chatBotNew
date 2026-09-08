from openai import OpenAI

from app.config.settings import OPENROUTER_API_KEY, OPENROUTER_MODEL


class LLMService:

    def __init__(self):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY
        )
        self.model = OPENROUTER_MODEL

    def generate_response(self, message: str) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a helpful assistant for AIESEC. "
                        "Provide direct, clear, and informative answers without including any internal thinking, thought process, or reasoning steps."
                    )
                },
                {
                    "role": "user",
                    "content": message
                }
            ],
            "max_tokens": 600,
            "temperature": 0.2
        }

        # Disable verbose reasoning tokens if supported by the model (e.g., Nemotron)
        if "nemotron" in self.model.lower():
            payload["extra_body"] = {"reasoning": {"effort": "none"}}

        response = self.client.chat.completions.create(**payload)

        return response.choices[0].message.content
