from anthropic import Anthropic
import dotenv

dotenv.load_dotenv()

MODEL = "claude-haiku-4-5"
MAX_TOKENS = 1024


def read(filepath):
    from pathlib import Path

    f = Path(filepath)
    if not f.exists() or not f.is_file():
        return ""

    return f.read_text()


TOOL_INSTRUCTIONS = (
    "If you need to read a file, write the message "
    + "`tool_call: read('path/to/file')`."
    + " Don't send anything else before or after the tool call."
    + " As a response, you'll get the file contents."
)


def main():
    client = Anthropic()

    context = [{"role": "user", "content": TOOL_INSTRUCTIONS}]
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
        )

        for block in response.content:
            if block.type == "text":
                context.append({"role": "assistant", "content": block.text})

                if block.text.startswith("tool_call:"):
                    tool_call = block.text.removeprefix("tool_call: ")

                    if tool_call.startswith("read("):
                        filepath = (
                            tool_call.removeprefix("read(")
                            .removesuffix(")")
                            .strip("'\"")
                        )
                        result = read(filepath)
                    else:
                        print(f"Can't handle tool call {tool_call!r}.")
                        continue

                    context.append({"role": "user", "content": result})
                    need_user_input = False

                else:
                    print(block.text)
                    need_user_input = True

            else:
                print(block)
                raise RuntimeError(f"Can't handle block of type {block.type}.")
