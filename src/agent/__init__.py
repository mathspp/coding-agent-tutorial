from .tools.bash import BashSession
from .tools.str_replace_based_edit_tool import str_replace_based_edit_tool

from anthropic import Anthropic
import dotenv

dotenv.load_dotenv()

MODEL = "claude-haiku-4-5"
MAX_TOKENS = 1024

TOOLS = [
    {
        "type": "text_editor_20250728",
        "name": "str_replace_based_edit_tool",
    },
    {
        "type": "bash_20250124",
        "name": "bash",
    },
]


def main():
    client = Anthropic()
    bash_session = None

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

        content_dictionaries = []
        tool_results = []
        for block in response.content:
            content_dictionaries.append(block.to_dict())
            if block.type == "text":
                print(block.text)

            elif block.type == "tool_use":
                print(f"Using tool {block.name} with input = {block.input}.")
                if block.name == "str_replace_based_edit_tool":
                    is_error, result = str_replace_based_edit_tool(block.input)

                elif block.name == "bash":
                    if bash_session is None:
                        bash_session = BashSession()

                    is_error, result = False, ""
                    if block.input.get("restart"):
                        bash_session.close()
                        bash_session = BashSession()
                        is_error, result = False, "Bash session restarted."
                    if block.input.get("command"):
                        is_error, result = bash_session.run(block.input["command"], 10)

                else:
                    is_error, result = True, f"Unknown tool {block.name}."

                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                        "is_error": is_error,
                    }
                )

            else:
                print(block)
                raise RuntimeError(f"Can't handle block of type {block.type}.")

        context.append({"role": "assistant", "content": content_dictionaries})
        if tool_results:
            context.append({"role": "user", "content": tool_results})
        need_user_input = not tool_results
