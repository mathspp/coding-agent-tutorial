"""
Defines the text editor tool provided by Anthropic.
Reference: https://platform.claude.com/docs/en/agents-and-tools/tool-use/text-editor-tool
"""

import datetime as dt
from pathlib import Path
from shutil import copy2


def only_within_cwd(function):
    def restricted_function(input_dict):
        path = Path(input_dict["path"]).expanduser().resolve()
        if Path().resolve() not in path.parents:
            return (
                True,
                f"Can't access {path} because it's outside "
                + "the current working directory.",
            )
        return function(input_dict)

    return restricted_function


def make_path_backup(function):
    def wrapper(input_dict):
        path = Path(input_dict["path"]).expanduser().resolve()
        timestamp = dt.datetime.now().strftime("%y%m%d-%H%M%S")
        backup_path = path.with_name(f"{path.name}.{timestamp}.backup")
        copy2(path, backup_path)
        return function(input_dict)

    return wrapper


def str_replace_based_edit_tool(input_dict):
    command_functions = {
        "create": create,
        "str_replace": str_replace,
        "view": view,
        "insert": insert,
    }
    function = command_functions.get(input_dict["command"])
    if function is None:
        return True, f"Unknown function {input_dict['command']}"
    try:
        return function(input_dict)
    except Exception as e:
        return True, f"Command {input_dict['command']} failed with {e}."


@only_within_cwd
def create(input_dict):
    path = Path(input_dict["path"])
    if path.exists():
        return True, f"File {path} already exists."
    content = input_dict["file_text"]
    path.write_text(content)
    return False, "File created successfully."


@only_within_cwd
@make_path_backup
def str_replace(input_dict):
    path = Path(input_dict["path"])
    old = input_dict["old_str"]
    new = input_dict["new_str"]

    file_contents = path.read_text()
    count = file_contents.count(old)
    if count != 1:
        return (
            True,
            f"Replacement text shows up {count} times." + " No replacements were made.",
        )
    new_file_contents = file_contents.replace(old, new)
    if new_file_contents == file_contents:
        return True, "There was nothing to replace."
    path.write_text(new_file_contents)

    return False, "Replacement successful."


def view(input_dict):
    path = Path(input_dict["path"])
    if path.is_file():
        content = path.read_text()
        if "view_range" not in input_dict:
            return False, content

        from_, to_ = input_dict["view_range"]
        to_ = None if to_ == -1 else to_
        lines = content.splitlines(keepends=True)
        return False, "".join(lines[from_ - 1 : to_])

    return False, "\n".join(map(str, path.iterdir()))


@only_within_cwd
@make_path_backup
def insert(input_dict):
    path = Path(input_dict["path"])
    insert_index = input_dict["insert_line"]
    text_lines = input_dict["insert_text"].splitlines(keepends=True)
    file_lines = path.read_text().splitlines(keepends=True)

    new_lines = file_lines[:insert_index] + text_lines + file_lines[insert_index:]
    path.write_text("".join(new_lines))
    return False, "Text successfully inserted."
