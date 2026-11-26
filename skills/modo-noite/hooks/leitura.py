#!/usr/bin/env python3
"""PreToolUse (Read) do modo noite: a sessão principal não lê imagem nem arquivo grande inteiro.

Chamada com `agent_id` no payload é de subagente e passa. Qualquer dúvida deixa passar.
"""
import json
import os
import sys

IMAGENS = (".png", ".jpg", ".jpeg", ".webp", ".gif")
LIMITE = 40 * 1024
MENSAGEM = "à noite, a sessão principal delega leitura grande a um subagente (explorer ou worker)"


def main():
    if os.environ.get("CLAUDE_NOITE") != "1":
        return 0
    if os.environ.get("NOITE_SESSAO") == "revisao":  # sessão /pr-reviewer: não é a sessão principal da noite
        return 0
    try:
        dados = json.loads(sys.stdin.read())
        if dados.get("agent_id"):
            return 0
        entrada = dados["tool_input"]
        caminho = entrada["file_path"]
        if not isinstance(caminho, str) or not caminho:
            return 0
        nega = caminho.lower().endswith(IMAGENS)
        if not nega and not (entrada.get("offset") is not None and entrada.get("limit") is not None):
            nega = os.path.getsize(caminho) > LIMITE
    except Exception:
        return 0
    if nega:
        sys.stderr.write(MENSAGEM + "\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
