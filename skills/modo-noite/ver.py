#!/usr/bin/env python3
"""noite ver: acompanhamento ao vivo da noite. So le arquivos; nunca escreve nem mexe em processos.

Uso: python3 -I ver.py [repo]
Variaveis de teste: NOITE_VER_POLL (s entre leituras, padrao 1), NOITE_VER_OCIOSO (s sem log
crescer, depois do fim do lock, padrao 10).
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

ULTIMAS = 15
RE_STATUS = re.compile(r"NOITE_STATUS:\s*(\w+)")
RE_EXEC = re.compile(r"^(\d+)-(\d+)$")
RE_OUTRA = re.compile(r"^(revisao|publicar)-(\d+)$")
CHAVES = ("command", "file_path", "description", "prompt", "pattern", "url", "path")
COR = {"cab": "\033[1m", "tool": "\033[36m", "neg": "\033[31m", "fim": "\033[32m", "aux": "\033[33m",
       "hora": "\033[2m"}


def curto(s, n):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[:n - 1] + "…"


def resumo_input(inp):
    if isinstance(inp, dict):
        for k in CHAVES:
            if inp.get(k):
                return curto(inp[k], 100)
        return curto(json.dumps(inp, ensure_ascii=False), 100) if inp else ""
    return curto(inp, 100)


def descrever(nome):
    stem = os.path.basename(nome)[:-6]
    m = RE_EXEC.match(stem)
    if m:
        return "executar #%s · sessão %s" % (m.group(1), m.group(2))
    m = RE_OUTRA.match(stem)
    if m:
        return "%s #%s" % (m.group(1), m.group(2))
    return stem


def formatar(ev, estado):
    """Lista de (tipo, texto). O cabecalho da sessao sai uma vez, no primeiro evento."""
    saida = []
    t, sub = ev.get("type"), ev.get("subtype")
    if not estado["cabecalho"]:
        estado["cabecalho"] = True
        sid = ev.get("session_id") if t == "system" and sub == "init" else None
        saida.append(("cab", "══ %s%s ══" % (estado["desc"], " · id %s" % sid if sid else "")))
    if t == "system":
        if sub == "compact_boundary":
            saida.append(("aux", "⟳ compactação"))
        elif sub and "denied" in sub:
            saida.append(("neg", "✗ recusado: %s" % curto(json.dumps(ev, ensure_ascii=False), 150)))
    elif t == "permission_denied":
        saida.append(("neg", "✗ recusado: %s" % curto(json.dumps(ev, ensure_ascii=False), 150)))
    elif t == "assistant":
        for c in (ev.get("message") or {}).get("content") or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                saida.append(("tool", ("▸ %s %s" % (c.get("name", "?"), resumo_input(c.get("input")))).rstrip()))
            elif c.get("type") == "text" and (c.get("text") or "").strip():
                saida.append(("txt", "· " + curto(c["text"], 200)))
    elif t == "rate_limit_event":
        info = ev.get("rate_limit_info", ev)
        if info.get("status") == "rejected":
            saida.append(("aux", "⏳ limite de uso atingido (reset %s)" % info.get("resetsAt")))
    elif t == "result":
        for d in (ev.get("permission_denials") or [])[:10]:
            saida.append(("neg", "✗ recusado: %s %s" % (d.get("tool_name", "?"), resumo_input(d.get("tool_input")))))
        m = RE_STATUS.findall(ev.get("result") or "")
        saida.append(("fim", "■ fim: %s · NOITE_STATUS %s · custo $%s · %s turnos" % (
            ev.get("subtype"), m[-1] if m else "ausente", ev.get("total_cost_usd", "?"), ev.get("num_turns", "?"))))
        if ev.get("session_id"):
            saida.append(("txt", "  claude --resume %s" % ev["session_id"]))
    return saida


class Ver:
    def __init__(self, repo):
        self.repo = repo
        self.logs_dir = os.path.join(repo, ".noite", "logs")
        self.lock = os.path.join(repo, ".noite", "lock")
        self.md = os.path.join(repo, "docs", "noite.md")
        self.poll = float(os.environ.get("NOITE_VER_POLL") or 1)
        self.ocioso = float(os.environ.get("NOITE_VER_OCIOSO") or 10)
        self.tty = sys.stdout.isatty()

    def imprimir(self, tipo, texto, hora=True):
        h = time.strftime("%H:%M") + " " if hora else ""
        if self.tty:
            h = COR["hora"] + h + "\033[0m" if h else h
            texto = COR.get(tipo if tipo != "txt" else "", "") + texto + ("\033[0m" if tipo in COR else "")
        print(h + texto, flush=True)

    def mais_novo(self):
        # spec 003 R-11: os logs ficam em .noite/noites/<id>/logs; a pasta antiga .noite/logs ainda vale
        pastas = [self.logs_dir] + glob.glob(os.path.join(self.repo, ".noite", "noites", "*", "logs"))
        fs = [f for d in pastas for f in glob.glob(os.path.join(d, "*.jsonl"))
              if not os.path.basename(f).startswith("verificar-")]
        if not fs:
            return None
        return max(fs, key=lambda f: (os.stat(f).st_mtime, f))

    def ler_novo(self, f):
        try:
            with open(f, "rb") as fh:
                fh.seek(self.offset)
                dados = fh.read()
        except OSError:
            return []
        self.offset += len(dados)
        self.buf += dados
        *completas, self.buf = self.buf.split(b"\n")
        return completas

    def processar(self, linhas, backlog):
        itens = []
        for bruta in linhas:
            try:
                ev = json.loads(bruta.decode("utf-8", "replace"))
            except ValueError:
                continue
            if isinstance(ev, dict):
                itens += formatar(ev, self.estado)
        if backlog:
            cab = [i for i in itens if i[0] == "cab"]
            resto = [i for i in itens if i[0] != "cab"][-ULTIMAS:]
            itens = cab + resto
        for tipo, texto in itens:
            self.imprimir(tipo, texto, hora=tipo != "cab")

    def resumo(self):
        try:
            texto = open(self.md, encoding="utf-8").read()
        except OSError:
            self.imprimir("aux", "A noite terminou (sem docs/noite.md).", hora=False)
            return
        topo = texto.split("## Detalhe por tarefa")[0].rstrip()
        self.imprimir("cab", "── resumo da noite ──", hora=False)
        print(topo, flush=True)

    def rodar(self):
        if not os.path.exists(self.lock) and self.mais_novo() is None:
            print("Nenhuma noite em andamento neste repositório (sem .noite/lock nem logs).", flush=True)
            return 0
        atual, primeiro, avisou = None, True, False
        crescimento = time.time()
        while True:
            if atual is not None:
                novas = self.ler_novo(atual)
                if novas:
                    crescimento = time.time()
                    self.processar(novas, False)
            novo = self.mais_novo()
            if novo is not None and novo != atual:
                if atual is not None:
                    novas = self.ler_novo(atual)
                    self.processar(novas, False)
                    print("", flush=True)
                atual, self.offset, self.buf = novo, 0, b""
                self.estado = {"cabecalho": False, "desc": descrever(novo)}
                self.processar(self.ler_novo(atual), primeiro)
                primeiro = False
                crescimento = time.time()
            elif novo is None and not avisou:
                self.imprimir("aux", "Aguardando a primeira sessão da noite...", hora=False)
                avisou = True
            if not os.path.exists(self.lock) and time.time() - crescimento >= self.ocioso:
                self.resumo()
                return 0
            time.sleep(self.poll)


def main(argv):
    alvo = os.path.realpath(argv[1] if len(argv) > 1 else os.getcwd())
    try:
        r = subprocess.run(["git", "-C", alvo, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        repo = r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else alvo
    except OSError:
        repo = alvo
    try:
        return Ver(os.path.realpath(repo)).rodar()
    except (KeyboardInterrupt, BrokenPipeError):
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
