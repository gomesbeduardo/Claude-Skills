#!/usr/bin/env python3
"""Orquestrador do modo noite. Python 3.10, so biblioteca padrao.

Uso: python3 -I noite.py <repo>          roda a noite
     python3 -I noite.py --preflight <repo>   travas do lancador (sem alterar nada)
"""
import datetime
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import unicodedata
import uuid

AQUI = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(AQUI, "noite-settings.json")
CLAUDE_MIN = (2, 1, 319)
STATUS_FILA = {"pendente", "feita", "bloqueada", "desistida"}
RISCOS = {"alto", "comum"}
SEIS_HORAS = 6 * 3600
EXCLUDES = ["docs/noite.md", "docs/noite-fila.json", ".noite/"]
TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"

RE_PEND = re.compile(r"^###\s+P(\d+)\s+·\s+#(\d+)\s+·\s*(.*?)\s*$")
RE_TITULO = re.compile(r"^#{2,3}\s")
RE_ID = re.compile(r"<!--\s*noite-id:\s*(\S+)\s*-->")
RE_STATUS = re.compile(r"NOITE_STATUS:\s*(pronto|continuar|bloqueada)")
RE_RESUMO = re.compile(r"NOITE_RESUMO:\s*(.*)")
RE_PR = re.compile(r"NOITE_PR:\s*#?(\d+)")


# ---------------------------------------------------------------- utilidades
def ler(path, padrao=""):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return padrao


def gravar(path, texto):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp.%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto)
    os.replace(tmp, path)


def slug(titulo):
    t = unicodedata.normalize("NFKD", titulo or "").encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
    return t[:40].strip("-")


def cfg(fila, chave):
    padrao = {"teto_noite_horas": 9, "teto_sessao_min": 90, "teto_turnos": 150, "tentativas_max": 3}
    return fila.get(chave, padrao[chave])


def parse_pendencias(texto):
    """Lista de dicts n, issue, titulo, pergunta, resposta (vazia = em aberto)."""
    blocos, atual = [], None
    for linha in texto.splitlines():
        m = RE_PEND.match(linha)
        if m:
            atual = {"n": int(m.group(1)), "issue": int(m.group(2)), "titulo": m.group(3), "linhas": []}
            blocos.append(atual)
        elif RE_TITULO.match(linha):
            atual = None
        elif atual is not None:
            atual["linhas"].append(linha)
    for b in blocos:
        linhas = b.pop("linhas")
        b["pergunta"] = next((l.split(":", 1)[1].strip() for l in linhas if l.startswith("Pergunta:")), "")
        resp = ""
        for i, l in enumerate(linhas):
            if l.startswith("Resposta:"):
                resp = "\n".join([l.split(":", 1)[1]] + linhas[i + 1:]).strip()
                break
        b["resposta"] = resp
    return blocos


def validar_fila(fila):
    erros = []
    for k in ("projeto", "base", "tarefas"):
        if not fila.get(k):
            erros.append("fila: falta o campo '%s'" % k)
    if not isinstance(fila.get("tarefas"), list):
        return erros + ["fila: 'tarefas' deve ser uma lista"]
    for i, t in enumerate(fila["tarefas"]):
        nome = "tarefa #%s" % t.get("issue", "posição %d" % i)
        for k in ("issue", "verificar", "status", "risco"):
            if t.get(k) in (None, ""):
                erros.append("%s: falta '%s'" % (nome, k))
        if t.get("status") and t["status"] not in STATUS_FILA:
            erros.append("%s: status inválido '%s'" % (nome, t["status"]))
        if t.get("risco") and t["risco"] not in RISCOS:
            erros.append("%s: risco inválido '%s'" % (nome, t["risco"]))
    return erros


def carregar_fila(path):
    return json.loads(ler(path))


def pid_vivo(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except (PermissionError, ValueError, TypeError):
        return True


def unidade_ativa(unidade):
    try:
        r = subprocess.run(["systemctl", "--user", "is-active", unidade],
                           capture_output=True, text=True, timeout=15)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def versao_claude():
    r = subprocess.run(["claude", "--version"], capture_output=True, text=True, timeout=30)
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", r.stdout)
    return tuple(int(x) for x in m.groups()) if m else None


def err(*a):
    print(*a, file=sys.stderr)


# ----------------------------------------------------------------- preflight
def preflight(repo):
    md = ler(os.path.join(repo, "docs", "noite.md"))
    abertas = [p for p in parse_pendencias(md) if not p["resposta"]]
    if abertas:
        err("Há pendências da noite anterior sem resposta:")
        for p in abertas:
            err("  P%d · #%d · %s — %s" % (p["n"], p["issue"], p["titulo"], p["pergunta"]))
        err("responda no docs/noite.md e rode de novo")
        return 2
    lock_path = os.path.join(repo, ".noite", "lock")
    if os.path.exists(lock_path):
        try:
            lock = json.loads(ler(lock_path))
        except ValueError:
            lock = {}
        unidade = lock.get("unidade", "")
        if pid_vivo(lock.get("pid")) or (unidade and unidade_ativa(unidade)):
            err("Já há uma noite em curso: noite_id %s, unidade %s, pid %s, início %s." % (
                lock.get("noite_id"), unidade, lock.get("pid"), lock.get("inicio")))
            err("Acompanhe com: journalctl --user -u %s -f" % unidade)
            return 3
        err("Lock antigo de %s (processo morto); seguindo." % lock.get("noite_id"))
    try:
        fila = carregar_fila(os.path.join(repo, "docs", "noite-fila.json"))
    except (ValueError, OSError) as e:
        err("fila ilegível (docs/noite-fila.json): %s" % e)
        return 4
    erros = validar_fila(fila)
    if erros:
        for e in erros:
            err(e)
        return 4
    try:
        v = versao_claude()
    except (OSError, subprocess.SubprocessError):
        err("o comando 'claude' não foi encontrado")
        return 5
    if v is None or v < CLAUDE_MIN:
        err("claude %s é antigo; preciso de pelo menos 2.1.319" % (".".join(map(str, v)) if v else "?"))
        return 5
    # tudo passou: agora pode mexer no exclude
    comum = subprocess.run(["git", "-C", repo, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                           capture_output=True, text=True, check=True).stdout.strip()
    excl = os.path.join(comum, "info", "exclude")
    atual = ler(excl)
    faltam = [l for l in EXCLUDES if l not in atual.splitlines()]
    if faltam:
        os.makedirs(os.path.dirname(excl), exist_ok=True)
        with open(excl, "a", encoding="utf-8") as f:
            if atual and not atual.endswith("\n"):
                f.write("\n")
            f.write("\n".join(faltam) + "\n")
    print(fila["projeto"])
    print(int(cfg(fila, "teto_noite_horas") * 3600) + 1800)
    return 0


# ----------------------------------------------------------------- log
def parse_log(path):
    res = {"result": None, "rate": [], "ev": None}
    for linha in ler(path).splitlines():
        try:
            ev = json.loads(linha)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        if ev.get("type") == "result":
            res["ev"] = ev
        elif ev.get("type") == "rate_limit_event":
            res["rate"].append(ev)
    ev = res["ev"]
    if ev:
        res["result"] = ev.get("result") or ""
        res["is_error"] = bool(ev.get("is_error")) or str(ev.get("subtype", "success")).startswith("error")
        res["subtype"] = ev.get("subtype", "success")
        res["denials"] = len(ev.get("permission_denials") or [])
        m = RE_STATUS.findall(res["result"])
        res["status"] = m[-1] if m else None
        r = RE_RESUMO.findall(res["result"])
        res["resumo"] = r[-1].strip() if r else ""
    else:
        res.update(is_error=True, subtype="sem-resultado", denials=0, status=None, resumo="")
    return res


def limite_semanal(res, agora=None):
    agora = agora or time.time()
    if res.get("ev") and res["is_error"] and "weekly limit" in (res["result"] or "").lower():
        return "limite semanal atingido"
    for ev in res["rate"]:
        info = ev.get("rate_limit_info", ev)
        if info.get("status") == "rejected" and isinstance(info.get("resetsAt"), (int, float)):
            r = info["resetsAt"]
            if r > 1e12:
                r = r / 1000.0
            if r - agora > SEIS_HORAS:
                return "limite semanal atingido (reset em %s)" % datetime.datetime.fromtimestamp(r).strftime("%d/%m %H:%M")
    return None


# ----------------------------------------------------------------- noite
class Noite:
    def __init__(self, repo):
        self.repo = os.path.realpath(repo)
        self.fila_path = os.path.join(self.repo, "docs", "noite-fila.json")
        self.md_path = os.path.join(self.repo, "docs", "noite.md")
        self.dir = os.path.join(self.repo, ".noite")
        self.fila = carregar_fila(self.fila_path)
        self.projeto = self.fila.get("projeto") or os.path.basename(self.repo)
        self.wt = os.path.join(os.path.dirname(self.repo), self.projeto + "-noite")
        self.unidade = os.environ.get("NOITE_UNIDADE") or "claude-noite-" + self.projeto
        self.filhos = []
        self.parou = None
        self.provas = {}
        self.cb = {}
        self.noite_id = None
        self.inicio_epoch = time.time()
        self.aut = self.fila.get("autorizacoes") or {}

    # ---- util
    def git(self, *args, cwd=None, check=True):
        r = subprocess.run(["git", *args], cwd=cwd or self.wt, capture_output=True, text=True)
        if check and r.returncode != 0:
            raise RuntimeError("git %s falhou: %s" % (" ".join(args), r.stderr.strip()))
        return r

    def salvar(self):
        gravar(self.fila_path, json.dumps(self.fila, indent=2, ensure_ascii=False) + "\n")

    def tarefa(self, issue):
        return next((t for t in self.fila["tarefas"] if t["issue"] == issue), None)

    def elapsed(self):
        return time.time() - self.inicio_epoch

    def estourou(self):
        if self.elapsed() >= cfg(self.fila, "teto_noite_horas") * 3600:
            self.parou = "teto da noite (%s h) estourado" % cfg(self.fila, "teto_noite_horas")
            return True
        return False

    def anotar(self, texto):
        md = ler(self.md_path)
        gravar(self.md_path, md.rstrip("\n") + "\n\n" + texto.rstrip("\n") + "\n")

    # ---- pendencias
    def inserir_pendencia(self, issue, titulo, pergunta, exemplo, recomendacao, parado):
        md = ler(self.md_path)
        n = max([p["n"] for p in parse_pendencias(md)] + [0]) + 1
        bloco = ("### P%d · #%d · %s\nPergunta: %s\nExemplo: %s\nRecomendação: %s\nParado: %s\nResposta:\n\n"
                 % (n, issue, titulo, pergunta, exemplo, recomendacao, parado))
        marca = "## Detalhe por tarefa"
        if marca in md:
            md = md.replace(marca, bloco + marca, 1)
        else:
            md = md.rstrip("\n") + "\n\n" + bloco
        gravar(self.md_path, md)

    def desistir(self, t, motivo, exemplo=""):
        t["status"] = "desistida"
        self.salvar()
        self.inserir_pendencia(
            t["issue"], t.get("titulo", ""),
            "Desisti da tarefa depois de %d tentativa(s): %s. Como seguir? Responda 'tentar de novo', "
            "'tirar da fila' ou dê uma orientação." % (t["tentativas"], motivo),
            exemplo or motivo, "tentar de novo se foi falha passageira; 'tirar da fila' se a tarefa está mal definida",
            "a tarefa #%d" % t["issue"])

    def garantir_pendencia_bloqueada(self, t, log_path, resumo):
        if any(p["issue"] == t["issue"] for p in parse_pendencias(ler(self.md_path))):
            return
        ultimas = [l[:200] for l in ler(log_path).splitlines()[-20:]]
        self.inserir_pendencia(
            t["issue"], t.get("titulo", ""),
            "A sessão terminou bloqueada sem registrar a pergunta: %s" % (resumo or "(sem resumo)"),
            "Fim do log:\n```\n%s\n```" % "\n".join(ultimas),
            "ver o log em .noite/logs e orientar", "a tarefa #%d" % t["issue"])

    # ---- retomada e cabecalho
    def retomada(self):
        texto = ler(self.md_path)
        if not texto:
            return
        for p in parse_pendencias(texto):
            t = self.tarefa(p["issue"])
            if not t:
                continue
            resp = p["resposta"]
            norm = re.sub(r"[\s.,;!\"']+$|^[\s\"']+", "", resp.lower())
            if norm == "tirar da fila":
                self.fila["tarefas"].remove(t)
                continue
            t.setdefault("respostas", []).append(
                {"pendencia": "P%d" % p["n"], "pergunta": p["pergunta"], "resposta": resp})
            if t["status"] in ("bloqueada", "desistida"):
                if t["status"] == "desistida":
                    t["tentativas"] = 0
                t["status"] = "pendente"
            if norm == "tentar de novo":
                t["tentativas"] = 0
        self.salvar()

    def cabecalho(self, fim=None):
        ini = datetime.datetime.fromtimestamp(self.inicio_epoch)
        if fim is None:
            situacao = "em andamento."
        else:
            situacao = "fim %s. Parou por: %s." % (fim.strftime("%H:%M"), self.parou)
        linhas = ["# Noite de %s" % ini.strftime("%d/%m/%Y"), "<!-- noite-id: %s -->" % self.noite_id, "",
                  "Início %s, %s" % (ini.strftime("%H:%M"), situacao), "", "## Resumo",
                  "| Issue | Status | Branch | PR | Prova |", "|---|---|---|---|---|"]
        for t in self.fila["tarefas"]:
            pr = "#%s" % t["pr"] if t.get("pr") else ""
            linhas.append("| #%s | %s | %s | %s | %s |" % (
                t["issue"], t["status"], t.get("branch") or "", pr, self.provas.get(t["issue"], "")))
        return "\n".join(linhas) + "\n\n"

    def escrever_cabecalho(self, fim=None):
        md = ler(self.md_path)
        i = md.find("## Pendências")
        resto = md[i:] if i >= 0 else "## Pendências (responda no campo Resposta)\n\n"
        if "## Detalhe por tarefa" not in resto:
            resto = resto.rstrip("\n") + "\n\n## Detalhe por tarefa\n"
        gravar(self.md_path, self.cabecalho(fim) + resto)

    # ---- git
    def snapshot(self):
        head = self.git("rev-parse", "HEAD").stdout.strip()
        return head, self.git("status", "--porcelain").stdout

    def wip(self, issue, n):
        if self.git("status", "--porcelain").stdout.strip():
            self.git("add", "-A")
            self.git("commit", "-q", "--no-verify", "-m",
                     "wip(noite): sessão %s da #%s\n\n%s" % (n, issue, TRAILER))

    def preparar_worktree(self):
        self.git("fetch", "origin", cwd=self.repo)
        self.git("worktree", "prune", cwd=self.repo)
        lista = self.git("worktree", "list", "--porcelain", cwd=self.repo).stdout
        if ("worktree " + self.wt) not in lista.splitlines():
            if os.path.exists(self.wt):
                raise RuntimeError("%s existe mas não é uma worktree deste repo" % self.wt)
            self.git("worktree", "add", "--detach", self.wt, "origin/" + self.fila["base"], cwd=self.repo)

    def checkout(self, branch, base_ref):
        self.wip("?", "troca")
        if self.git("rev-parse", "--verify", "-q", "refs/heads/" + branch, check=False).returncode == 0:
            self.git("checkout", "-q", branch)
        else:
            self.git("checkout", "-q", "--no-track", "-b", branch, base_ref)

    # ---- sessao do claude
    def env_sessao(self, issue, tipo):
        e = dict(os.environ)
        e.update({
            "CLAUDE_NOITE": "1", "NOITE_SESSAO": tipo, "NOITE_REPO": self.repo, "NOITE_DIR": self.dir,
            "NOITE_MD": self.md_path, "NOITE_FILA": self.fila_path, "NOITE_ISSUE": str(issue),
            "NOITE_WORKTREE": self.wt, "NOITE_HANDOFF": os.path.join(self.dir, "handoff-%s.md" % issue),
            "CLAUDE_CODE_RETRY_WATCHDOG": "1",
            "CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "21600000",
            "BASH_DEFAULT_TIMEOUT_MS": "1800000", "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "1800000",
        })
        return e

    def correr(self, argv, env, saida, erro=None, timeout=None):
        with open(saida, "w") as so:
            se = open(erro, "w") if erro else subprocess.DEVNULL
            try:
                p = subprocess.Popen(argv, cwd=self.wt, env=env, stdin=subprocess.DEVNULL,
                                     stdout=so, stderr=se, start_new_session=True)
                self.filhos.append(p)
                try:
                    return p.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    self.matar(p)
                    return 124
            finally:
                if erro:
                    se.close()

    def matar(self, p):
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
                p.wait(timeout=10)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def sessao(self, prompt, issue, base_log, tipo):
        logs = os.path.join(self.dir, "logs")
        os.makedirs(logs, exist_ok=True)
        log = os.path.join(logs, base_log + ".jsonl")
        argv = ["timeout", "%dm" % cfg(self.fila, "teto_sessao_min"), "claude", "-p", prompt,
                "--session-id", str(uuid.uuid4()), "-n", "noite-%s" % issue,
                "--permission-mode", "auto", "--permission-prompts", "none", "--settings", SETTINGS]
        if self.aut.get("advisor_fable"):
            argv += ["--advisor", "fable"]
        argv += ["--output-format", "stream-json", "--verbose", "--max-turns", str(cfg(self.fila, "teto_turnos"))]
        rc = self.correr(argv, self.env_sessao(issue, tipo), log, log[:-6] + ".err")
        res = parse_log(log)
        res["rc"] = rc
        res["log"] = log
        if rc == 124:
            res["is_error"] = True
        return res

    def numero_sessao(self, issue):
        logs = os.path.join(self.dir, "logs")
        pref = "%s-" % issue
        n = [f for f in (os.listdir(logs) if os.path.isdir(logs) else []) if f.startswith(pref) and f.endswith(".jsonl")]
        return len(n) + 1

    def checar_parada(self, res, issue):
        motivo = limite_semanal(res)
        if motivo:
            self.parou = motivo
        elif res["denials"] >= 20:
            self.parou = "%d recusas de permissão numa sessão (tarefa #%s)" % (res["denials"], issue)
        return self.parou is not None

    # ---- tarefas
    def proxima(self):
        for t in self.fila["tarefas"]:
            if t["status"] != "pendente":
                continue
            deps = [self.tarefa(d) for d in t.get("depende_de") or []]
            if all(d and d["status"] == "feita" for d in deps):
                return t
        return None

    def processar(self, t):
        issue = t["issue"]
        branch = t.get("branch") or "noite/%s-%s" % (issue, slug(t.get("titulo", "")))
        base_ref = "origin/" + self.fila["base"]
        for d in t.get("depende_de") or []:
            dep = self.tarefa(d)
            if dep and dep.get("feita_em") == self.noite_id and dep.get("branch"):
                base_ref = dep["branch"]
                self.anotar("A tarefa #%s parte da branch %s (dependência #%s feita nesta noite)." % (
                    issue, base_ref, d))
                break
        t["branch"] = branch
        self.salvar()
        self.checkout(branch, base_ref)
        while t["status"] == "pendente" and not self.parou:
            if self.estourou():
                break
            n = self.numero_sessao(issue)
            antes = self.snapshot()
            res = self.sessao("/modo-noite executar #%s" % issue, issue, "%s-%s" % (issue, n), "executar")
            mudou = antes != self.snapshot()
            self.wip(issue, n)
            if self.checar_parada(res, issue):
                break
            self.tratar(t, res, mudou, n)
        if t["status"] == "feita" and not self.parou:
            self.publicar(t)

    def falha(self, t, sig, motivo):
        cb = self.cb[t["issue"]]
        t["tentativas"] += 1
        cb["sig"][sig] = cb["sig"].get(sig, 0) + 1
        self.salvar()
        if t["tentativas"] >= cfg(self.fila, "tentativas_max"):
            self.desistir(t, motivo, sig)
        elif cb["sig"][sig] >= 5:
            self.desistir(t, "o mesmo erro 5 vezes (%s)" % motivo, sig)

    def tratar(self, t, res, mudou, n):
        issue = t["issue"]
        cb = self.cb.setdefault(issue, {"sem": 0, "sig": {}})
        if res["is_error"] or res["rc"] == 124 or res["status"] is None:
            if res["rc"] == 124:
                sig, motivo = "timeout", "a sessão estourou o tempo"
            elif res["is_error"]:
                sig = "%s:%s" % (res["subtype"], (res["result"] or "")[:120])
                motivo = "sessão com erro (%s)" % res["subtype"]
            else:
                sig, motivo = "sem-status", "a sessão terminou sem o bloco NOITE_STATUS"
            self.falha(t, sig, motivo)
        elif res["status"] == "bloqueada":
            t["status"] = "bloqueada"
            self.salvar()
            self.garantir_pendencia_bloqueada(t, res["log"], res["resumo"])
            return
        elif res["status"] == "pronto":
            ok, sig = self.verificar(t, n)
            if ok:
                t["status"] = "feita"
                t["feita_em"] = self.noite_id
                self.provas[issue] = "`%s`: ok" % t["verificar"]
                self.salvar()
                return
            self.falha(t, sig, "o verificar falhou (%s)" % sig)
        if t["status"] != "pendente":
            return
        cb["sem"] = 0 if mudou else cb["sem"] + 1
        if cb["sem"] >= 3:
            self.desistir(t, "3 sessões seguidas sem mudar nenhum arquivo")

    def verificar(self, t, n):
        log = os.path.join(self.dir, "logs", "verificar-%s-%s.log" % (t["issue"], n))
        env = self.env_sessao(t["issue"], "executar")
        with open(log, "w") as f:
            p = subprocess.Popen(t["verificar"], shell=True, cwd=self.wt, env=env, stdin=subprocess.DEVNULL,
                                 stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
            self.filhos.append(p)
            try:
                rc = p.wait(timeout=cfg(self.fila, "teto_sessao_min") * 60)
            except subprocess.TimeoutExpired:
                self.matar(p)
                rc = 124
        if rc == 0:
            return True, ""
        linhas = [l for l in ler(log).splitlines() if l.strip()]
        return False, "verificar: " + (linhas[-1][:120] if linhas else "exit %s" % rc)

    # ---- publicacao
    def publicar(self, t):
        issue, branch = t["issue"], t["branch"]
        if self.aut.get("push_branch") and self.aut.get("abrir_pr"):
            rev = self.sessao("/pr-reviewer %s" % branch, issue, "revisao-%s" % issue, "revisao")
            self.wip(issue, "rev")
            if self.checar_parada(rev, issue):
                return
            if rev["is_error"] or rev["rc"] != 0:
                self.anotar("A revisão (/pr-reviewer) da #%s falhou; o PR não foi aberto." % issue)
                return
            pub = self.sessao("/modo-noite publicar #%s" % issue, issue, "publicar-%s" % issue, "publicar")
            self.wip(issue, "pub")
            if self.checar_parada(pub, issue):
                return
            if pub["is_error"] or pub["rc"] != 0:
                self.anotar("A sessão de publicar da #%s falhou; confira o log." % issue)
                return
            m = RE_PR.findall(pub["result"] or "")
            if m:
                t["pr"] = int(m[-1])
                self.salvar()
        elif self.aut.get("push_branch"):
            r = self.git("push", "-u", "origin", branch, check=False)
            if r.returncode != 0:
                self.anotar("O push da branch %s falhou: %s" % (branch, r.stderr.strip()[-300:]))

    # ---- ciclo
    def executar(self):
        self.preparar_worktree()
        while not self.parou:
            if self.estourou():
                break
            t = self.proxima()
            if not t:
                restam = [x for x in self.fila["tarefas"] if x["status"] == "pendente"]
                self.parou = "fila concluída" + (
                    " (restam tarefas pendentes sem dependências prontas)" if restam else "")
                break
            self.processar(t)

    def finalizar(self, concluida):
        for p in self.filhos:
            self.matar(p)
        try:
            self.escrever_cabecalho(datetime.datetime.now())
            if concluida:
                self.fila["noite_atual"] = None
                self.salvar()
        finally:
            try:
                os.remove(os.path.join(self.dir, "lock"))
            except FileNotFoundError:
                pass
        feitas = sum(1 for t in self.fila["tarefas"] if t["status"] == "feita")
        abertas = len([p for p in parse_pendencias(ler(self.md_path)) if not p["resposta"]])
        self.notificar("%d feita(s), %d pendência(s). Parou por: %s" % (feitas, abertas, self.parou))

    def notificar(self, msg):
        try:
            ns = shutil.which("notify-send")
            gd = shutil.which("gdbus")
            if ns:
                subprocess.run([ns, "Modo noite", msg], timeout=15, capture_output=True)
            elif gd:
                subprocess.run([gd, "call", "--session", "--dest", "org.freedesktop.Notifications",
                                "--object-path", "/org/freedesktop/Notifications",
                                "--method", "org.freedesktop.Notifications.Notify",
                                "modo-noite", "0", "", "Modo noite", msg, "[]", "{}", "5000"],
                               timeout=15, capture_output=True)
            else:
                print("notificação indisponível: " + msg)
        except (OSError, subprocess.SubprocessError):
            print("notificação falhou: " + msg)

    def rodar(self):
        erros = validar_fila(self.fila)
        if erros:
            for e in erros:
                err(e)
            return 4
        md = ler(self.md_path)
        m = RE_ID.search(md)
        md_id = m.group(1) if m else None
        mesma = bool(self.fila.get("noite_atual")) and md_id == self.fila["noite_atual"]
        if not mesma:
            abertas = [p for p in parse_pendencias(md) if not p["resposta"]]
            if abertas:
                err("Pendências sem resposta; nada foi rodado:")
                for p in abertas:
                    err("  P%d · #%d · %s" % (p["n"], p["issue"], p["titulo"]))
                return 2
            self.noite_id = datetime.datetime.now().strftime("%Y%m%d-%H%M")
        else:
            self.noite_id = md_id
        os.makedirs(os.path.join(self.dir, "logs"), exist_ok=True)
        marca = os.path.join(self.dir, "noite-inicio.json")
        try:
            ini = json.loads(ler(marca))
        except ValueError:
            ini = {}
        if mesma and ini.get("noite_id") == self.noite_id:
            self.inicio_epoch = ini["epoch"]
        else:
            gravar(marca, json.dumps({"noite_id": self.noite_id, "epoch": self.inicio_epoch}))
        gravar(os.path.join(self.dir, "lock"), json.dumps({
            "pid": os.getpid(), "unidade": self.unidade, "noite_id": self.noite_id,
            "inicio": datetime.datetime.fromtimestamp(self.inicio_epoch).isoformat(timespec="seconds")}))
        falha = None
        try:
            if not mesma:
                self.retomada()
                if os.path.exists(self.md_path):
                    os.remove(self.md_path)
                gravar(self.md_path, "## Pendências (responda no campo Resposta)\n\n## Detalhe por tarefa\n")
                self.escrever_cabecalho()
                self.fila["noite_atual"] = self.noite_id
                self.salvar()
            self.executar()
        except Exception as e:  # noqa: BLE001 - qualquer falha precisa limpar o lock
            falha = e
            self.parou = "erro inesperado: %r" % (e,)
        finally:
            self.finalizar(falha is None)
        if falha:
            raise falha
        return 0


def main(argv):
    if len(argv) == 3 and argv[1] == "--preflight":
        return preflight(os.path.realpath(argv[2]))
    if len(argv) != 2:
        err("uso: noite.py <repo>")
        return 64
    return Noite(argv[1]).rodar()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
