#!/usr/bin/env python3
"""Orquestrador do modo noite. Python 3.10, so biblioteca padrao.

Uso: python3 -I noite.py <repo>          roda a noite
     python3 -I noite.py --preflight <repo>   travas do lancador

Codigos de saida deliberados (o systemd nao reinicia com 2, 4 e 64):
2 = noite.md ilegivel (pendencia sem resposta nao recusa mais a noite: so trava a tarefa); 3 = noite em curso; 4 = fila invalida;
5 = claude ausente ou antigo; 64 = uso errado.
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
MCP_VAZIO = os.path.join(AQUI, "mcp-vazio.json")
CLAUDE_MIN = (2, 1, 319)
STATUS_FILA = {"pendente", "feita", "bloqueada", "desistida"}
RISCOS = {"alto", "comum"}
SEIS_HORAS = 6 * 3600
EXCLUDES = ["docs/noite.md", "docs/noite-fila.json", ".noite/"]
TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"

RE_PEND = re.compile(r"^###\s+P(\d+)\s+·\s+#(\d+)\s+·\s*(.*?)\s*$")
RE_LOOSE = re.compile(r"^#{2,4}\s*P\d+")
RE_TITULO = re.compile(r"^#{2,3}\s")
RE_CAMPO = re.compile(r"^(Pergunta|Exemplo|Recomenda[cç][aã]o|Parado|Obs|Observa[cç][aã]o):")
RE_RESP = re.compile(r"^\*{0,2}Resposta\*{0,2}:\*{0,2}")
RE_HTML = re.compile(r"<!--.*?-->", re.S)
RE_ID = re.compile(r"<!--\s*noite-id:\s*(\S+)\s*-->")
RE_STATUS = re.compile(r"NOITE_STATUS:\s*(pronto|continuar|bloqueada)")
RE_RESUMO = re.compile(r"NOITE_RESUMO:\s*(.*)")
RE_VEREDITO = re.compile(r"PR reviewer \((Opus|Fable)\)[^\n]*\*\*aprovado(?: com ajustes)?\*\*", re.I)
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


def nome_unidade(projeto):
    return "claude-noite-" + re.sub(r"[^A-Za-z0-9_-]", "-", projeto or "projeto")


def cfg(fila, chave):
    padrao = {"teto_noite_horas": 9, "teto_sessao_min": 90, "teto_turnos": 150, "tentativas_max": 3,
              "teto_sessoes_tarefa": 4, "teto_usd_sessao": 10}
    return fila.get(chave, padrao[chave])


def analisar_md(texto):
    """Devolve (pendencias, problemas). Falha fechado: formato duvidoso vira problema."""
    limpo = RE_HTML.sub(lambda m: "\n" * m.group(0).count("\n"), texto)
    blocos, problemas, atual = [], [], None
    for i, linha in enumerate(limpo.splitlines(), 1):
        m = RE_PEND.match(linha)
        if m:
            atual = {"n": int(m.group(1)), "issue": int(m.group(2)), "titulo": m.group(3), "linhas": []}
            blocos.append(atual)
        elif RE_LOOSE.match(linha):
            problemas.append("linha %d: cabeçalho de pendência fora do formato "
                             "'### P<n> · #<issue> · <título>': %s" % (i, linha.strip()))
            atual = None
        elif RE_TITULO.match(linha):
            atual = None
        elif RE_RESP.match(linha) and atual is None:
            problemas.append("linha %d: 'Resposta:' fora de uma pendência no formato válido" % i)
        elif atual is not None:
            atual["linhas"].append(linha)
    for b in blocos:
        linhas = b.pop("linhas")
        b["pergunta"] = next((l.split(":", 1)[1].strip() for l in linhas if l.startswith("Pergunta:")), "")
        resp = []
        for i, l in enumerate(linhas):
            m = RE_RESP.match(l)
            if m:
                resp = [l[m.end():]]
                for outra in linhas[i + 1:]:
                    if RE_CAMPO.match(outra) or outra.strip() == "---":
                        break
                    resp.append(outra)
                break
        b["resposta"] = "\n".join(resp).strip(" \t\r\n*")
    return blocos, problemas


def parse_pendencias(texto):
    return analisar_md(texto)[0]


MARCA_HERDADA = "<!-- da noite anterior -->"
ARQUIVO_FILA = "fila-arquivo.json"
# spec 003 R-11: o que a limpeza nunca apaga, mesmo velho. Raiz da .noite/: qualquer .json ou .env*
# também é protegido, salvo as exceções explícitas da lista de apagáveis (noite-fila-antes-*).
PROTEGIDOS = {"google-oauth.json", "pnpm-store", "cache", "xdg-cache", "lock", "noite-inicio.json", ARQUIVO_FILA}
RE_HANDOFF = re.compile(r"^(?:handoff|resumo)-(\d+)\.md$")  # spec 004 R-06: o resumo some junto com o handoff
ARGS_PROIBIDOS = {"--model", "--effort", "--advisor"}
ARGS_PROIBIDOS_2 = {"--settings", "--agents", "--fallback-model"}
MANTER_SKILLS = {"modo-noite", "time-de-agentes", "review-pr", "pr-reviewer", "forja", "tdd", "stop-slop",
                 "write-spec"}
RE_RELATORIO = re.compile(r"^noite-.+\.md$")
IDADE_MAX_DIAS = 14
NOITES_GUARDADAS = 3


def blocos_pendencia(texto):
    """n -> trecho cru de cada bloco `### P<n> · #<issue> · <título>`, do cabeçalho até o próximo título."""
    blocos, atual = {}, None
    for linha in texto.splitlines():
        m = RE_PEND.match(linha)
        if m:
            atual = blocos[int(m.group(1))] = [linha]
        elif RE_TITULO.match(linha) or RE_LOOSE.match(linha):
            atual = None
        elif atual is not None:
            atual.append(linha)
    return {n: "\n".join(ls).rstrip("\n") for n, ls in blocos.items()}


def carregar_arquivadas(repo):
    """Números das tarefas que saíram da fila por já estarem mergeadas (.noite/fila-arquivo.json)."""
    try:
        lista = json.loads(ler(os.path.join(repo, ".noite", ARQUIVO_FILA)) or "[]")
    except ValueError:
        return set()
    return {t["issue"] for t in lista if isinstance(t, dict) and isinstance(t.get("issue"), int)} \
        if isinstance(lista, list) else set()


SUFIXO_REVISOR_OPUS = (" (revisor no Opus com esforço médio em qualquer risco: pedido do Gomes de 20/11/2026 para poupar a cota "
                       "semanal do Fable; use o code-reviewer com model: opus, com effort: medium)")


def listar_skills(raiz):
    try:
        return sorted(n for n in os.listdir(raiz) if os.path.isfile(os.path.join(raiz, n, "SKILL.md")))
    except OSError:
        return []


def plugins_instalados(instalados):
    """Spec 004 R-05: chaves `plugin@marketplace` do installed_plugins.json."""
    try:
        return sorted((json.loads(ler(instalados) or "{}").get("plugins") or {}))
    except (ValueError, AttributeError):
        return []


def gerar_settings(base, raizes_user, raiz_repo, plugins):
    """Spec 004 R-05: settings da noite = noite-settings.json + skillOverrides "off" para toda skill que a
    noite não usa. Ficam ligadas as de MANTER_SKILLS e todas as do projeto."""
    cfg = json.loads(json.dumps(base))
    do_projeto = set(listar_skills(raiz_repo))
    todas = {n for r in raizes_user for n in listar_skills(r)}
    ov = dict(cfg.get("skillOverrides") or {})
    for n in sorted(todas):
        if n not in MANTER_SKILLS and n not in do_projeto:
            ov[n] = "off"
    cfg["skillOverrides"] = ov
    # skillOverrides não alcança skill de plugin (medido em 26/11): plugin se desliga por enabledPlugins
    habilitados = dict(cfg.get("enabledPlugins") or {})
    habilitados.update({p: False for p in plugins})
    cfg["enabledPlugins"] = habilitados
    return cfg

RE_DEP = re.compile(r"^(@[a-z0-9][a-z0-9._~-]*/)?[a-z0-9][a-z0-9._~-]*"
                    r"@\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?$", re.I)
RE_BLOQ = re.compile(r"^\s*#{2,3}\s+Bloqueada por\s*$", re.I)
RE_BLOQ_ITEM = re.compile(r"^\s*[-*]\s*#(\d+)\b")


def bloqueada_por(corpo):
    """Issues citadas em '## Bloqueada por'; None se a issue não tem a seção."""
    achou, refs = False, []
    for linha in (corpo or "").splitlines():
        if not achou:
            achou = bool(RE_BLOQ.match(linha))
        elif re.match(r"^\s*#{1,6}\s", linha):
            break
        elif "~~" not in linha:
            m = RE_BLOQ_ITEM.match(linha)
            if m:
                refs.append(int(m.group(1)))
    return refs if achou else None


def buscar_issues(repo):
    """(dict número -> {state, body}, erro). Falha fechado."""
    try:
        r = subprocess.run(["gh", "issue", "list", "--repo", repo, "--state", "all", "--limit", "500",
                            "--json", "number,state,body"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as e:
        return None, "não consegui consultar as issues (gh): %s" % e
    if r.returncode != 0:
        return None, "não consegui consultar as issues (gh saiu com %d): %s" % (r.returncode, r.stderr.strip())
    try:
        return {int(i["number"]): {"state": str(i.get("state", "")).upper(), "body": i.get("body") or ""}
                for i in json.loads(r.stdout)}, None
    except (ValueError, TypeError, KeyError, AttributeError):
        return None, "resposta do gh sem JSON válido; não consigo conferir a fila"


PUL_INI, PUL_FIM = "<!-- puladas -->", "<!-- /puladas -->"
RE_DIVIDA = re.compile(r"noite-divida:\s*#(\d+)")
PULAR_DIRS = {".git", "node_modules", ".next", "dist"}


def marcas_divida(cwd, ref=None):
    """R-12: lista (arquivo, linha, issue) das marcas `noite-divida: #N`. Sem ref, varre a árvore de
    trabalho (git grep, incluindo arquivo novo ainda não rastreado); com ref, varre aquela branch.
    Se o git grep não servir, anda pelos arquivos pulando .git, node_modules, .next e dist."""
    achados = []
    args = ["git", "grep", "-n", "-I", "-e", "noite-divida:"]
    args += [ref] if ref else ["--untracked"]
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        r = None
    if r is not None and r.returncode in (0, 1):
        for l in r.stdout.splitlines():
            if ref and l.startswith(ref + ":"):
                l = l[len(ref) + 1:]
            partes = l.split(":", 2)
            if len(partes) < 3 or not partes[1].isdigit():
                continue
            m = RE_DIVIDA.search(partes[2])
            if m:
                achados.append((partes[0], int(partes[1]), int(m.group(1))))
        return achados
    if ref:
        return achados
    for raiz, dirs, nomes in os.walk(cwd):
        dirs[:] = [d for d in dirs if d not in PULAR_DIRS]
        for nome in nomes:
            caminho = os.path.join(raiz, nome)
            try:
                with open(caminho, encoding="utf-8") as f:
                    for i, l in enumerate(f, 1):
                        m = RE_DIVIDA.search(l)
                        if m:
                            achados.append((os.path.relpath(caminho, cwd), i, int(m.group(1))))
            except (OSError, UnicodeDecodeError):
                continue
    return achados


def dividas_esquecidas(fila, issues, repo):
    """R-12: marcas que apontam para issue fechada ou inexistente, nas pontas do trem (branches da fila que
    nenhuma branch posterior da fila nem origin/<base> contém) e em origin/<base>. Branch mergeada ou
    absorvida por outra mais adiante não conta: a marca pode ter sido paga na ponta. A árvore de trabalho
    do checkout principal não entra."""
    def git_ok(*args):
        return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True).returncode == 0

    vistas, erros, marcas = set(), [], []
    base = "origin/" + str(fila.get("base"))
    tem_base = git_ok("rev-parse", "--verify", "-q", base)
    if tem_base:
        marcas += marcas_divida(repo, base)
    branches = []
    for t in fila.get("tarefas") or []:
        b = t.get("branch") if isinstance(t, dict) else None
        if isinstance(b, str) and b and git_ok("rev-parse", "--verify", "-q", "refs/heads/" + b):
            branches.append(b)
    for i, b in enumerate(branches):
        if tem_base and git_ok("merge-base", "--is-ancestor", b, base):
            continue
        if any(o != b and git_ok("merge-base", "--is-ancestor", b, o) for o in branches[i + 1:]):
            continue
        marcas += marcas_divida(repo, b)
    for arq, lin, n in marcas:
        if (arq, lin, n) in vistas:
            continue
        vistas.add((arq, lin, n))
        if n not in issues:
            erros.append("dívida esquecida: %s:%d aponta para a #%d, que não existe" % (arq, lin, n))
        elif issues[n]["state"] == "CLOSED":
            erros.append("dívida esquecida: %s:%d aponta para a #%d, fechada" % (arq, lin, n))
    return erros


def avisos_fila(fila):
    """Spec 004 R-02: avisos que não impedem a noite."""
    aut = fila.get("autorizacoes")
    if isinstance(aut, dict) and aut.get("advisor_fable"):
        return ["autorizacoes.advisor_fable não tem efeito: a noite roda sem advisor (spec 004 R-02)"]
    return []


def validar_fila(fila, issues=None, arquivadas=()):
    """Puro. Com issues (número -> {state, body}) confere também issue fora da fila, R-02 e R-03.
    `arquivadas`: tarefas mergeadas que saíram da fila (spec 003 R-09); depender delas não é erro."""
    erros = []
    ctx = fila.get("contexto")
    if ctx is not None and (not isinstance(ctx, list) or not all(
            isinstance(c, dict) and isinstance(c.get("pergunta"), str) and isinstance(c.get("resposta"), str)
            for c in ctx)):
        erros.append("fila: 'contexto' deve ser uma lista de {pergunta, resposta}")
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
    if not fila.get("motivo_tetos"):  # spec 003 R-03
        for chave in ("teto_sessao_min", "teto_turnos", "tentativas_max", "teto_usd_sessao"):
            v, padrao = fila.get(chave), cfg({}, chave)
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > padrao:
                erros.append("%s %s acima do padrão %s: explique em motivo_tetos" % (chave, v, padrao))
    extra = fila.get("claude_args_extra")
    if isinstance(extra, list) and any(
            isinstance(x, str) and x.split("=", 1)[0] in ARGS_PROIBIDOS for x in extra):  # spec 004 R-01
        erros.append("claude_args_extra não pode escolher modelo, esforço ou advisor")
    if isinstance(extra, list) and any(
            isinstance(x, str) and x.split("=", 1)[0] in ARGS_PROIBIDOS_2 for x in extra):
        erros.append("claude_args_extra não pode trocar settings, agentes nem modelo de reserva")
    if "teto_usd_sessao" in fila:
        v = fila["teto_usd_sessao"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0:
            erros.append("teto_usd_sessao precisa ser um número maior que 0")
    aut = fila.get("autorizacoes")
    deps = aut.get("dependencias") if isinstance(aut, dict) else None
    for item in deps or []:
        if not isinstance(item, str) or not RE_DEP.match(item.strip()):
            erros.append("dependencias: '%s' sem versão exata (use nome@x.y.z)" % (item,))
    tarefas = [t for t in fila["tarefas"] if isinstance(t, dict)]
    pos = {t.get("issue"): i for i, t in enumerate(tarefas)}
    for i, t in enumerate(tarefas):
        n = t.get("issue")
        dd = t.get("depende_de") or []
        for d in dd:
            if d in pos and pos[d] > i:
                erros.append("tarefa #%s está antes da #%s, de quem depende" % (n, d))
        if issues is None or t.get("status") == "feita":
            continue
        cit = bloqueada_por(issues.get(n, {}).get("body"))
        for d in dd:
            if d in arquivadas:
                continue
            if d not in pos and d not in (cit or []) and issues.get(d, {}).get("state") != "CLOSED":
                if d not in issues:
                    erros.append("tarefa #%s: depende da #%s, que não existe nas issues" % (n, d))
                else:
                    erros.append("tarefa #%s: depende da #%s, aberta e fora da fila" % (n, d))
        if cit is None:
            continue
        for c in cit:
            if c not in pos and issues.get(c, {}).get("state") == "OPEN":
                erros.append("tarefa #%s: bloqueada pela #%s, aberta e fora da fila" % (n, c))
        contam = [c for c in cit if c in pos or issues.get(c, {}).get("state") == "OPEN"]
        for d in dd:
            if d not in contam and d not in arquivadas and not t.get("motivo_dependencia"):
                erros.append("tarefa #%s: #%s não está em Bloqueada por da issue; "
                             "tire ou explique em motivo_dependencia" % (n, d))
        for c in contam:
            if c in pos and c not in dd:
                erros.append("tarefa #%s: #%s está em Bloqueada por da issue e falta em depende_de" % (n, c))
    return erros


def validar_completo(fila, repo=None):
    """Validador único do lançador, do orquestrador e do --validar: busca as issues e valida."""
    erros = validar_fila(fila)
    if not isinstance(fila.get("tarefas"), list) or not fila.get("repo"):
        return erros + ([] if fila.get("repo") else ["fila: falta o campo 'repo'"])
    issues, falha = buscar_issues(fila["repo"])
    if falha:
        return erros + [falha]
    erros = validar_fila(fila, issues, carregar_arquivadas(repo) if repo else ())
    if repo:
        erros += dividas_esquecidas(fila, issues, repo)
    return erros


def validar_cli(repo):
    try:
        fila = carregar_fila(os.path.join(repo, "docs", "noite-fila.json"))
    except (ValueError, OSError) as e:
        print("fila ilegível (docs/noite-fila.json): %s" % e)
        return 1
    erros = validar_completo(fila, repo)
    for a in avisos_fila(fila):
        err("aviso: " + a)  # stderr: o stdout do --validar continua com um erro por linha
    if erros:
        print("\n".join(erros))
        return 1
    print("fila válida")
    return 0


def carregar_fila(path):
    return json.loads(ler(path))


def pid_vivo(pid):
    try:
        pid = int(pid)
    except (ValueError, TypeError):
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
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
    pend, problemas = analisar_md(md)
    if problemas:  # spec 003 R-07: pendência sem resposta só trava a tarefa dela; formato ilegível recusa tudo
        err("O docs/noite.md tem trechos que não consigo ler com segurança:")
        for p in problemas:
            err("  " + p)
        err("corrija o formato no docs/noite.md e rode de novo")
        return 2
    lock_path = os.path.join(repo, ".noite", "lock")
    if os.path.exists(lock_path):
        try:
            lock = json.loads(ler(lock_path))
            if not isinstance(lock, dict):
                lock = {}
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
    erros = validar_completo(fila, repo)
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
    # tudo passou: agora pode mexer no exclude e deixar o marcador de noite nova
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
    raiz = os.path.join(os.environ.get("NOITE_SYSFS") or "/sys", "class", "power_supply")
    try:
        for ps in os.listdir(raiz):
            if ler(os.path.join(raiz, ps, "type")).strip() == "Mains" and \
                    ler(os.path.join(raiz, ps, "online")).strip() == "0":
                err("AVISO: noite na bateria: ligue o carregador")
                break
    except OSError:
        pass
    gravar(os.path.join(repo, ".noite", "nova"), "")
    print(nome_unidade(fila["projeto"])[len("claude-noite-"):])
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


def _reset_epoch(info):
    r = info.get("resetsAt")
    if not isinstance(r, (int, float)):
        return None
    return r / 1000.0 if r > 1e12 else float(r)


def limite_semanal(res, agora=None):
    agora = agora or time.time()
    if res.get("ev") and res["is_error"] and "weekly limit" in (res["result"] or "").lower():
        return "limite semanal atingido"
    for ev in res["rate"]:
        info = ev.get("rate_limit_info", ev)
        r = _reset_epoch(info)
        if info.get("status") == "rejected" and r is not None and r - agora > SEIS_HORAS:
            return "limite semanal atingido (reset em %s)" % datetime.datetime.fromtimestamp(r).strftime("%d/%m %H:%M")
    return None


def espera_limite(res, agora=None):
    """Segundos ate o reset de um limite de 5 h (<= 6 h), ou None."""
    agora = agora or time.time()
    for ev in res["rate"]:
        info = ev.get("rate_limit_info", ev)
        r = _reset_epoch(info)
        if info.get("status") == "rejected" and r is not None and agora < r <= agora + SEIS_HORAS:
            return r - agora + 120
    return None


def suspenso_total():
    """Segundos que a máquina passou suspensa desde o boot (BOOTTIME conta o sono; MONOTONIC não)."""
    arq = os.environ.get("NOITE_TESTE_SUSPENSO_ARQ")
    if arq:
        try:
            return float(ler(arq).strip() or 0)
        except (OSError, ValueError):
            return 0.0
    try:
        return max(0.0, time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic())
    except (AttributeError, OSError):
        return 0.0


RE_UNIDADE_CGROUP = re.compile(r"/(claude-noite-[^/]+\.service)$")
SCHEMA_ENERGIA = "org.gnome.settings-daemon.plugins.power"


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
        self.unidade = os.environ.get("NOITE_UNIDADE") or nome_unidade(self.projeto)
        self.filhos = []
        self.parou = None
        self.provas = {}
        self.cb = {}
        self.tentou_pub = set()
        self.notas_merge = set()
        self.tentou_aj = set()
        self.removidas = set()
        self.conflitos_trem = set()
        self.parou_teto = set()
        self.pub_noite = set()  # spec 003 R-01: revisão e publicar no máximo uma vez por tarefa e noite
        self.noite_id = None
        self.inicio_epoch = time.time()
        self.deslocamento = 0.0
        self.susp_inicio = suspenso_total()
        self.aut = self.fila.get("autorizacoes") or {}
        self.arquivadas = carregar_arquivadas(self.repo)  # spec 003 R-09
        self.nova = False  # noite nova (não é retomada da mesma noite): enxuga a fila e limpa a .noite/

    @property
    def tmp(self):
        """Spec 003 R-11: tudo que a sessão da noite cria fica aqui (NOITE_TMP)."""
        return os.path.join(self.dir, "noites", self.noite_id or "sem-id")

    # ---- util
    def git(self, *args, cwd=None, check=True):
        longo = args[0] in ("fetch", "push")
        tempo = int(os.environ.get("NOITE_GIT_TIMEOUT") or (600 if longo else 300))
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        try:
            r = subprocess.run(["git", *args], cwd=cwd or self.wt, capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, env=env, timeout=tempo)
        except subprocess.TimeoutExpired:
            if check:
                raise RuntimeError("git %s travou por mais de %ds" % (" ".join(args), tempo))
            return subprocess.CompletedProcess(args, 124, "", "timeout")
        if check and r.returncode != 0:
            raise RuntimeError("git %s falhou: %s" % (" ".join(args), r.stderr.strip()))
        return r

    def salvar(self):
        gravar(self.fila_path, json.dumps(self.fila, indent=2, ensure_ascii=False) + "\n")

    def tarefa(self, issue):
        return next((t for t in self.fila["tarefas"] if t["issue"] == issue), None)

    def elapsed(self):
        repouso = max(0.0, suspenso_total() - self.susp_inicio)
        return time.time() - self.inicio_epoch + self.deslocamento - repouso

    def estourou(self, extra=0):
        if self.elapsed() + extra >= cfg(self.fila, "teto_noite_horas") * 3600:
            self.parou = "teto da noite (%s h) estourado" % cfg(self.fila, "teto_noite_horas")
            return True
        return False

    def anotar(self, texto):
        md = ler(self.md_path)
        gravar(self.md_path, md.rstrip("\n") + "\n\n" + texto.rstrip("\n") + "\n")

    def dormir(self, seg):
        if os.environ.get("NOITE_TESTE_SEM_SLEEP"):
            self.deslocamento += seg
            gravar(os.path.join(self.dir, "dormiu"), "%d\n" % seg)
            return
        fim = time.time() + seg
        while time.time() < fim:
            time.sleep(min(60, max(0.1, fim - time.time())))

    # ---- pendencias
    def inserir_pendencia(self, issue, titulo, pergunta, exemplo, recomendacao, parado):
        md = ler(self.md_path)
        n = max([p["n"] for p in parse_pendencias(md)] + [0]) + 1
        bloco = ("### P%d · #%d · %s\nPergunta: %s\nExemplo: %s\nRecomendação: %s\nParado: %s\n\n**Resposta:** \n\n---\n\n"
                 % (n, issue, titulo, pergunta, exemplo, recomendacao, parado))
        marca = "## Detalhe por tarefa"
        if marca in md:
            md = md.replace(marca, bloco + marca, 1)
        else:
            md = md.rstrip("\n") + "\n\n" + bloco
        gravar(self.md_path, md)

    def desistir(self, t, motivo, exemplo=""):
        if t["status"] == "feita":  # R-08: continua feita, com o ajuste ou a publicação pendente
            self.salvar()
            self.inserir_pendencia(
                t["issue"], t.get("titulo", ""),
                "Parei o ajuste da tarefa (já feita) depois de %d tentativa(s): %s. Como seguir? Responda "
                "'tentar de novo', 'tirar da fila' ou dê uma orientação." % (t["tentativas"], motivo),
                exemplo or motivo, "tentar de novo se foi falha passageira; 'tirar da fila' se o ajuste está mal definido",
                "o ajuste da tarefa #%d" % t["issue"])
            return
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
            "ver o log em .noite/noites/%s/logs e orientar" % self.noite_id, "a tarefa #%d" % t["issue"])

    def herdadas(self, texto):
        """Spec 003 R-07: blocos das pendências sem resposta do noite.md antigo, com o mesmo número,
        para o noite.md da noite nova."""
        blocos = blocos_pendencia(texto)
        saida = []
        for p in sorted(parse_pendencias(texto), key=lambda x: x["n"]):
            if p["resposta"] or p["n"] not in blocos:
                continue
            linhas = blocos[p["n"]].splitlines()
            if MARCA_HERDADA not in linhas:
                linhas.insert(1, MARCA_HERDADA)
            if linhas[-1].strip() != "---":
                linhas += ["", "---"]
            saida.append("\n".join(linhas) + "\n\n")
        return "".join(saida)

    # ---- fila enxuta e limpeza (spec 003 R-09 e R-11)
    def na_base(self, t):
        """A branch da tarefa existe (local ou em origin) e já está em origin/<base>."""
        b = t.get("branch")
        if not (isinstance(b, str) and b):
            return False
        for ref in ("refs/heads/" + b, "refs/remotes/origin/" + b):
            if self.git("rev-parse", "--verify", "-q", ref, check=False).returncode == 0:
                return self.contido(ref, "origin/" + self.fila["base"])
        return False

    def enxugar_fila(self):
        tarefas = self.fila["tarefas"]
        chaves = {}
        for t in tarefas:
            for r in t.get("respostas") or []:
                chaves.setdefault((r.get("pendencia"), r.get("pergunta"), r.get("resposta")), set()).add(t["issue"])
        # só resposta do preparar sobe para `contexto`: o P<n> da noite recomeça a cada noite e se repete entre tarefas
        comuns = [k for k, v in chaves.items() if len(v) >= 2 and not re.fullmatch(r"P\d+", str(k[0] or ""))]
        if comuns:
            ctx = self.fila.setdefault("contexto", [])
            for k in comuns:
                par = {"pendencia": k[0], "pergunta": k[1], "resposta": k[2]}
                if not any(c.get("pergunta") == k[1] and c.get("resposta") == k[2] for c in ctx):
                    ctx.append(par)
            for t in tarefas:
                if "respostas" in t:
                    t["respostas"] = [r for r in t["respostas"]
                                      if (r.get("pendencia"), r.get("pergunta"), r.get("resposta")) not in comuns]
        saem = [t for t in tarefas if t["status"] == "feita" and self.na_base(t)]
        if saem:
            caminho = os.path.join(self.dir, ARQUIVO_FILA)
            try:
                antigo = json.loads(ler(caminho) or "[]")
                if not isinstance(antigo, list):
                    raise ValueError("não é uma lista")
            except ValueError as e:
                self.anotar("O .noite/%s está ilegível (%s); não arquivei as tarefas mergeadas." % (ARQUIVO_FILA, e))
                saem = []
            else:
                ja = {x.get("issue") for x in antigo if isinstance(x, dict)}
                gravar(caminho, json.dumps(antigo + [t for t in saem if t["issue"] not in ja],
                                           indent=2, ensure_ascii=False) + "\n")
                for t in saem:
                    tarefas.remove(t)
                    self.arquivadas.add(t["issue"])
        if comuns or saem:
            self.salvar()

    def limpar_noite(self, agora=None):
        """Apaga só: pastas de noites/ além das 3 mais recentes; handoff-<N>.md de tarefa que saiu da fila ou
        está feita; relatórios noite-<id>.md e cópias noite-fila-antes-* com mais de 14 dias. Mais nada."""
        if agora is None:
            agora = float(os.environ.get("NOITE_AGORA") or time.time())
        limite = agora - IDADE_MAX_DIAS * 86400
        guardar = {t["issue"] for t in self.fila["tarefas"]
                   if t["status"] != "feita" or t.get("ajuste_pendente") or t.get("publicar_pendente")}
        pasta = os.path.join(self.dir, "noites")
        dirs = []
        for n in (os.listdir(pasta) if os.path.isdir(pasta) else []):
            p = os.path.join(pasta, n)
            if n != self.noite_id and os.path.isdir(p) and not os.path.islink(p):
                dirs.append((os.lstat(p).st_mtime, n, p))
        for _, _, p in sorted(dirs, reverse=True)[NOITES_GUARDADAS:]:
            shutil.rmtree(p, ignore_errors=True)
        for n in os.listdir(self.dir) if os.path.isdir(self.dir) else []:
            p = os.path.join(self.dir, n)
            if n in PROTEGIDOS or n.startswith(".env") or os.path.islink(p) or not os.path.isfile(p):
                continue
            h = RE_HANDOFF.match(n)
            if h:
                apagar = int(h.group(1)) not in guardar
            elif n.startswith("noite-fila-antes-") or RE_RELATORIO.match(n):
                apagar = os.lstat(p).st_mtime < limite
            else:
                apagar = False
            if apagar:
                os.remove(p)

    # ---- retomada e cabecalho
    def retomada(self, texto):
        if not texto:
            return
        for p in parse_pendencias(texto):
            t = self.tarefa(p["issue"])
            if not t:
                continue
            resp = p["resposta"]
            if not resp:  # spec 003 R-07: sem resposta, a pendência passa adiante e a tarefa fica como está
                continue
            norm =re.sub(r"[\s.,;!\"']+$|^[\s\"']+", "", resp.lower())
            if norm == "tirar da fila":
                self.fila["tarefas"].remove(t)
                self.removidas.add(t["issue"])
                continue
            t.setdefault("respostas", []).append(
                {"pendencia": "P%d" % p["n"], "pergunta": p["pergunta"], "resposta": resp})
            t["teto_seq"], t["teto_todas"] = 0, False  # spec 004: resposta zera a contagem de noites no teto
            if t["status"] == "desistida" or norm == "tentar de novo":
                t["tentativas"] = 0
            if t["status"] == "feita":
                # R-08: tarefa feita continua feita; a resposta vira um ajuste na branch existente.
                t["ajuste_pendente"] = True  # também com publicar_pendente: o ajuste roda antes da publicação
            else:
                t["status"] = "pendente"
                t["ajuste_pendente"] = False
        self.salvar()

    def cabecalho(self, fim=None):
        ini = datetime.datetime.fromtimestamp(self.inicio_epoch)
        if fim is None:
            situacao = "em andamento."
        else:
            situacao = "fim %s. Parou por: %s." % (fim.strftime("%H:%M"), self.parou)
        linhas = ["# Noite de %s" % ini.strftime("%d/%m/%Y"), "<!-- noite-id: %s -->" % self.noite_id, "",
                  "Início %s, %s" % (ini.strftime("%H:%M"), situacao), ""]
        if fim is not None:
            linhas += self.para_voce()
        linhas += ["## Resumo",
                  "| Issue | Status | Branch | PR | Base do PR | Prova |", "|---|---|---|---|---|---|"]
        for t in self.fila["tarefas"]:
            pr = "#%s" % t["pr"] if t.get("pr") else ""
            if pr and t.get("mergeado"):
                pr += " (mesclado)"
            base_pr = (t.get("pr_base") or self.fila["base"]) if t.get("pr") else ""
            linhas.append("| #%s | %s | %s | %s | %s | %s |" % (
                t["issue"], t["status"], t.get("branch") or "", pr, base_pr, self.provas.get(t["issue"], "")))
        return "\n".join(linhas) + "\n\n"

    def para_voce(self):
        """Spec 003 R-08: o que o responsável precisa ver primeiro, uma linha por item."""
        md = ler(self.md_path)
        brutos = blocos_pendencia(md)
        prs = ["- #%d: PR #%s (%s)" % (t["issue"], t["pr"], t.get("branch") or "sem branch")
               for t in self.fila["tarefas"] if t["status"] == "feita" and t.get("pr") and not t.get("mergeado")]
        novas = []
        for p in sorted(parse_pendencias(md), key=lambda x: x["n"]):
            if MARCA_HERDADA not in brutos.get(p["n"], ""):
                pergunta = (p["pergunta"].splitlines() or [""])[0][:140]
                novas.append("- P%d · #%d · %s: %s" % (p["n"], p["issue"], p["titulo"], pergunta))
        paradas, abertas = [], self.abertas()
        teto = cfg(self.fila, "teto_sessoes_tarefa")
        for t in self.fila["tarefas"]:
            if t["issue"] in self.parou_teto:
                paradas.append("- #%d parou no teto de %d sessões nesta noite." % (t["issue"], teto))
            n = abertas.get(t["issue"])
            if n is None and t["status"] == "pendente":
                n = self.parada_por(t, abertas)
            if n is not None:
                paradas.append("- #%d parada pela P%d" % (t["issue"], n))
        out = ["## Para você", ""]
        for titulo, itens in (("PRs prontos para merge", prs), ("Pendências novas desta noite", novas),
                              ("Tarefas paradas", paradas)):
            out += ["**%s**" % titulo] + (itens or ["- nenhum"]) + [""]
        return out

    @staticmethod
    def corpo_sem_cabecalho(md):
        linhas = md.splitlines(keepends=True)
        if not linhas or not linhas[0].startswith("# Noite"):
            return md
        i = next((k for k, l in enumerate(linhas) if l.startswith("## Resumo")), None)
        inicio = (i + 1) if i is not None else 1
        j = next((k for k in range(inicio, len(linhas)) if linhas[k].startswith("## ")), None)
        return "".join(linhas[j:]) if j is not None else ""

    def escrever_cabecalho(self, fim=None):
        md = ler(self.md_path)
        i = md.find("## Pendências")
        resto = md[i:] if i >= 0 else self.corpo_sem_cabecalho(md)
        if not resto.strip():
            resto = "## Pendências (responda no campo Resposta)\n\n"
        if "## Detalhe por tarefa" not in resto:
            resto = resto.rstrip("\n") + "\n\n## Detalhe por tarefa\n"
        resto = re.sub(r"\n*" + re.escape(PUL_INI) + r".*?" + re.escape(PUL_FIM) + r"\n?", "\n", resto, flags=re.S)
        # seção antiga, sem marcas: só o título e as linhas "- #N pulada: ..." que o orquestrador escreveu
        resto = re.sub(r"\n*### Tarefas puladas\n(?:- #\d+ pulada:[^\n]*\n?)*", "\n", resto)
        pul = self.puladas() if fim is not None else []
        if pul:
            resto = (resto.rstrip("\n") + "\n\n" + PUL_INI + "\n### Tarefas puladas\n" + "\n".join(pul)
                     + "\n" + PUL_FIM + "\n")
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
    def env_sessao(self, issue, tipo, extra=None):
        e = dict(os.environ)
        e.update(extra or {})
        e.update({
            "CLAUDE_NOITE": "1", "NOITE_SESSAO": tipo, "NOITE_REPO": self.repo, "NOITE_DIR": self.dir,
            "NOITE_TMP": self.tmp,
            "NOITE_MD": self.md_path, "NOITE_FILA": self.fila_path, "NOITE_ISSUE": str(issue),
            "NOITE_WORKTREE": self.wt, "NOITE_HANDOFF": os.path.join(self.dir, "handoff-%s.md" % issue),
            "CLAUDE_CODE_DISABLE_ADVISOR_TOOL": "1", "CLAUDE_CODE_AUTO_COMPACT_WINDOW": "200000",
            "CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS": "1", "CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS": "1",
            "CLAUDE_CODE_RETRY_WATCHDOG": "1",
            "CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS": "21600000",
            "BASH_MAX_OUTPUT_LENGTH": "12000", "BASH_DEFAULT_TIMEOUT_MS": "1800000", "CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS": "1800000",
        })
        return e

    def correr(self, argv, env, saida, erro=None, timeout=None):
        with open(saida, "w") as so:
            se = open(erro, "w") if erro else subprocess.DEVNULL
            p = None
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
                if p is not None:
                    self.matar_grupo(p)
                if erro:
                    se.close()

    @staticmethod
    def matar_grupo(p):
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass

    def matar(self, p):
        if p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
                p.wait(timeout=10)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                pass
        self.matar_grupo(p)

    def varrer(self):
        alvo = b"NOITE_REPO=" + self.repo.encode() + b"\0"
        for d in os.listdir("/proc"):
            if not d.isdigit() or int(d) == os.getpid():
                continue
            try:
                with open("/proc/%s/environ" % d, "rb") as f:
                    env = f.read()
            except OSError:
                continue
            if alvo in env:
                try:
                    os.kill(int(d), signal.SIGKILL)
                except OSError:
                    pass

    def gerar_settings_noite(self, refazer=False):
        """Spec 004 R-05: settings da noite em .noite/noites/<id>/settings.json (gerado no começo da noite)."""
        destino = os.path.join(self.tmp, "settings.json")
        if refazer or not os.path.exists(destino):
            user = os.environ.get("NOITE_SKILLS_USER") or os.path.expanduser("~/.claude/skills")
            plugins = os.environ.get("NOITE_PLUGINS_JSON") or os.path.expanduser(
                "~/.claude/plugins/installed_plugins.json")
            base = json.loads(ler(SETTINGS))
            cfg_noite = gerar_settings(base, [user], os.path.join(self.repo, ".claude", "skills"),
                                       plugins_instalados(plugins))
            gravar(destino, json.dumps(cfg_noite, indent=2, ensure_ascii=False) + "\n")
        return destino

    def contar_teto(self, issue, res):
        """Spec 004 (revisão): tarefa que bateu o teto de US$ em todas as sessões de 2 noites seguidas vira
        pendência e para até a resposta. Persiste na tarefa: teto_noite (id da noite do registro), teto_base
        (noites seguidas antes desta), teto_todas (todas as sessões desta noite bateram) e teto_seq."""
        t = self.tarefa(issue)
        if t is None:
            return
        bateu = res.get("subtype") == "error_max_budget_usd"
        noite = str(self.inicio_epoch)  # id próprio da execução; igual após reinício (vem do noite-inicio.json)
        if t.get("teto_noite") != noite:
            t["teto_base"] = t.get("teto_seq", 0) if t.get("teto_todas") else 0
            t["teto_noite"], t["teto_todas"] = noite, True
        if not bateu:
            t["teto_todas"] = False
        t["teto_seq"] = t["teto_base"] + 1 if t["teto_todas"] else 0
        self.salvar()
        if t["teto_seq"] >= 2 and issue not in self.abertas():
            teto = cfg(self.fila, "teto_usd_sessao")
            self.inserir_pendencia(
                issue, t.get("titulo", ""),
                "a #%s bateu o teto de US$ %g em todas as sessões de 2 noites seguidas: dividir a tarefa ou "
                "subir teto_usd_sessao?" % (issue, teto),
                "tarefa grande demais para uma sessão de US$ %g" % teto,
                "dividir a tarefa em fatias menores", "a tarefa #%s" % issue)
            self.parou_teto.add(issue)

    def sessao(self, prompt, issue, base_log, tipo, extra_env=None):
        logs = os.path.join(self.tmp, "logs")
        os.makedirs(logs, exist_ok=True)
        log = os.path.join(logs, base_log + ".jsonl")
        teto = cfg(self.fila, "teto_sessao_min")
        argv = ["timeout", "-k", "60", "%gm" % teto, "claude", "-p", prompt,
                "--session-id", str(uuid.uuid4()), "-n", "noite-%s" % issue,
                "--model", "sonnet", "--effort", "medium", "--max-budget-usd", "%g" % cfg(self.fila, "teto_usd_sessao"),
                "--permission-mode", "auto", "--permission-prompts", "none", "--settings", self.gerar_settings_noite(),
                "--strict-mcp-config", "--mcp-config", MCP_VAZIO,
                "--add-dir", os.path.join(self.repo, "docs"), "--add-dir", self.dir]
        argv += ["--output-format", "stream-json", "--verbose", "--max-turns", str(cfg(self.fila, "teto_turnos"))]
        argv += [str(x) for x in (self.fila.get("claude_args_extra") or [])]
        if os.environ.get("NOITE_TESTE_ECOA_CMD"):
            gravar(os.path.join(self.dir, "ultimo-comando"), " ".join(argv))
        s0 = suspenso_total()
        rc = self.correr(argv, self.env_sessao(issue, tipo, extra_env), log, log[:-6] + ".err", timeout=teto * 60 + 300)
        ds = suspenso_total() - s0
        res = parse_log(log)
        res["rc"] = rc
        res["log"] = log
        self.contar_teto(issue, res)
        if rc == 124:
            res["is_error"] = True
            if ds >= 60:
                res["repouso_s"] = ds
        return res

    def log_da_noite(self, base_log):
        return os.path.exists(os.path.join(self.tmp, "logs", base_log + ".jsonl"))

    def numero_sessao(self, issue):
        logs = os.path.join(self.tmp, "logs")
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
    def no_teto(self, t):
        """Spec 003 R-02: a tarefa já usou o teto de sessões de trabalho nesta noite; anota uma vez."""
        issue = t["issue"]
        if issue in self.parou_teto:
            return True
        teto = cfg(self.fila, "teto_sessoes_tarefa")
        if self.numero_sessao(issue) - 1 < teto:  # contado pelos logs da noite: sobrevive a reinício
            return False
        self.parou_teto.add(issue)
        self.anotar("#%d parou no teto de %d sessões nesta noite." % (issue, teto))
        return True

    # ---- pendência trava só a tarefa (spec 003 R-07)
    def abertas(self):
        """issue -> menor P<n> com pendência sem resposta no noite.md."""
        out = {}
        for p in parse_pendencias(ler(self.md_path)):
            if not p["resposta"]:
                out[p["issue"]] = min(p["n"], out.get(p["issue"], p["n"]))
        return out

    def parada_por(self, t, abertas=None):
        """Número da pendência sem resposta que trava a tarefa (a dela ou a de uma dependência), ou None."""
        abertas = self.abertas() if abertas is None else abertas
        if t["issue"] in abertas:
            return abertas[t["issue"]]
        for d in self.dependencias_total(t):  # R-07: pendência aberta trava quem depende, mesmo de tarefa feita
            if d["issue"] in abertas:
                return abertas[d["issue"]]
        return None

    def dep_pronta(self, n):
        d = self.tarefa(n)
        return (d is None and n in self.arquivadas) or (d is not None and d["status"] == "feita")

    def proxima(self):
        abertas = self.abertas()
        for t in self.fila["tarefas"]:  # R-08: ajustes antes das tarefas novas
            if (t["status"] == "feita" and t.get("ajuste_pendente") and t["issue"] not in self.tentou_aj
                    and not os.path.exists(os.path.join(self.tmp, "ajustou-%s" % t["issue"]))
                    and t["issue"] not in self.parou_teto and self.parada_por(t, abertas) is None):
                return t
        for t in self.fila["tarefas"]:
            if t["issue"] in self.parou_teto or self.parada_por(t, abertas) is not None:
                continue
            if t["status"] == "feita" and t.get("publicar_pendente") and t["issue"] not in self.tentou_pub:
                return t
            if t["status"] != "pendente":
                continue
            if all(self.dep_pronta(n) for n in t.get("depende_de") or []):
                return t
        return None

    def processar_seguro(self, t):
        try:
            self.processar(t)
        except Exception as e:  # noqa: BLE001 - erro numa tarefa nao derruba a noite
            msg = str(e)
            causa = ""
            if "already checked out" in msg or "already used by worktree" in msg:
                causa = (" A branch já está em uso ('already checked out') em outra worktree, "
                         "provavelmente no repositório principal; troque a branch lá.")
            if t["status"] != "feita":  # R-08: tarefa feita nunca é rebaixada por falha de ajuste ou publicação
                t["status"] = "bloqueada"
            self.tentou_pub.add(t["issue"])
            self.tentou_aj.add(t["issue"])
            self.salvar()
            self.inserir_pendencia(
                t["issue"], t.get("titulo", ""),
                "Erro ao preparar ou publicar a tarefa: %s.%s Como seguir?" % (msg[:300], causa),
                msg[:300], "corrigir a causa e responder 'tentar de novo', ou 'tirar da fila'",
                "a tarefa #%d" % t["issue"])

    # ---- trem (spec 002: R-05, R-06, R-07)
    def existe(self, branch):
        return self.git("rev-parse", "--verify", "-q", "refs/heads/" + branch, check=False).returncode == 0

    def contido(self, ref, alvo):
        return self.git("merge-base", "--is-ancestor", ref, alvo, check=False).returncode == 0

    def nao_mergeada(self, x):
        """Tarefa feita com branch local que ainda não está em origin/<base>."""
        b = x.get("branch")
        return (x["status"] == "feita" and isinstance(b, str) and bool(b) and self.existe(b)
                and not self.contido(b, "origin/" + self.fila["base"]))

    def descartar_ajustes_mergeados(self):
        """R-08: tarefa feita cuja branch já está em origin/<base> (PR mergeado) não ganha ajuste.
        A resposta já está em `respostas`; roda depois do fetch, que a retomada ainda não tem."""
        for t in self.fila["tarefas"]:
            b = t.get("branch")
            if (t["status"] == "feita" and t.get("ajuste_pendente") and isinstance(b, str) and b
                    and self.existe(b) and self.contido(b, "origin/" + self.fila["base"])):
                t["ajuste_pendente"] = False
                self.salvar()
                self.anotar("As respostas da #%d chegaram depois do merge; "
                            "o que pedir código vira trabalho de dia." % t["issue"])

    def deps_nao_mergeadas(self, t):
        """Spec 003 R-04: dependências diretas feitas, com branch fora de origin/<base>, na ordem da fila."""
        diretas = set(t.get("depende_de") or [])
        return [x for x in self.fila["tarefas"] if x["issue"] in diretas and x is not t and self.nao_mergeada(x)]

    def ponta_trem(self, t):
        """A base da branch da tarefa: a dependência direta não mergeada que vem por último na fila."""
        deps = self.deps_nao_mergeadas(t)
        return deps[-1] if deps else None

    def pai_pr(self, t):
        """R-11: última tarefa anterior, feita, cuja branch está dentro da desta e fora de origin/<base>."""
        pai = None
        for x in self.deps_nao_mergeadas(t):  # spec 003 R-04: só dependência direta empilha
            b = x.get("branch")
            if b != t.get("branch") and self.empilhada(b, t["branch"]):
                pai = x
        return pai

    def empilhada(self, pai, filha):
        """A branch filha saiu da pai (ou a contém): o ponto de encontro não está em origin/<base>.
        Vale também depois de um ajuste na pai, quando ela deixou de ser ancestral da filha."""
        r = self.git("merge-base", pai, filha, check=False)
        mb = r.stdout.strip()
        return r.returncode == 0 and bool(mb) and not self.contido(mb, "origin/" + self.fila["base"])

    def propagar_trem(self):
        """Atualiza o trem na ordem da fila: cada branch existente e não mergeada recebe a ponta do pai
        (só o pai direto, nunca um avô). Conflito: aborta; tarefa feita continua feita, com pendência."""
        for x in self.fila["tarefas"]:
            b = x.get("branch")
            if x["status"] not in ("feita", "pendente") or not isinstance(b, str) or not b or not self.existe(b):
                continue
            if self.contido(b, "origin/" + self.fila["base"]):
                continue
            pai = self.ponta_trem(x)
            if not pai or pai["branch"] == b or self.contido(pai["branch"], b) or not self.empilhada(pai["branch"], b):
                continue
            try:
                self.checkout(b, None)
                r = self.git("merge", "--no-edit", pai["branch"], check=False)
                if r.returncode == 0:
                    continue
                self.git("merge", "--abort", check=False)
            except RuntimeError as e:
                if x["status"] == "feita" and (x["issue"], pai["issue"]) not in self.conflitos_trem:
                    self.conflitos_trem.add((x["issue"], pai["issue"]))
                    self.inserir_pendencia(
                        x["issue"], x.get("titulo", ""),
                        "Não consegui atualizar a branch da tarefa com a #%d: %s. Como seguir?" % (
                            pai["issue"], str(e)[:200]),
                        str(e)[:200], "atualizar a branch à mão e responder 'tentar de novo'",
                        "a atualização do trem a partir da #%d" % x["issue"])
                continue
            if x["status"] == "feita" and (x["issue"], pai["issue"]) not in self.conflitos_trem:
                self.conflitos_trem.add((x["issue"], pai["issue"]))
                self.inserir_pendencia(
                    x["issue"], x.get("titulo", ""),
                    "A branch da tarefa não recebeu a #%d (conflito no merge, abortado). Como seguir?" % pai["issue"],
                    "git merge %s em %s deu conflito" % (pai["branch"], b),
                    "resolver o conflito à mão e responder 'tentar de novo'",
                    "a atualização do trem a partir da #%d" % x["issue"])

    def contexto_pr(self, t):
        pai = self.pai_pr(t)
        if pai:
            return pai["branch"], {"NOITE_PR_BASE": pai["branch"], "NOITE_PR_PAI": str(pai.get("pr") or "")}
        return self.fila["base"], {"NOITE_PR_BASE": self.fila["base"], "NOITE_PR_PAI": ""}

    def gh(self, *args):
        try:
            return subprocess.run(["gh", *args], cwd=self.repo, capture_output=True, text=True,
                                  stdin=subprocess.DEVNULL, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as e:
            return subprocess.CompletedProcess(args, 1, "", str(e))

    def base_mergeada(self, atual, base):
        """Base apagada do remoto: só vale como mergeada se a branch está em origin/<base> ou o PR do pai está MERGED."""
        if self.existe(atual) and self.contido(atual, "origin/" + base):
            return True
        for x in self.fila["tarefas"]:
            if x.get("branch") == atual and x.get("pr"):
                r = self.gh("pr", "view", str(x["pr"]), "--json", "state", "--jq", ".state")
                if r.returncode == 0 and r.stdout.strip() == "MERGED":
                    return True
        return False

    def religar_prs(self):
        """R-11: PR da fila com base já mergeada em origin/<base> passa a apontar para <base>."""
        base = self.fila["base"]
        for t in self.fila["tarefas"]:
            if not t.get("pr"):
                continue
            atual = t.get("pr_base")
            if not atual:
                r = self.gh("pr", "view", str(t["pr"]), "--json", "baseRefName", "--jq", ".baseRefName")
                atual = r.stdout.strip() if r.returncode == 0 else ""
            if not atual or atual == base:
                continue
            remoto = "origin/" + atual
            existe = self.git("rev-parse", "--verify", "-q", "refs/remotes/" + remoto, check=False).returncode == 0
            if existe and not self.contido(remoto, "origin/" + base):
                continue
            if not existe and not self.base_mergeada(atual, base):
                self.anotar("A base %s do PR #%s sumiu sem merge conhecido; deixei o PR como está." % (
                    atual, t["pr"]))
                continue
            r = self.gh("pr", "edit", str(t["pr"]), "--base", base)
            if r.returncode != 0:
                self.anotar("Não consegui trocar a base do PR #%s para %s: %s" % (
                    t["pr"], base, (r.stderr or "").strip()[-200:]))
                continue
            t["pr_base"] = base
            self.salvar()
            self.anotar("A base do PR #%s mudou de %s para %s (gh pr edit %s --base %s); %s já foi mergeada." % (
                t["pr"], atual, base, t["pr"], base, atual))

    def nota_merge(self, t, razao, texto):
        """Uma nota por tarefa e motivo, para o laço não repetir a linha."""
        chave = (t["issue"], razao)
        if chave in self.notas_merge:
            return
        self.notas_merge.add(chave)
        self.anotar(texto)

    def checks_pr(self, pr):
        """Devolve (lista de checks, erro). gh sai com 8 quando há check pendente, mas ainda imprime o JSON."""
        r = self.gh("pr", "checks", str(pr), "--json", "name,bucket")
        try:
            return json.loads(r.stdout), None
        except (ValueError, TypeError):
            if "no checks" in ((r.stderr or "") + (r.stdout or "")).lower():
                return [], None
            return None, (r.stderr or r.stdout or "").strip()[-200:]

    def mesclar(self, t):
        """Merge automático (autorizacoes.merge_automatico): só com veredito aprovado, CI verde e base = base da fila."""
        if not self.aut.get("merge_automatico") or not t.get("pr") or t.get("mergeado"):
            return
        if t.get("risco") not in RISCOS:
            return
        pr, base = t["pr"], self.fila["base"]
        r = self.gh("pr", "view", str(pr), "--json", "state,baseRefName,body,headRefOid,isDraft")
        try:
            info = json.loads(r.stdout)
        except (ValueError, TypeError):
            self.nota_merge(t, "view", "Não mesclei o PR #%s: não consegui ler o PR (%s)." % (
                pr, (r.stderr or "").strip()[-200:]))
            return
        if info.get("state") == "MERGED":
            t["mergeado"] = True
            self.salvar()
            return
        if info.get("state") != "OPEN":
            return
        if info.get("isDraft"):
            self.nota_merge(t, "draft", "Não mesclei o PR #%s: está como rascunho." % pr)
            return
        if info.get("baseRefName") != base:
            self.nota_merge(t, "base:%s" % info.get("baseRefName"), "Não mesclei o PR #%s: a base é %s, não %s." % (
                pr, info.get("baseRefName"), base))
            return
        m = RE_VEREDITO.search(info.get("body") or "")
        if not m:
            self.nota_merge(t, "veredito", "Não mesclei o PR #%s: o corpo não tem o veredito aprovado do revisor "
                                           "(Opus ou Fable)." % pr)
            return
        modelo = m.group(1)
        espera = 0
        while True:
            checks, erro = self.checks_pr(pr)
            if checks is None:
                self.nota_merge(t, "checks", "Não mesclei o PR #%s: não consegui ler os checks (%s)." % (pr, erro))
                return
            ruins = [c.get("name", "?") for c in checks if c.get("bucket") in ("fail", "cancel")]
            if ruins:
                self.nota_merge(t, "ci", "Não mesclei o PR #%s: CI falhou em %s." % (pr, ", ".join(ruins)))
                return
            if not any(c.get("bucket") == "pending" for c in checks):
                break
            if espera >= 20 * 60:
                self.nota_merge(t, "ci-pendente", "Não mesclei o PR #%s: o CI seguiu pendente após 20 min." % pr)
                return
            self.dormir(30)
            espera += 30
        r = self.gh("pr", "merge", str(pr), "--merge", "--delete-branch")
        if r.returncode != 0:
            self.nota_merge(t, "merge", "O merge do PR #%s falhou: %s" % (pr, (r.stderr or "").strip()[-300:]))
            return
        t["mergeado"] = True
        self.salvar()
        self.anotar("PR #%s da #%s mesclado na %s (veredito %s aprovado, CI verde)." % (pr, t["issue"], base, modelo))
        self.git("fetch", "origin", check=False)
        self.religar_prs()

    def mesclar_abertas(self):
        if not self.aut.get("merge_automatico"):
            return
        for t in self.fila["tarefas"]:
            if t["status"] == "feita" and t.get("pr") and not t.get("mergeado"):
                try:
                    self.mesclar(t)
                except Exception as e:  # noqa: BLE001 - a noite nunca cai por causa do merge
                    self.nota_merge(t, "erro", "O merge do PR #%s falhou: %s" % (t["pr"], str(e)[-200:]))

    def dependencias_total(self, t):
        vistas, fila = [], list(t.get("depende_de") or [])
        while fila:
            n = fila.pop(0)
            d = self.tarefa(n)
            if d is None or d in vistas:
                continue
            vistas.append(d)
            fila.extend(d.get("depende_de") or [])
        return vistas

    def conferir_base(self, t, existia):
        faltam = []
        diretas = {x["issue"] for x in self.deps_nao_mergeadas(t)}
        for d in self.dependencias_total(t):
            if not self.nao_mergeada(d) or self.contido(d["branch"], "HEAD"):
                continue
            # spec 003 R-04: o merge é só das outras dependências DIRETAS; a transitiva que falta na base vira pendência
            if existia and d["issue"] in diretas:
                r = self.git("merge", "--no-edit", d["branch"], check=False)
                if r.returncode != 0:
                    self.git("merge", "--abort", check=False)
                elif self.contido(d["branch"], "HEAD"):
                    continue
            faltam.append(d["issue"])
        if not faltam:
            return True
        lista = ", ".join("#%d" % n for n in faltam)
        t["status"] = "bloqueada"
        self.salvar()
        self.inserir_pendencia(
            t["issue"], t.get("titulo", ""),
            "Tarefa parada antes da sessão: a base não contém a %s (dependência da fila ainda não mergeada). "
            "Como seguir?" % lista,
            "a branch %s não contém a branch da %s" % (t["branch"], lista),
            "conferir a ordem da fila e a branch da dependência, e responder 'tentar de novo'",
            "a tarefa #%d" % t["issue"])
        return False

    def dependencia_sumida(self, t):
        """Número da primeira dependência, direta ou indireta, que não está mais na fila (tirada da fila)."""
        vistos, pend = set(), list(t.get("depende_de") or [])
        while pend:
            n = pend.pop(0)
            if n in vistos:
                continue
            vistos.add(n)
            d = self.tarefa(n)
            if d is None:
                if n in self.arquivadas:  # mergeada e arquivada: a dependência está cumprida
                    continue
                return n
            pend.extend(d.get("depende_de") or [])
        return None

    def puladas(self):
        """Pendentes que não rodam porque uma dependência, direta ou indireta, está bloqueada ou desistida."""
        out = []
        for t in self.fila["tarefas"]:
            if t["status"] != "pendente":
                continue
            sumida = self.dependencia_sumida(t)
            if sumida is not None:
                out.append("- #%d pulada: dependência #%d tirada da fila." % (t["issue"], sumida))
                continue
            causa = next((d for d in self.dependencias_total(t) if d["status"] in ("bloqueada", "desistida")), None)
            if causa:
                out.append("- #%d pulada: depende da #%d, %s." % (t["issue"], causa["issue"], causa["status"]))
        return out

    def processar(self, t):
        issue = t["issue"]
        branch = t.get("branch")
        if not (isinstance(branch, str) and branch.startswith("noite/")):
            branch = "noite/%s-%s" % (issue, slug(t.get("titulo", "")))
        base_ref = "origin/" + self.fila["base"]
        self.propagar_trem()
        existia = self.existe(branch)
        if t["status"] == "pendente" and not existia:
            ponta = self.ponta_trem(t)
            if ponta:
                base_ref = ponta["branch"]
                self.anotar("A tarefa #%s parte da branch %s (ponta do trem: tarefa #%s feita)." % (
                    issue, base_ref, ponta["issue"]))
        t["branch"] = branch
        self.salvar()
        self.checkout(branch, base_ref)
        if t["status"] == "feita" and t.get("ajuste_pendente"):
            self.ajustar(t)
            return
        if t["status"] == "pendente" and not self.conferir_base(t, True):  # R-04: merge das outras deps diretas
            return
        esperas = 0
        while t["status"] == "pendente" and not self.parou:
            if self.estourou() or self.no_teto(t):
                break
            n = self.numero_sessao(issue)
            antes = self.snapshot()
            res = self.sessao("/modo-noite executar #%s" % issue, issue, "%s-%s" % (issue, n), "executar")
            mudou = antes != self.snapshot()
            self.wip(issue, n)
            if self.checar_parada(res, issue):
                break
            if res["is_error"] or res["rc"] == 124 or res["status"] is None:
                espera = espera_limite(res)
                if espera is not None and esperas < 5:
                    esperas += 1
                    if self.estourou(espera):
                        break
                    self.dormir(espera)
                    continue
            self.tratar(t, res, mudou, n)
        if t["status"] == "feita" and not self.parou:
            self.publicar(t)

    def ajustar(self, t):
        """R-08: tarefa feita com resposta pendente. Sessão `ajustar` na branch existente, sem mudar o status."""
        issue = t["issue"]
        self.tentou_aj.add(issue)
        gravar(os.path.join(self.tmp, "ajustou-%s" % issue), "")  # R-01 durável: vale após reinício
        self.tentou_pub.add(issue)  # spec 003 R-01: ajustar sem sucesso não leva a publicar na mesma noite
        esperas = 0
        while t["status"] == "feita" and t.get("ajuste_pendente") and not self.parou:
            if self.estourou() or self.no_teto(t):
                return
            n = self.numero_sessao(issue)
            antes = self.snapshot()
            res = self.sessao("/modo-noite ajustar #%s" % issue, issue, "%s-%s" % (issue, n), "ajustar")
            mudou = antes != self.snapshot()
            self.wip(issue, n)
            if self.checar_parada(res, issue):
                return
            cb = self.cb.setdefault(issue, {"sem": 0, "sig": {}})
            if res.get("subtype") == "error_max_budget_usd":  # spec 004 R-03: como no executar, sem falha
                self.anotar("#%s parou no teto de US$ %g da sessão." % (issue, cfg(self.fila, "teto_usd_sessao")))
            elif res["is_error"] or res["rc"] == 124 or res["status"] is None:
                espera = espera_limite(res)
                if espera is not None and esperas < 5:
                    esperas += 1
                    if self.estourou(espera):
                        return
                    self.dormir(espera)
                    continue
                if res["rc"] == 124:
                    sig, motivo = "timeout", "a sessão estourou o tempo"
                elif res["is_error"]:
                    sig = "%s:%s" % (res["subtype"], (res["result"] or "")[:120])
                    motivo = "sessão com erro (%s)" % res["subtype"]
                else:
                    sig, motivo = "sem-status", "a sessão terminou sem o bloco NOITE_STATUS"
                self.falha(t, sig, motivo)
            elif res["status"] == "bloqueada":
                t["ajuste_pendente"] = False  # spec 003 R-01: só resposta nova liga de novo
                self.salvar()
                self.garantir_pendencia_bloqueada(t, res["log"], res["resumo"])
                return
            elif res["status"] == "pronto":
                ok, sig = self.verificar(t, n)
                if ok:
                    t["ajuste_pendente"] = False
                    self.provas[issue] = "`%s`: ok" % t["verificar"]
                    self.salvar()
                    self.publicar(t, revisar=not self.revisada(t))
                    return
                self.falha(t, sig, "o verificar falhou (%s)" % sig)
            if t["status"] != "feita" or cb.get("parou"):
                t["ajuste_pendente"] = False  # R-01: a pendência "tentar de novo" liga de novo
                self.salvar()
                return
            cb["sem"] = 0 if mudou else cb["sem"] + 1
            if cb["sem"] >= 3:
                t["ajuste_pendente"] = False
                self.desistir(t, "3 sessões seguidas sem mudar nenhum arquivo")
                return

    def falha(self, t, sig, motivo):
        cb = self.cb[t["issue"]]
        t["tentativas"] += 1
        cb["sig"][sig] = cb["sig"].get(sig, 0) + 1
        self.salvar()
        if t["tentativas"] >= cfg(self.fila, "tentativas_max"):
            cb["parou"] = True
            self.desistir(t, motivo, sig)
        elif cb["sig"][sig] >= 5:
            cb["parou"] = True
            self.desistir(t, "o mesmo erro 5 vezes (%s)" % motivo, sig)

    def tratar(self, t, res, mudou, n):
        issue = t["issue"]
        cb = self.cb.setdefault(issue, {"sem": 0, "sig": {}})
        if res.get("subtype") == "error_max_budget_usd":  # spec 004 R-03: vale como `continuar`, sem tentativa falha
            self.anotar("#%s parou no teto de US$ %g da sessão." % (issue, cfg(self.fila, "teto_usd_sessao")))
        elif res["is_error"] or res["rc"] == 124 or res["status"] is None:
            if res["rc"] == 124 and res.get("repouso_s") and cb.get("repouso", 0) < 3:
                cb["repouso"] = cb.get("repouso", 0) + 1
                self.anotar("A sessão %d da #%s estourou o tempo depois de %d min de repouso da máquina; "
                            "não conta tentativa e roda de novo com o tempo zerado."
                            % (n, issue, round(res["repouso_s"] / 60)))
                return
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
        log = os.path.join(self.tmp, "logs", "verificar-%s-%s.log" % (t["issue"], n))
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
            finally:
                self.matar_grupo(p)
        if rc == 0:
            for arq, lin, n in marcas_divida(self.wt):
                if n == t["issue"]:
                    return False, "dívida aberta: %s:%d" % (arq, lin)
            return True, ""
        linhas = [l for l in ler(log).splitlines() if l.strip()]
        return False, "verificar: " + (linhas[-1][:120] if linhas else "exit %s" % rc)

    # ---- publicacao
    def revisada(self, t):
        """R-08: a tarefa já teve a revisão final: flag `revisao_feita` ou relatório da pr-reviewer da branch."""
        if t.get("revisao_feita") or t.get("pr"):  # PR aberto: o código antigo só publicava depois de revisar
            return True
        b = t.get("branch")
        if not (isinstance(b, str) and b):
            return False
        r = self.git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=self.repo, check=False)
        if r.returncode != 0 or not r.stdout.strip():
            return False
        pasta = os.path.join(r.stdout.strip(), "pr-reviewer")
        pref = b.replace("/", "-") + "-"
        try:
            return any(n.startswith(pref) and re.fullmatch(r"[0-9a-f]{7,40}\.md", n[len(pref):])
                       for n in os.listdir(pasta))
        except OSError:
            return False

    def publicar(self, t, revisar=True):
        issue, branch = t["issue"], t["branch"]
        self.tentou_pub.add(issue)
        if issue in self.pub_noite or self.log_da_noite("publicar-%s" % issue):
            return  # spec 003 R-01: revisão e publicar rodam uma vez por tarefa e noite (os logs valem após reinício)
        self.pub_noite.add(issue)
        if self.aut.get("push_branch") and self.aut.get("abrir_pr"):
            base_pr, ctx = self.contexto_pr(t)
            if revisar and not self.revisada(t):  # R-08: sem nova rodada depois de ajuste ou de revisão ok
                if self.log_da_noite("revisao-%s" % issue):
                    return  # a revisão desta noite já rodou (antes de um reinício): não repete
                prompt = ("/pr-reviewer base=%s %s" % (base_pr, branch)
                          if base_pr != self.fila["base"] else "/pr-reviewer %s" % branch)
                prompt += SUFIXO_REVISOR_OPUS  # spec 004: o Fable está barrado à noite, a revisão é sempre no Opus
                rev = self.sessao(prompt, issue, "revisao-%s" % issue, "revisao", ctx)
                self.wip(issue, "rev")
                if self.checar_parada(rev, issue):
                    return
                if rev["is_error"] or rev["rc"] != 0:
                    t["publicar_pendente"] = True
                    self.salvar()
                    if rev.get("subtype") == "error_max_budget_usd":
                        self.anotar("#%s parou no teto de US$ %g da sessão (revisão); o PR não foi aberto."
                                    % (issue, cfg(self.fila, "teto_usd_sessao")))
                    else:
                        self.anotar("A revisão (/pr-reviewer) da #%s falhou; o PR não foi aberto." % issue)
                    return
                t["revisao_feita"] = True
                self.salvar()
            pub = self.sessao("/modo-noite publicar #%s" % issue, issue, "publicar-%s" % issue, "publicar", ctx)
            self.wip(issue, "pub")
            if self.checar_parada(pub, issue):
                return
            if pub["status"] == "bloqueada":
                t["publicar_pendente"] = True
                self.salvar()
                self.garantir_pendencia_bloqueada(t, pub["log"], pub["resumo"])
                return
            if pub["is_error"] or pub["rc"] != 0:
                t["publicar_pendente"] = True
                self.salvar()
                if pub.get("subtype") == "error_max_budget_usd":
                    self.anotar("#%s parou no teto de US$ %g da sessão (publicar)." % (issue, cfg(self.fila, "teto_usd_sessao")))
                else:
                    self.anotar("A sessão de publicar da #%s falhou; confira o log." % issue)
                return
            t["publicar_pendente"] = False
            m = RE_PR.findall(pub["result"] or "")
            if m:
                t["pr"] = int(m[-1])
                t["pr_base"] = base_pr
            self.salvar()
            if t.get("pr"):
                self.mesclar_abertas()
        elif self.aut.get("push_branch"):
            r = self.git("push", "-u", "origin", branch, check=False)
            if r.returncode != 0:
                self.anotar("O push da branch %s falhou: %s" % (branch, r.stderr.strip()[-300:]))

    # ---- ciclo
    def energia(self):
        """Desliga o suspender-por-inatividade do GNOME só durante a noite; uma unidade auxiliar restaura."""
        try:
            cg = os.environ.get("NOITE_TESTE_CGROUP") or "/proc/self/cgroup"
            noite_un = None
            for lin in ler(cg).splitlines():
                m = RE_UNIDADE_CGROUP.search(lin.strip())
                if m:
                    noite_un = m.group(1)
                    break
            gs = shutil.which("gsettings")
            if not noite_un or not gs:
                return
            aux = noite_un.replace("claude-noite-", "claude-noite-energia-", 1)

            def rodar(argv):
                return subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20)

            try:
                rodar(["systemctl", "--user", "stop", aux])
            except (OSError, subprocess.SubprocessError):
                pass
            orig = {}
            for chave in ("battery", "ac"):
                r = rodar([gs, "get", SCHEMA_ENERGIA, "sleep-inactive-%s-type" % chave])
                if r.returncode != 0 or not r.stdout.strip():
                    print("aviso: não consegui ler a energia do GNOME; o suspender por inatividade segue ligado")
                    return
                orig[chave] = r.stdout.strip().strip("'\"")
            if all(v == "nothing" for v in orig.values()):
                return
            argv = ["systemd-run", "--user", "--collect", "--unit", aux,
                    "-p", "BindsTo=" + noite_un, "-p", "After=" + noite_un,
                    "-p", "Type=oneshot", "-p", "RemainAfterExit=yes"]
            for chave in ("battery", "ac"):
                argv += ["-p", "ExecStop=%s set %s sleep-inactive-%s-type %s" % (gs, SCHEMA_ENERGIA, chave, orig[chave])]
            argv += ["/bin/sh", "-c", "%s set %s sleep-inactive-battery-type nothing && %s set %s "
                     "sleep-inactive-ac-type nothing" % (gs, SCHEMA_ENERGIA, gs, SCHEMA_ENERGIA)]
            r = rodar(argv)
            if r.returncode != 0:
                print("aviso: não consegui desligar o suspender por inatividade: " + r.stderr.strip()[-200:])
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            print("aviso: energia do GNOME não ajustada (%s)" % e)

    def inibir(self):
        for what, aviso in (("sleep:idle:handle-lid-switch", None),
                            ("sleep:idle", "aviso: sem o inibidor da tampa; fechar a tampa vai suspender a máquina")):
            try:
                p = subprocess.Popen(["systemd-inhibit", "--what=" + what, "--why=Claude modo noite",
                                      "sleep", "infinity"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
            except OSError:
                continue
            time.sleep(0.5)
            if p.poll() is None:
                self.filhos.append(p)
                if aviso:
                    print(aviso)
                self.energia()
                return
        print("aviso: não consegui inibir o sono da máquina; ela pode suspender durante a noite")
        self.energia()

    def executar(self):
        self.inibir()
        self.preparar_worktree()
        self.descartar_ajustes_mergeados()
        if self.nova:
            self.enxugar_fila()
            try:
                self.limpar_noite()
            except OSError as e:  # a limpeza nunca derruba a noite
                self.anotar("A limpeza da .noite/ falhou: %s" % e)
        self.religar_prs()
        while not self.parou:
            if self.estourou():
                break
            self.mesclar_abertas()
            t = self.proxima()
            if not t:
                restam = [x for x in self.fila["tarefas"] if x["status"] == "pendente"]
                self.parou = "fila concluída" + (
                    " (restam tarefas pendentes sem dependências prontas)" if restam else "")
                break
            self.processar_seguro(t)

    def finalizar(self, concluida):
        for p in self.filhos:
            self.matar(p)
        try:
            self.varrer()
        except OSError:
            pass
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
        erros = validar_completo(self.fila, self.repo)
        if erros:
            for e in erros:
                err(e)
            return 4
        md = ler(self.md_path)
        m = RE_ID.search(md)
        md_id = m.group(1) if m else None
        marca = os.path.join(self.dir, "noite-inicio.json")
        try:
            ini = json.loads(ler(marca))
        except ValueError:
            ini = {}
        nova = os.path.exists(os.path.join(self.dir, "nova"))
        atual = self.fila.get("noite_atual")
        mesma = (not nova) and bool(atual) and (md_id == atual or (md_id is None and ini.get("noite_id") == atual))
        if not mesma:
            problemas = analisar_md(md)[1]
            if problemas:  # spec 003 R-07: pendência sem resposta não recusa; formato ilegível sim
                err("noite.md com formato ilegível; nada foi rodado:")
                for p in problemas:
                    err("  " + p)
                return 2
            self.noite_id = datetime.datetime.now().strftime("%Y%m%d-%H%M")
        else:
            self.noite_id = atual
        self.nova = not mesma
        os.makedirs(os.path.join(self.tmp, "logs"), exist_ok=True)
        self.gerar_settings_noite(refazer=True)
        for a in avisos_fila(self.fila):
            err("aviso: " + a)
        if mesma and ini.get("noite_id") == self.noite_id:
            self.inicio_epoch = ini["epoch"]
            if ini.get("susp") is not None:
                self.susp_inicio = float(ini["susp"])
        else:
            self.susp_inicio = suspenso_total()
            gravar(marca, json.dumps({"noite_id": self.noite_id, "epoch": self.inicio_epoch,
                                      "susp": self.susp_inicio}))
        gravar(os.path.join(self.dir, "lock"), json.dumps({
            "pid": os.getpid(), "unidade": self.unidade, "noite_id": self.noite_id,
            "inicio": datetime.datetime.fromtimestamp(self.inicio_epoch).isoformat(timespec="seconds")}))
        try:
            os.remove(os.path.join(self.dir, "nova"))
        except FileNotFoundError:
            pass
        falha = None
        try:
            if not mesma:
                self.retomada(md)
                if md.strip():
                    destino = os.path.join(self.dir, "noite-%s.md" % (md_id or "sem-id"))
                    if os.path.exists(destino):
                        destino = destino[:-3] + "-%d.md" % int(time.time())
                    shutil.copy2(self.md_path, destino)
                gravar(self.md_path, "## Pendências (responda no campo Resposta)\n\n" + self.herdadas(md)
                       + "## Detalhe por tarefa\n")
                self.escrever_cabecalho()
                self.fila["noite_atual"] = self.noite_id
                self.salvar()
            self.executar()
        except BaseException as e:  # noqa: BLE001 - qualquer saida precisa limpar o lock
            falha = e
            if isinstance(e, (SystemExit, KeyboardInterrupt)):
                self.parou = "interrompida (SIGTERM)"
            else:
                self.parou = "erro inesperado: %r" % (e,)
        finally:
            self.finalizar(falha is None)
        if falha:
            raise falha
        return 0


def _sigterm(signum, frame):
    raise SystemExit(143)


def main(argv):
    if len(argv) == 3 and argv[1] == "--validar":
        return validar_cli(os.path.realpath(argv[2]))
    if len(argv) == 3 and argv[1] == "--preflight":
        return preflight(os.path.realpath(argv[2]))
    if len(argv) != 2:
        err("uso: noite.py <repo>")
        return 64
    signal.signal(signal.SIGTERM, _sigterm)
    return Noite(argv[1]).rodar()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
