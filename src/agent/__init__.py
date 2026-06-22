from anthropic import Anthropic
import dotenv

dotenv.load_dotenv()  # Load .env

MODEL = "claude-haiku-4-5"  # Cheap, fast model for this tutorial
MAX_TOKENS = 1024  # Controls costs during experimentation


def main() -> None:
    client = Anthropic()

    response = client.messages.create(
        messages=[
            {
                "role": "user",
                "content": "Tell me a joke.",
            }
        ],
        model=MODEL,
        max_tokens=MAX_TOKENS,
    )
    print(response.content)
