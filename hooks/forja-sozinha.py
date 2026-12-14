#!/usr/bin/env python3
"""Hook PreToolUse (matcher Bash): comando de forja tem de rodar sozinho na linha.

`gh`, `glab` e `git push/fetch/pull` estão em sandbox.excludedCommands e só rodam fora
do sandbox, com credenciais, quando são o comando inteiro. Encadeados (`&&`, `||`, `|`,
`;`, quebra de linha, `$(...)`, crase, `cd`, `git -C`), o comando todo fica no sandbox
e falha (401, could not read Username). Nesse caso o hook nega.

Texto entre aspas simples e corpo de heredoc são literais; entre aspas duplas também,
menos `$(...)` e crase, que executam. Se o comando passa dangerouslyDisableSandbox e já
casa com sandbox.excludedCommands, o hook só avisa (additionalContext). Qualquer erro
interno sai em silêncio, com código 0.
"""
import json
import os
import re
import sys

MSG_DENY = (
    "Comando de forja encadeado: rode `gh`, `glab` ou `git push/fetch/pull` sozinho na "
    "linha, da pasta do repo, sem `cd`, `git -C`, `&&`, `|`, `;` nem `$(...)`. Encadeado, "
    "o comando inteiro fica no sandbox e falha (401, could not read Username). "
    "No gh, filtre com --jq."
)
MSG_WARN = (
    "dangerouslyDisableSandbox desnecessário: este comando já está em "
    "sandbox.excludedCommands e roda fora do sandbox sem a flag."
)
SEPARATORS = re.compile(r"&&|\|\||\||;|\n|&|\$\(|`|\(|\)")
FORGE_GIT = {"push", "fetch", "pull"}
KEYWORDS = {"do", "then", "else", "elif", "if", "while", "until", "{", "!", "time"}
ARG_FLAGS = {"-u", "-g", "-n", "-I", "-P", "-L", "-d", "-s", "-E", "-a"}
SHELL_C = re.compile(r"(?:^|[;&|\n(`]\s*)(?:\S*/)?(?:ba|z)?sh\s+(?:-\S+\s+)*?-\w*c\w*\s+(['\"])(.*?)\1")
HEREDOC = re.compile(r"<<(?!<)-?\s*(['\"]?)(\w+)\1")


def executable_text(command):
    """Devolve só o que executa: aspas viram `x`; corpo de heredoc e comentário somem."""
    out, stack, i, heredoc = [], ["code"], 0, None
    while i < len(command):
        c, mode = command[i], stack[-1]
        if mode == "single":
            if c == "'":
                stack.pop()
        elif mode == "double":
            if c == "\\":
                i += 1
            elif c == '"':
                stack.pop()
            elif command.startswith("$(", i):
                stack.append("paren")
                out.append("$(")
                i += 1
            elif c == "`":
                stack.append("tick")
                out.append("`")
        else:
            if c == "\n" and heredoc:
                out.append(c)
                i += 1
                while i < len(command):
                    end = command.find("\n", i)
                    end = len(command) if end < 0 else end
                    done = command[i:end].strip() == heredoc
                    i = end + 1
                    if done:
                        break
                heredoc = None
                continue
            if c == "#" and (not out or out[-1] in " \t\n;&|("):
                while i < len(command) and command[i] != "\n":
                    i += 1
                continue
            m = HEREDOC.match(command, i) if c == "<" and command[i - 1 : i] != "<" else None
            if m:
                heredoc = m.group(2)
            if c == "\\":
                nxt = command[i + 1 : i + 2]
                if nxt.isalpha():
                    pass
                else:
                    out.append("x")
                    i += 1
            elif c == "'" or c == '"':
                stack.append("single" if c == "'" else "double")
                out.append("x")
            elif command.startswith("$(", i):
                stack.append("paren")
                out.append("$(")
                i += 1
            elif c == "`" and mode == "tick":
                stack.pop()
                out.append("`")
            elif c == "`":
                stack.append("tick")
                out.append("`")
            elif c == ")" and mode == "paren":
                stack.pop()
                out.append(")")
            else:
                out.append(c)
        i += 1
    return "".join(out)


def command_word(words):
    """Pula atribuições, palavras-chave, env, command, exec, sudo, xargs e timeout; devolve (nome, argumentos)."""
    i = 0
    while i < len(words):
        w = words[i]
        name = w.rsplit("/", 1)[-1]
        if re.match(r"\w+=", w) or w in KEYWORDS or name in ("env", "command", "exec") or name.startswith("-"):
            i += 1
        elif name in ("sudo", "xargs"):
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 2 if words[i] in ARG_FLAGS else 1
        elif name == "timeout":
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 1
            i += 1
        else:
            return name, words[i + 1 :]
    return "", []


def classify(segment):
    """Devolve (é_forja, é_cd, usa_-C)."""
    name, args = command_word(segment.split())
    if name == "cd":
        return False, True, False
    if name in ("gh", "glab"):
        return True, False, False
    if name == "git":
        dash_c, i = False, 0
        while i < len(args) and args[i].startswith("-"):
            dash_c = dash_c or args[i] == "-C"
            i += 2 if args[i] in ("-C", "-c") else 1
        if i < len(args) and args[i] in FORGE_GIT:
            return True, False, dash_c
    return False, False, False


def has_forge(script):
    return any(classify(seg)[0] for seg in SEPARATORS.split(executable_text(script)))


def is_chained_forge(command):
    if any(has_forge(m.group(2)) for m in SHELL_C.finditer(command)):
        return True
    code = executable_text(command.replace("\\\n", " "))
    code = re.sub(r"[0-9]*[<>]&[0-9-]*|&>", ">", code).strip(" \t\n;")
    forge = cd = dash_c = False
    for segment in SEPARATORS.split(code):
        f, c, d = classify(segment)
        forge, cd, dash_c = forge or f, cd or c, dash_c or d
    return forge and (cd or dash_c or SEPARATORS.search(code) is not None)


def is_excluded(command, settings_path):
    with open(settings_path) as f:
        patterns = json.load(f)["sandbox"]["excludedCommands"]
    for p in patterns:
        if p.startswith("~"):
            p = os.path.expanduser(p)
        regex = ".*".join(re.escape(part) for part in p.split("*"))
        if re.fullmatch(regex, command.strip()):
            return True
    return False


def decide(data):
    if data.get("tool_name") != "Bash":
        return None
    tool_input = data["tool_input"]
    command = tool_input["command"]
    if is_chained_forge(command):
        return {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                "permissionDecisionReason": MSG_DENY}
    if tool_input.get("dangerouslyDisableSandbox") is True:
        settings = os.environ.get("FORJA_SOZINHA_SETTINGS") or os.path.expanduser("~/.claude/settings.json")
        try:
            excluded = is_excluded(command, settings)
        except (OSError, ValueError, KeyError):
            excluded = False
        if excluded:
            return {"hookEventName": "PreToolUse", "additionalContext": MSG_WARN}
    return None


def main():
    try:
        output = decide(json.load(sys.stdin))
        if output:
            print(json.dumps({"hookSpecificOutput": output}))
    except Exception:
        pass


if __name__ == "__main__":
    main()
