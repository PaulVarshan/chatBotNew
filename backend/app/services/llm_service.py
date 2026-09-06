from openai import OpenAI

from app.config.settings import OPENROUTER_API_KEY


class LLMService:

    def __init__(self):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY
        )

    def generate_response(self, message: str) -> str:

        response = self.client.chat.completions.create(
            model="nvidia/nemotron-3.5-lightning:free",
            messages=[
                {
                    "role": "user",
                    "content": message
                }
            ]
        )

        return response.choices[0].message.content
