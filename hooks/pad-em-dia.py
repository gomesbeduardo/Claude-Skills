#!/usr/bin/env python3
# Stop (só no dash-asten): o Pad é o painel do responsável, e toda sessão o mantém em dia.
# Se o turno teve um evento de entrega (git commit, git push, glab mr create/merge/update/close,
# edição do ESTADO-SESSAO.md ou de uma spec em docs/specs/) depois da última atualização do Pad
# (pad item create/update/note/comment/decide), o turno não termina: o hook devolve o que fazer.
# Na segunda parada seguida sem atualizar (stop_hook_active), deixa terminar e avisa o
# responsável, para não prender a sessão em laço. Registro em ~/.cache/claude-lembrete/pad-em-dia.log.
import json
import os
import re
import sys
from datetime import datetime

HOME = os.path.expanduser("~")
PASTAS = (f"{HOME}/dev/asten/dash-excel", f"{HOME}/dev/asten/worktrees/dash-excel")
LOG = f"{HOME}/.cache/claude-lembrete/pad-em-dia.log"
PAD = f"{HOME}/pad-teste/bin/pad"

ENTREGA = re.compile(
    r"\bgit\s+(?:-C\s+\S+\s+)?(?:commit|push)\b"
    r"|\bglab\s+mr\s+(?:create|merge|update|close)\b"
)
ATUALIZOU = re.compile(r"\bpad\b[^\n]*\bitem\s+(?:create|save|update|bulk-update|note|comment|decide)\b")
ARQUIVO_DE_ENTREGA = re.compile(r"ESTADO-SESSAO\.md$|/docs/specs/\d{3}[^/]*\.md$")


def registrar(texto: str) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M} {texto}\n")


def chamadas(caminho: str):
    """Chamadas de ferramenta da sessão principal, na ordem do transcript."""
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            try:
                e = json.loads(linha)
            except json.JSONDecodeError:
                continue
            if e.get("type") != "assistant" or e.get("isSidechain"):
                continue
            conteudo = (e.get("message") or {}).get("content")
            if not isinstance(conteudo, list):
                continue
            for bloco in conteudo:
                if isinstance(bloco, dict) and bloco.get("type") == "tool_use":
                    yield bloco.get("name", ""), bloco.get("input") or {}


def main() -> int:
    dados = json.load(sys.stdin)
    cwd = dados.get("cwd", "")
    if not any(cwd == p or cwd.startswith(p + "/") for p in PASTAS):
        return 0
    transcript = dados.get("transcript_path", "")
    if not transcript or not os.path.isfile(transcript):
        return 0

    pendentes: list[str] = []
    for nome, entrada in chamadas(transcript):
        if nome == "Bash":
            comando = str(entrada.get("command", ""))
            if ATUALIZOU.search(comando):
                pendentes = []
            elif ENTREGA.search(comando):
                pendentes.append(ENTREGA.search(comando).group(0))
        elif nome in ("Edit", "Write", "MultiEdit"):
            caminho = str(entrada.get("file_path", ""))
            if ARQUIVO_DE_ENTREGA.search(caminho):
                pendentes.append(os.path.basename(caminho))
    if not pendentes:
        return 0

    eventos = ", ".join(dict.fromkeys(pendentes))
    if dados.get("stop_hook_active"):
        registrar(f"liberado sem atualizar ({cwd}): {eventos}")
        print(json.dumps({"systemMessage": f"Pad não atualizado nesta sessão depois de: {eventos}."}, ensure_ascii=False))
        return 0

    registrar(f"cobrado ({cwd}): {eventos}")
    motivo = (
        f"Pad em dia (obrigatório no dash-asten): o turno teve {eventos} sem atualizar o Pad depois. "
        f"Antes de terminar, atualize o item da frente no workspace dash-asten: "
        f"`{PAD} item list entregas --workspace dash-asten` para achar o ref; "
        f"mudou de etapa → `{PAD} item update <ref> --status \"<etapa>\" --field mr=<url> --workspace dash-asten`; "
        f"não mudou → `{PAD} item note <ref> \"<o que avançou>\" --workspace dash-asten`; "
        f"frente nova → `{PAD} item create entregas \"<título>\" --status \"<etapa>\" --workspace dash-asten`. "
        f"Mudou o rumo ou surgiu decisão do responsável → atualize Direção ou Decisões. "
        f"O Pad roda como serviço do usuário (pad.service, sobe com o sistema); se estiver parado: "
        f"`systemctl --user restart pad` e `journalctl --user -u pad -n 20` para ver o motivo."
    )
    print(json.dumps({"decision": "block", "reason": motivo}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
