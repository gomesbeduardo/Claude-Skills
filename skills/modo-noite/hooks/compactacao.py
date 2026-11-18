#!/usr/bin/env python3
"""PreCompact do modo noite: conta compactações por sessão e bloqueia a 3ª."""
import json
import os
import sys


def main():
    if os.environ.get("CLAUDE_NOITE") != "1" or not os.environ.get("NOITE_DIR"):
        return 0
    if os.environ.get("NOITE_SESSAO") == "revisao":  # sessão /pr-reviewer: sem contagem nem bloqueio
        return 0
    try:
        dados = json.loads(sys.stdin.read())
        sid = dados["session_id"]
        if not isinstance(sid, str) or not sid.replace("-", "").replace("_", "").isalnum():
            return 0
        pasta = os.path.join(os.environ["NOITE_DIR"], "compactacoes")
        arq = os.path.join(pasta, sid)
        try:
            with open(arq) as f:
                n = int(f.read().strip())
        except (OSError, ValueError):
            n = 0
        if n >= 2:
            handoff = os.environ.get("NOITE_HANDOFF", "")
            sys.stderr.write(
                "modo noite: 3ª compactação bloqueada; escreva o handoff em "
                f"{handoff} e termine com NOITE_STATUS: continuar\n")
            return 2
        os.makedirs(pasta, exist_ok=True)
        with open(arq, "w") as f:
            f.write(str(n + 1))
    except Exception:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
