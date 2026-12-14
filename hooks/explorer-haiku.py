#!/usr/bin/env python3
"""PreToolUse: o Explore (Haiku) so localiza; pedido de explicacao vai ao explorer (Sonnet).

Nega o brief ao Explore que pede como algo funciona, por que, fluxo ou regra.
Busca (onde fica X, quem chama Y, lista de arquivos) passa. Nome entre crases e
nome de arquivo ou caminho sao alvo, nao pergunta. Guarda de custo, nao de
seguranca: qualquer coisa inesperada passa (fail open).
"""
import json
import re
import sys

TARGETS = re.compile(r"`[^`\n]*`|\S*(?:/|\.[A-Za-z0-9]{1,5}\b)\S*")

EXPLANATION = re.compile("|".join([
    r"\bcomo\b[^.?!\n]*\bfunciona\w*", r"\bpor qu[eê]\b", r"\bexpli(?:ca|car|que)\b",
    r"\bfluxos?\b", r"\bregras?\b", r"\bhow (?:does|do|it works)\b",
    r"\bexplain\b", r"\bwhy\b", r"\bflows?\b", r"\bbusiness rules?\b",
]), re.IGNORECASE)

REASON = ("Pedido de explicação vai ao `explorer` (Sonnet): o Explore só localiza "
          "(onde fica X, quem chama Y, lista de arquivos). Mande ao explorer.")


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") not in ("Agent", "Task"):
            return
        tool_input = data.get("tool_input") or {}
        if tool_input.get("subagent_type") != "Explore":
            return
        asks = EXPLANATION.search(TARGETS.sub(" ", str(tool_input.get("prompt") or "")))
    except Exception:
        return
    if asks:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": REASON,
        }}, ensure_ascii=False))


if __name__ == "__main__":
    main()
