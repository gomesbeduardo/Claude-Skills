#!/usr/bin/env python3
"""Stop do modo noite: só libera a saída com o bloco NOITE_STATUS (e handoff, se continuar)."""
import json
import os
import re
import sys

PADRAO = re.compile(r"^NOITE_STATUS:\s*(pronto|continuar|bloqueada)\b", re.M)


def bloquear(motivo):
    sys.stdout.write(json.dumps({"decision": "block", "reason": motivo}))


def handoff_ok(caminho):
    try:
        with open(caminho) as f:
            return f.read().strip() != ""
    except OSError:
        return False


def main():
    if os.environ.get("CLAUDE_NOITE") != "1" or not os.environ.get("NOITE_DIR"):
        return 0
    if os.environ.get("NOITE_SESSAO") == "revisao":  # sessão /pr-reviewer: nunca imprime NOITE_STATUS
        return 0
    try:
        dados = json.loads(sys.stdin.read())
        sid = dados["session_id"]
        if not isinstance(sid, str) or not sid.replace("-", "").replace("_", "").isalnum():
            return 0
        msg = dados.get("last_assistant_message") or ""
        if not isinstance(msg, str):
            msg = ""
        m = PADRAO.search(msg)
        pasta = os.path.join(os.environ["NOITE_DIR"], "saidas")
        arq = os.path.join(pasta, sid)

        def pode_bloquear():
            """Teto de 3 bloqueios por sessão, somando as duas causas (sem status / handoff)."""
            try:
                with open(arq) as f:
                    n = int(f.read().strip())
            except (OSError, ValueError):
                n = 0
            if n >= 3:
                return False
            os.makedirs(pasta, exist_ok=True)
            with open(arq, "w") as f:
                f.write(str(n + 1))
            return True

        if not m:
            if not pode_bloquear():
                return 0
            bloquear(
                "Night mode: finish with the status block as the last lines of your message, "
                "each on its own line starting at column 0:\n"
                "NOITE_STATUS: pronto | continuar | bloqueada\n"
                "NOITE_RESUMO: <one line>\n"
                "Use `pronto` only after running the verification command; `continuar` after "
                "writing the handoff; `bloqueada` when you wrote a pendência you depend on.")
            return 0
        if m.group(1) == "continuar":
            handoff = os.environ.get("NOITE_HANDOFF", "")
            if not (handoff and handoff_ok(handoff)) and pode_bloquear():
                bloquear(
                    f"Night mode: you ended with `NOITE_STATUS: continuar` but the handoff "
                    f"file {handoff} is missing or empty. Write it (state, files touched, "
                    "what's left, failed attempts, next step), then end again with the status block.")
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
