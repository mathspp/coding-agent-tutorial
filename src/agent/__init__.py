from anthropic import Anthropic
import dotenv

dotenv.load_dotenv()

MODEL = "claude-haiku-4-5"
MAX_TOKENS = 1024


def main():
    client = Anthropic()

    context = []
    while True:
        user_message = input(" >>> ").strip()

        if user_message.startswith("/"):
            if user_message.startswith(("/quit", "/exit")):
                break
            elif user_message.startswith("/help"):
                print("Available commands: /exit, /help, /quit")
            else:
                print(f"Unknown command {user_message!r}. Maybe use '/help'?")
            continue

        context.append(
            {
                "role": "user",
                "content": user_message,
            }
        )

        response = client.messages.create(
            messages=context,
            model=MODEL,
            max_tokens=MAX_TOKENS,
        )

        for block in response.content:
            if block.type == "text":
                print(block.text)
                context.append(
                    {
                        "role": "assistant",
                        "content": block.text,
                    }
                )
            else:
                print(block)
                raise RuntimeError(f"Can't handle block of type {block.type}.")
