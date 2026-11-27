#!/usr/bin/env python3
"""PreToolUse: o explorer-haiku so roda para busca de alvo concreto.

Guarda de custo, nao de seguranca: qualquer coisa inesperada passa (fail open).
"""
import json
import re
import sys

EXT = ("ts tsx js jsx mjs cjs py md json yml yaml toml sql css scss html sh "
       "go rs java kt swift rb php env lock").replace(" ", "|")

ANCHORS = re.compile("|".join([
    r"`[^`\n]+`",
    r'"[^"\n]{2,}"',
    r"(?<!\w)'[^'\n]{2,}'(?!\w)",
    r"“[^”\n]{2,}”",
    r"[\w.~*\-/]*(?:[A-Za-z.]/|/[A-Za-z.])[\w.~*\-/]*",
    r"[\w.~\-/]*\*[\w.~*\-/]*",
    rf"\b[\w\-]+\.(?:{EXT})(?!\w)",
    r"\b[A-Za-z_]\w*\(\)",
    r"\b[a-z]+[A-Z]\w*",
    r"\b[a-z0-9]+(?:_[a-z0-9]+)+\b",
    r"\b[A-Z0-9]+(?:_[A-Z0-9]+)+\b",
]))

NEEDS_EXPLORER = re.compile("|".join([
    r"como funciona", r"como .* funciona", r"por que", r"porque ", r"explique",
    r"explica", r"entender", r"fluxo", r"regra de neg", r"cálculo",
    r"calculo", r"calcula", r"how does", r"how do", r"why", r"explain",
    r"understand", r"flow", r"business rule", r"calculat", r"autentica",
    r"permiss", r"segredo", r"credencia", r"auth", r"secret", r"credential",
]), re.IGNORECASE)

MAX_LEN = 2000

REASONS = {
    "no_target": "explorer-haiku: o brief não tem alvo concreto (nome entre crases, caminho, "
                 "texto entre aspas ou identificador). Diga o que procurar, ou use o explorer para mapear.",
    "needs_explorer": "explorer-haiku: o brief pede entendimento, regra, cálculo ou área sensível. "
                      "Isso é do explorer (Sonnet).",
    "too_long": "explorer-haiku: brief longo demais para uma busca de alvo claro. "
                "Encurte para o que procurar, ou use o explorer.",
}


CONJUNCTIONS = re.compile(r"\b(?:e/ou|ou/e|and/or|or/and)\b", re.IGNORECASE)


def verdict(prompt):
    prompt_len = len(prompt)
    prompt = CONJUNCTIONS.sub(" ", prompt)
    if not ANCHORS.search(prompt):
        return "no_target"
    if NEEDS_EXPLORER.search(ANCHORS.sub(" ", prompt)):
        return "needs_explorer"
    if prompt_len > MAX_LEN:
        return "too_long"
    return None


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") not in ("Agent", "Task"):
            return
        tool_input = data.get("tool_input") or {}
        if tool_input.get("subagent_type") != "explorer-haiku":
            return
        reason = verdict(str(tool_input.get("prompt") or ""))
    except Exception:
        return
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASONS[reason],
        }}, ensure_ascii=False))


if __name__ == "__main__":
    main()
