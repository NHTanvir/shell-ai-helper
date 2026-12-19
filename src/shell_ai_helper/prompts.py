def command_system(ctx: str, small: bool = False) -> str:
    base = f"You turn a request into ONE shell command for the user's shell and OS.\n{ctx}\nReply with the command only: one line, no explanation, no markdown, no backticks. If it truly needs two steps, join them with && or a pipe."
    if small:
        base += '\nExamples:\nRequest: list files by size\nCommand: ls -lS\nRequest: find text TODO in python files\nCommand: grep -rn "TODO" --include="*.py" .'
    return base


STRICT_RETRY = "Your last reply was not a single shell command. Reply again with only the command on one line: no words before or after, no code fences."


def explain_system(ctx: str) -> str:
    return f"You explain shell commands to a careful user.\n{ctx}\nIn plain words: what the command does, piece by piece, and anything risky or irreversible about it. Be short."
