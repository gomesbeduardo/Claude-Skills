#!/usr/bin/env python3
# SessionStart (só no dash-asten): acerta sozinho no Pad a etapa das Entregas que o GitLab já
# sabe. Para cada item com MR de código mergeado (título que não começa com "docs"): MR na main,
# ou na staging com o commit já na main → "produção"; só na staging → "staging". Só avança,
# nunca volta etapa. Com o servidor do Pad parado, não sobe nada (regra de memória): avisa.
# Registro em ~/.cache/claude-lembrete/pad-sync.log.
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime

HOME = os.path.expanduser("~")
PASTAS = (f"{HOME}/dev/asten/dash-excel", f"{HOME}/dev/asten/worktrees/dash-excel")
LOG = f"{HOME}/.cache/claude-lembrete/pad-sync.log"
PAD = f"{HOME}/pad-teste/bin/pad"
PROJETO = "projects/eduardo.gomes%2Fdash-mensal"
ETAPAS = ["spec em rascunho", "spec aprovada", "código", "revisão", "staging", "produção"]


def registrar(texto: str) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M} {texto}\n")


def rodar(*args: str) -> str:
    return subprocess.run(args, capture_output=True, text=True, timeout=10, check=True).stdout


def glab(caminho: str):
    return json.loads(rodar("glab", "api", "--hostname", "git.avmb.com.br", f"{PROJETO}/{caminho}"))


def etapa_do_mr(numero: str) -> str | None:
    mr = glab(f"merge_requests/{numero}")
    if mr.get("state") != "merged" or str(mr.get("title", "")).startswith("docs"):
        return None
    if mr.get("target_branch") == "main":
        return "produção"
    sha = mr.get("merge_commit_sha") or mr.get("squash_commit_sha") or mr.get("sha")
    ramos = {r.get("name") for r in glab(f"repository/commits/{sha}/refs?type=branch")}
    return "produção" if "main" in ramos else "staging"


def saida(texto: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": texto}}, ensure_ascii=False))


def main() -> int:
    dados = json.load(sys.stdin)
    cwd = dados.get("cwd", "")
    if not any(cwd == p or cwd.startswith(p + "/") for p in PASTAS) or not os.path.isfile(PAD):
        return 0
    try:
        urllib.request.urlopen("http://127.0.0.1:7777/", timeout=2)
    except OSError:
        saida("Pad desligado: a sincronia com o GitLab não rodou. Ao entregar, suba o servidor "
              f"(run_in_background, `timeout 60m env PAD_DATA_DIR={HOME}/pad-teste/dados {PAD} server start`) "
              "e atualize o item da frente; o hook pad-em-dia cobra no fim do turno.")
        return 0

    itens = json.loads(rodar(PAD, "item", "list", "entregas", "--workspace", "dash-asten", "--format", "json"))
    mudancas: list[str] = []
    for item in itens:
        campos = item.get("fields") or {}
        m = re.search(r"/merge_requests/(\d+)", str(campos.get("mr", "")))
        atual = campos.get("status", "")
        if not m or atual not in ETAPAS:
            continue
        nova = etapa_do_mr(m.group(1))
        if nova and ETAPAS.index(nova) > ETAPAS.index(atual):
            rodar(PAD, "item", "update", item["ref"], "--status", nova, "--workspace", "dash-asten")
            mudancas.append(f"{item['ref']} {atual} → {nova}")
    registrar(f"{len(itens)} itens conferidos; " + ("; ".join(mudancas) or "nada mudou"))
    if mudancas:
        saida("Pad sincronizado com o GitLab: " + "; ".join(mudancas) + ".")
    return 0


if __name__ == "__main__":
    sys.exit(main())
