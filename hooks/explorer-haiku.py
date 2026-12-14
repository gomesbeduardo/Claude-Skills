#!/usr/bin/env python3
"""PreToolUse: o Explore (Haiku) so localiza; pedido de explicacao vai ao explorer (Sonnet).

Nega o brief ao Explore que pede como algo funciona, por que, ou fluxo/regra sem
palavra de localizacao, e o que cita area sensivel (auth, segredo, credencial).
Busca (onde fica X, quem chama Y, lista de arquivos) passa. Nome entre crases e
nome de arquivo ou caminho sao alvo, nao pergunta. Guarda de custo, nao de
seguranca: qualquer coisa inesperada passa (fail open).
"""
import json
import re
import sys

TARGETS = re.compile(r"`[^`\n]*`|\S*(?:/|\.[A-Za-z0-9]{1,5}\b)\S*")

STRONG = re.compile("|".join([
    r"\bcomo\b[^.?!\n]*\bfunciona\w*", r"\bpor qu[eê]\b", r"\bexpli(?:ca|car|que)\b",
    r"\bentender\b", r"\bhow (?:does|do|it works)\b", r"\bwhy\b", r"\bexplain\b",
    r"\bunderstand\b",
]), re.IGNORECASE)

WEAK = re.compile(r"\b(?:fluxos?|regras?|flows?|(?:business )?rules?)\b", re.IGNORECASE)

LOCATION = re.compile("|".join([
    r"\bonde\b", r"\bwhere\b", r"\bfind\b", r"\bac(?:ha|har|he)\b",
    r"\blocaliz[ae]\b", r"\blocate\b", r"\blist(?:a|ar)?\b", r"\bquais arquivos\b",
    r"\bwhich files\b", r"\bquem chama\b", r"\bwho calls\b",
]), re.IGNORECASE)

SENSITIVE = re.compile(
    r"\bauth\b|\bauthentica\w*|\bautentica\w*|\bpermiss\w*|\bsegredos?\b|"
    r"\bsecrets?\b|\bcredencia\w*|\bcredentials?\b", re.IGNORECASE)

REASON = ("Pedido de explicação vai ao `explorer` (Sonnet): o Explore só localiza "
          "(onde fica X, quem chama Y, lista de arquivos). Mande ao explorer.")
REASON_SENSITIVE = ("Brief do Explore que cita área sensível (auth, permissão, segredo, "
                    "credencial) vai ao `explorer` (Sonnet).")


def verdict(prompt):
    text = TARGETS.sub(" ", prompt)
    if STRONG.search(text) or (WEAK.search(text) and not LOCATION.search(text)):
        return REASON
    if SENSITIVE.search(text):
        return REASON_SENSITIVE
    return None


def main():
    try:
        data = json.load(sys.stdin)
        if data.get("tool_name") not in ("Agent", "Task"):
            return
        tool_input = data.get("tool_input") or {}
        if tool_input.get("subagent_type") != "Explore":
            return
        reason = verdict(str(tool_input.get("prompt") or ""))
    except Exception:
        return
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}, ensure_ascii=False))


if __name__ == "__main__":
    main()
