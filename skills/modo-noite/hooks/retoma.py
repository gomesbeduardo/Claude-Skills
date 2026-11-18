#!/usr/bin/env python3
"""SessionStart (matcher compact) do modo noite: reinjeta tarefa e regras depois da compactação."""
import json
import os
import sys


def main():
    if os.environ.get("CLAUDE_NOITE") != "1" or not os.environ.get("NOITE_DIR"):
        return 0
    if os.environ.get("NOITE_SESSAO") == "revisao":  # sessão /pr-reviewer: sem reinjeção nem handoff
        return 0
    try:
        try:
            dados = json.loads(sys.stdin.read())
            sid = dados.get("session_id", "") if isinstance(dados, dict) else ""
        except ValueError:
            sid = ""
        env = os.environ
        issue = env.get("NOITE_ISSUE", "?")
        handoff = env.get("NOITE_HANDOFF", "")
        md = env.get("NOITE_MD", "")
        dir_ = env["NOITE_DIR"]
        partes = [
            "NIGHT MODE is active and nobody is watching this session. Never ask the user "
            "anything and never wait for a reply.",
            f"Your task is GitHub issue #{issue}. Re-read the skill `modo-noite`, section "
            "\"executar\", and the entry for this issue in the queue file (NOITE_FILA, "
            "field `respostas` included).",
            f"If it exists, read the handoff file {handoff} first." if handoff else "",
            f"Re-read {md} (your section, and the Pendências you already wrote)." if md else "",
            "Output rules: redirect long command output to "
            f"{dir_}/logs/ and bring only `tail -20` into the conversation; do not re-read "
            "large files; do not write recaps.",
            "End your last message with the status block:\n"
            "NOITE_STATUS: pronto | continuar | bloqueada\nNOITE_RESUMO: <one line>",
        ]
        n = 0
        if isinstance(sid, str) and sid:
            try:
                with open(os.path.join(dir_, "compactacoes", sid)) as f:
                    n = int(f.read().strip())
            except (OSError, ValueError):
                n = 0
        if n >= 2:
            partes.append(
                "This is the 2nd compaction: stop new work now, write the handoff to "
                f"{handoff} (state, files touched, what's left, failed attempts, next step) "
                "and end with `NOITE_STATUS: continuar`.")
        ctx = "\n".join(p for p in partes if p)
        sys.stdout.write(json.dumps({"hookSpecificOutput": {
            "hookEventName": "SessionStart", "additionalContext": ctx}}))
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
