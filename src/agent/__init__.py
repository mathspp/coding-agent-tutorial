from anthropic import Anthropic
import dotenv

dotenv.load_dotenv()

MODEL = "claude-haiku-4-5"
MAX_TOKENS = 1024

TOOLS = []


def read(filepath):
    from pathlib import Path

    f = Path(filepath)
    try:
        return f.read_text()
    except Exception as e:
        return f"Couldn't read the file because of this error: {e}"


TOOLS.append(
    {
        "name": "read",
        "description": "Reads the text contents of a file given its filepath.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {
                    "type": "string",
                    "description": "The relative or absolute path of the file to read.",
                }
            },
            "required": ["filepath"],
        },
    }
)


def main():
    client = Anthropic()

    context = []
    need_user_input = True
    while True:
        if need_user_input:
            user_message = input(" >>> ").strip()

            if user_message.startswith("/"):
                if user_message.startswith(("/quit", "/exit")):
                    break
                elif user_message.startswith("/help"):
                    print("Available commands: /exit, /help, /quit")
                else:
                    print(f"Unknown command {user_message!r}. Maybe use '/help'?")
                continue

            context.append({"role": "user", "content": user_message})

        response = client.messages.create(
            messages=context,
            model=MODEL,
            max_tokens=MAX_TOKENS,
            tools=TOOLS,
        )

        for block in response.content:
            print(block)
            if block.type == "text":
                context.append({"role": "assistant", "content": block.text})
            else:
                raise RuntimeError(f"Can't handle block of type {block.type}.")
