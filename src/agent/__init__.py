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
        return False, f.read_text()
    except Exception as e:
        return True, f"read({filepath}) failed: str(e)"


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


def bash(command):
    import subprocess

    print(f"About to run the command {command!r}.")
    allow = input("Allow? y/n >>> ").strip().casefold()
    if not allow.startswith("y"):
        return True, f"Running the command {command!r} was not authorised."

    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=30
        )
        return False, result.stdout if result.returncode == 0 else result.stderr
    except subprocess.TimeoutExpired:
        return True, f"bash({command}) timed out after 30 seconds"
    except Exception as e:
        return True, f"bash({command}) failed: {str(e)}"


TOOLS.append(
    {
        "name": "bash",
        "description": "Runs a bash command and returns the output.",
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "The bash command to execute.",
                }
            },
            "required": ["command"],
        },
    }
)


def write(filepath, content):
    from pathlib import Path

    f = Path(filepath)
    try:
        f.write_text(content)
        return False, f"Successfully wrote to {filepath}"
    except Exception as e:
        return True, f"write({filepath}) failed: {str(e)}"


TOOLS.append(
    {
        "name": "write",
        "description": "Writes the string content to the file filepath.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {
                    "type": "string",
                    "description": "The relative or absolute path of the file to write.",
                },
                "content": {
                    "type": "string",
                    "description": "The string content to write to the file.",
                },
            },
            "required": ["filepath", "content"],
        },
    }
)


def replace(filepath, old, new):
    from pathlib import Path

    f = Path(filepath)
    try:
        content = f.read_text()
        new_content = content.replace(old, new)
        f.write_text(new_content)
        return False, f"Successfully replaced occurrences in {filepath}"
    except Exception as e:
        return True, f"replace({filepath}) failed: {str(e)}"


TOOLS.append(
    {
        "name": "replace",
        "description": "Replaces occurrences of the string old with occurrences of the string new in the file filepath.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {
                    "type": "string",
                    "description": "The relative or absolute path of the file to modify.",
                },
                "old": {
                    "type": "string",
                    "description": "The string to be replaced.",
                },
                "new": {
                    "type": "string",
                    "description": "The string to replace with.",
                },
            },
            "required": ["filepath", "old", "new"],
        },
    }
)


def insert(filepath, line, content):
    from pathlib import Path

    f = Path(filepath)
    try:
        lines = f.read_text().splitlines(keepends=True)
        # Insert at the specified line (1-indexed)
        if line < 1 or line > len(lines) + 1:
            return (
                True,
                f"insert({filepath}) failed: line number {line} out of range (1-{len(lines) + 1})",
            )
        lines.insert(line - 1, content if content.endswith("\n") else content + "\n")
        f.write_text("".join(lines))
        return False, f"Successfully inserted content at line {line} in {filepath}"
    except Exception as e:
        return True, f"insert({filepath}) failed: {str(e)}"


TOOLS.append(
    {
        "name": "insert",
        "description": "Inserts the string content at the line number line in the file filepath.",
        "input_schema": {
            "type": "object",
            "properties": {
                "filepath": {
                    "type": "string",
                    "description": "The relative or absolute path of the file to modify.",
                },
                "line": {
                    "type": "integer",
                    "description": "The line number where content should be inserted (1-indexed).",
                },
                "content": {
                    "type": "string",
                    "description": "The string content to insert.",
                },
            },
            "required": ["filepath", "line", "content"],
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

        content_dictionaries = []
        tool_results = []
        for block in response.content:
            content_dictionaries.append(block.to_dict())
            if block.type == "text":
                print(block.text)

            elif block.type == "tool_use":
                print(f"Using tool {block.name} with input = {block.input}.")
                if block.name == "read":
                    is_error, result = read(block.input["filepath"])
                elif block.name == "bash":
                    is_error, result = bash(block.input["command"])
                elif block.name == "write":
                    is_error, result = write(
                        block.input["filepath"], block.input["content"]
                    )
                elif block.name == "replace":
                    is_error, result = replace(
                        block.input["filepath"], block.input["old"], block.input["new"]
                    )
                elif block.name == "insert":
                    is_error, result = insert(
                        block.input["filepath"],
                        block.input["line"],
                        block.input["content"],
                    )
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
