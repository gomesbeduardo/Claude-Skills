#!/usr/bin/env python3
"""PreToolUse (Bash) — portão de PR (GitHub, `gh`) e MR (GitLab, `glab`).

Chamado por pr-revisao.sh. Vale para a sessão principal e para os subagentes. É cinto de
segurança do Claude nesta máquina; proteção de branch no servidor é decisão do responsável (hoje
só a main é protegida: push e merge só de mantenedores).

  criar PR/MR   → corpo no padrão (~/.claude/CLAUDE.md § Commits e PRs): seções Contexto, O que
                  mudou, Como testar, Riscos e Revisão, com o veredito na seção Revisão
                  (`- PR reviewer (Fable): **aprovado**`). "bloqueado" só como rascunho;
                  "dispensado" só em PR/MR sem código (doc, spec, ADR, imagem), e nunca para a main. Flag de corpo ou de base repetida é negada.
  merge         → PR/MR importante só com o rótulo `revisado-por-humano` posto DEPOIS do último
                  commit (no GitLab, também depois do último push, pela hora do servidor).
                  Merge automático de PR importante e `--admin` são negados. Exceção: os repos
                  pessoais de REPOS_PESSOAIS (GitHub) fazem merge sem o rótulo; `--admin` segue negado.
  segurança     → corpo de PR/MR com código (veredito diferente de "dispensado") precisa da linha
                  `- Segurança: **<veredito do revisor-seguranca>**` na seção Revisão.
  prazo do merge→ a conferência do merge decide em PRAZO_MERGE (45 s, só a constante vale, nunca o
                  ambiente do comando); passou disso, nega (o hook que estoura os 60 s libera o comando).
  ajuda         → `--help`/`-h` (puro ou =true) em `pr|mr create|merge` só imprime a ajuda e não é
                  conferido; `--help=false` é conferido. Flag antes do grupo ou do subcomando do gh/glab é
                  negada (esconde o comando); `-R` e ajuda pura passam.
  ambiente      → merge com PATH ou GH_/GLAB_/GITLAB_ mudados no comando é negado (a consulta à forja usa
                  o PATH do hook); git com GIT_CONFIG* no comando é negado e o alias é lido com o ambiente
                  do comando; `--git-dir`/`--work-tree`/GIT_DIR/GIT_WORK_TREE tiram a isenção de /tmp.
  atribuição    → corpo de PR/MR sem linha `Claude-Session:`, link de sessão nem "Generated with
                  [Claude Code", terminando em "Desenvolvido com apoio do Claude Code."; `git commit`
                  (-m, -F -, --trailer) cuja última linha é o trailer exato `Co-Authored-By: Claude
                  <noreply@anthropic.com>` (co-autor Claude = e-mail noreply@anthropic.com), sem
                  Claude-Session. Commit em cwd sob /tmp, /var/tmp ou $TMPDIR do hook é isento; a
                  variável PR_REVISAO_SEM_ISENCAO_TMP=1 no ambiente do hook (não do comando) desliga
                  a isenção e existe para os testes.
  segurança (v) → valor entre ** **: `sem achados` ou `aprovado com ajustes`; `bloqueado` só em
                  rascunho. Linha dentro de comentário HTML não conta.
  rótulo        → o Claude nunca põe nem cria o rótulo (tirar pode). Aprovação (`glab mr
                  approve`, `gh pr review --approve`) é do responsável.
  API/curl      → merge, aprovação, rótulo, escrita de ref/arquivo/commit e proteção de branch
                  pela API são negados; GraphQL com consulta que o portão não lê também.
  git push      → nunca direto em branch protegida (main, master, staging); push numa branch
                  cujo PR/MR já tem o rótulo é negado até tirar o rótulo (a revisão ficaria velha).
                  Se a forja não responde, o push é negado (nunca adivinhado). Antes da forja,
                  o registro de fluxo (REGISTRO, por remoto): "sem" libera, "com" segue para a
                  forja, sem registro nega pedindo `~/.claude/hooks/pr-fluxo com|sem`. O Claude
                  pode registrar (liberado pelo responsável em 12/11/2026).

O comando é separado em comandos simples (operadores, subshell `$( )`, `<( )`, crase, função,
`bash -c`, shell lendo heredoc, here-string ou pipe, `eval`, `env -S`, `timeout`, `xargs`…;
continuação de linha e comentários tratados). Aliases de push do oh-my-zsh e aliases do git
são expandidos. Valor que o hook não consegue resolver (variável desconhecida, `$(...)`) num
ponto sensível é negado, nunca adivinhado. Fica de fora (cinto, não cofre): o que não aparece
no texto do comando — script externo, `source`, `python -c` com subprocess, nome montado
(`$(printf gh)`), `find -exec`, `watch`.

Config por projeto em `.claude/pr-review.json` (globs relativos à raiz; `*` atravessa `/`):
  {"baixoRisco": [...], "sempreImportante": [...], "branchesProtegidas": [...],
   "secoesExtras": [...],   # seções extras do corpo; "Issues" exige citar #N ou "nenhuma issue"
   "semPR": true}           # repo sem fluxo de PR: o push não consulta a forja (rótulo)
"""
import fnmatch
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from datetime import datetime

ROTULO = "revisado-por-humano"
RODAPE_PR = "Desenvolvido com apoio do Claude Code."
TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"
# Repos pessoais no GitHub em que o responsável dispensou o rótulo humano no merge (26/10/2026).
# Só a regra de merge muda: corpo do PR, rótulo, aprovação, API e push seguem iguais.
REPOS_PESSOAIS = {"gomesbeduardo/pop-macos", "gomesbeduardo/claude-skills",
                  "gomesbeduardo/filtro-leads-ia", "gomesbeduardo/leadgate",  # esses dois: 04/11/2026, esteira autônoma
                  "gomesbeduardo/arq_sis_micro-servico"}  # 05/11/2026, a pedido do responsável
# Repos pessoais no GitHub, só com main, em que o responsável dispensou o revisor por agente em
# todo PR para a main, com ou sem código (03/11/2026). Corpo, seções e o veredito **dispensado**
# continuam obrigatórios; o resto do portão (rótulo, merge, push, API) não muda.
DOC_NA_MAIN = {"gomesbeduardo/portfolio"}
SECOES = ["Contexto", "O que mudou", "Como testar", "Riscos", "Revisão"]
VEREDITO = re.compile(r"reviewer[^\n:]*:\s*\*\*(aprovado com ajustes|aprovado|bloqueado|dispensado)\*\*", re.I)
BAIXO = ["*.md", "docs/*", "*.png", "*.jpg", "*.jpeg", "*.gif", "*.svg", "*.webp"]
SEMPRE = ["*CLAUDE.md", "*AGENTS.md", "PRD*", "*/PRD*", "plan*", "docs/specs/*", "docs/adr/*",
          "docs/agents/*", ".claude/*", ".github/*", ".gitlab/*", ".gitlab-ci.yml"]
PROTEGIDAS = ["main", "master", "staging"]
# Repo usa PR/MR? Uma decisão por remoto, gravada pelo script ~/.claude/hooks/pr-fluxo.
REGISTRO = os.path.expanduser("~/.claude/hooks/dados/pr-fluxo.json")
SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
PALAVRAS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!",
            "case", "esac", "in", "for", "select", "function", "coproc"}
SEPARA = set(";&|()\n")
TIMEOUT = 12
PRAZO_MERGE = 45  # a conferência do merge decide em até isto; senão nega
INICIO, PRAZO = time.monotonic(), 45  # abaixo dos 60 s do settings.json
# Aliases e funções de push do oh-my-zsh (plugin git), expandidos para o git de verdade.
OMZ = {
    "gp": ["git", "push"], "gpd": ["git", "push", "--dry-run"], "gpv": ["git", "push", "--verbose"],
    "gpf": ["git", "push", "--force-with-lease", "--force-if-includes"], "gpf!": ["git", "push", "--force"],
    "gpoat": ["git", "push", "origin", "--all"], "gpod": ["git", "push", "origin", "--delete"],
    "gpu": ["git", "push", "upstream"], "gpsup": ["git", "push", "--set-upstream", "origin", "@ATUAL"],
    "gpsupf": ["git", "push", "--set-upstream", "origin", "@ATUAL", "--force-with-lease"],
    "ggpush": ["git", "push", "origin", "@ATUAL"], "ggp": ["git", "push", "origin", "@ARGS"],
    "ggf": ["git", "push", "--force", "origin", "@ARGS"], "ggfl": ["git", "push", "--force-with-lease", "origin", "@ARGS"],
    "ggpnp": ["git", "push", "origin", "@ARGS"],
}
OMZ_RE = r"(?<![\w./-])(?:" + "|".join(sorted((re.escape(k) for k in OMZ), key=len, reverse=True)) + r")(?![\w!-])"
SENSIVEL = re.compile(r"\b(gh|glab)\b|\bgit\b[^\n;&|]*\bpush\b|" + OMZ_RE)
# Dentro de aspas simples, `$` e crase são texto: viram estes caracteres para não serem lidos como subshell.
DOLAR, CRASE = "\ue024", "\ue060"


def restaura(t):
    """Desfaz a troca de aspas simples: o texto vai ser relido como shell ou usado como valor."""
    return t.replace(DOLAR, "$").replace(CRASE, "`") if t else t
ATUAL_SUBST = re.compile(r"^\$\(\s*(git\s+branch\s+--show-current|git\s+rev-parse\s+--abbrev-ref\s+HEAD|git_current_branch)\s*\)$")
GIT_BUILTIN = set("""add am apply archive bisect blame branch bundle cat-file check-ignore checkout cherry-pick
citool clean clone commit commit-tree config count-objects describe diff diff-files diff-index diff-tree
difftool fetch for-each-ref format-patch fsck gc grep hash-object help init log ls-files ls-remote ls-tree
maintenance merge merge-base mergetool mv name-rev notes prune pull push range-diff read-tree rebase reflog
remote repack replace reset restore rev-list rev-parse revert rm shortlog show show-ref sparse-checkout stash
status submodule switch symbolic-ref tag update-index update-ref var version whatchanged worktree write-tree
lfs send-pack""".split())
# Opções que levam valor nos wrappers (o resto é flag sem valor).
WRAPPERS = {
    "command": set(), "builtin": set(), "exec": {"-a"}, "nohup": set(), "time": {"-f", "--format", "-o", "--output"},
    "setsid": set(), "unbuffer": set(), "stdbuf": {"-i", "-o", "-e", "--input", "--output", "--error"},
    "ionice": {"-c", "-n", "--class", "--classdata"}, "nice": {"-n", "--adjustment"},
    "sudo": {"-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-U", "-R", "-T", "--user", "--group", "--chdir", "--prompt", "--host"},
    "doas": {"-u", "-C"}, "chronic": set(), "flock": {"-w", "-E", "--timeout", "--conflict-exit-code"},
}


class Nega(Exception):
    pass


def nega(msg):
    raise Nega(msg)


# ----------------------------------------------------------------------------- utilidades

def roda(args, cwd, timeout=TIMEOUT, env=None):
    """Roda e devolve stdout; None se falhar ou se o prazo global do portão acabou."""
    resta = PRAZO - (time.monotonic() - INICIO)
    if resta < 1:
        return None
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=min(timeout, resta), env=env)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout if r.returncode == 0 else None


def jsons(texto):
    """Lê um ou vários JSON concatenados (saída paginada) e junta listas."""
    dec, i, saida = json.JSONDecoder(), 0, []
    texto = texto or ""
    while i < len(texto):
        while i < len(texto) and texto[i].isspace():
            i += 1
        if i >= len(texto):
            break
        obj, i = dec.raw_decode(texto, i)
        saida.extend(obj if isinstance(obj, list) else [obj])
    return saida


def data(s):
    s = s.strip().replace("Z", "+00:00")
    return datetime.fromisoformat(s)


def nao_literal(v):
    return v is None or "$" in v or "`" in v


def casa(arquivo, padroes):
    return any(fnmatch.fnmatchcase(arquivo, p) for p in padroes)


def config(cwd):
    raiz = (roda(["git", "rev-parse", "--show-toplevel"], cwd) or "").strip()
    cfg = {}
    if raiz:
        try:
            with open(os.path.join(raiz, ".claude", "pr-review.json")) as f:
                cfg = json.load(f)
        except (OSError, ValueError):
            cfg = {}
    return (cfg.get("baixoRisco", BAIXO), cfg.get("sempreImportante", SEMPRE),
            cfg.get("branchesProtegidas", PROTEGIDAS))


def secoes_extras(cwd):
    """Seções extras exigidas no corpo pelo projeto (`secoesExtras` em .claude/pr-review.json)."""
    raiz = (roda(["git", "rev-parse", "--show-toplevel"], cwd) or "").strip()
    if not raiz:
        return []
    caminho = os.path.join(raiz, ".claude", "pr-review.json")
    if not os.path.exists(caminho):
        return []
    try:
        with open(caminho) as f:
            extras = json.load(f).get("secoesExtras", [])
    except (OSError, ValueError, AttributeError) as e:
        nega(f"`.claude/pr-review.json` inválido ({type(e).__name__}). Corrija o arquivo; o portão não libera em silêncio.")
    if not isinstance(extras, list) or not all(isinstance(x, str) and x.strip() for x in extras):
        nega("`secoesExtras` em `.claude/pr-review.json` precisa ser uma lista de nomes de seção (texto). Corrija o arquivo; o portão não libera em silêncio.")
    return extras


def chave_remoto(url):
    """host/dono/repo, minúsculo, sem esquema, usuário, porta nem .git (a mesma conta do pr-fluxo)."""
    u = re.sub(r"^[a-z+]+://", "", url.strip().lower())
    u = re.sub(r"^[^@/]+@", "", u)
    u = re.sub(r"^([^/:]+):\d+/", r"\1/", u)
    u = re.sub(r"^([^/:]+):", r"\1/", u)
    return re.sub(r"\.git/?$", "", u).rstrip("/")


def fluxo_registrado(url):
    """'com', 'sem' ou None, pelo registro de fluxo (REGISTRO)."""
    try:
        with open(REGISTRO) as f:
            reg = json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as e:
        nega(f"Registro de fluxo `{REGISTRO}` ilegível ({type(e).__name__}). Corrija o arquivo; o portão não libera em silêncio.")
    fluxo = (reg.get(chave_remoto(url)) or {}).get("fluxo") if isinstance(reg, dict) else None
    return fluxo if fluxo in ("com", "sem") else None


def sem_pr(cwd):
    """Repo sem fluxo de PR (`semPR: true` em .claude/pr-review.json): o push não consulta a forja."""
    raiz = (roda(["git", "rev-parse", "--show-toplevel"], cwd) or "").strip()
    if not raiz:
        return False
    try:
        with open(os.path.join(raiz, ".claude", "pr-review.json")) as f:
            return json.load(f).get("semPR") is True
    except (OSError, ValueError, AttributeError):
        return False


def importante(arquivos, cwd):
    """Motivo (str) se o conjunto é importante; None se é só doc comum."""
    baixo, sempre, _ = config(cwd)
    if not arquivos:
        return "não foi possível listar os arquivos"
    for f in arquivos:
        if casa(f, sempre):
            return f"toca `{f}` (regra, spec, ADR, plano ou config)"
        if not casa(f, baixo):
            return f"toca `{f}` (código ou config que pode quebrar o sistema)"
    return None


def opcoes(args, com_valor):
    """Separa (flags {nome: [valores]}, posicionais). `com_valor` = nomes que levam valor."""
    flags, pos, i = {}, [], 0
    while i < len(args):
        a = args[i]
        if a == "--":
            pos.extend(args[i + 1:])
            break
        if a.startswith("--") and "=" in a:
            n, v = a.split("=", 1)
            flags.setdefault(n, []).append(v)
        elif re.fullmatch(r"-[A-Za-z]=.*", a, re.S) and a[:2] in com_valor:
            flags.setdefault(a[:2], []).append(a[3:])  # pflag: -X=valor é o valor sem o "="
        elif a in com_valor:
            flags.setdefault(a, []).append(args[i + 1] if i + 1 < len(args) else None)
            i += 1
        elif a.startswith("-") and len(a) > 2 and not a.startswith("--") and a[:2] in com_valor:
            flags.setdefault(a[:2], []).append(a[2:])
        elif re.fullmatch(r"-[A-Za-z]{2,}", a):
            # -xyz = -x -y -z; a primeira que leva valor fica com o resto (ou com o próximo argumento)
            for j, ch in enumerate(a[1:], 1):
                f = "-" + ch
                if f in com_valor:
                    resto_ = a[j + 1:]
                    if resto_:
                        flags.setdefault(f, []).append(resto_)
                    else:
                        flags.setdefault(f, []).append(args[i + 1] if i + 1 < len(args) else None)
                        i += 1
                    break
                flags.setdefault(f, []).append(True)
        elif a.startswith("-") and a != "-":
            flags.setdefault(a, []).append(True)
        else:
            pos.append(a)
        i += 1
    return flags, pos


def valores(flags, *nomes):
    out = []
    for n in nomes:
        out.extend(v for v in flags.get(n, []) if v is not True)
    return out


def tem(flags, *nomes):
    return any(n in flags for n in nomes)


def eh_ajuda(flag):
    """`--help`/`-h` sem valor ou com valor verdadeiro (pflag): `--help=false` roda o comando."""
    n, _, v = flag.partition("=")
    return n in ("--help", "-h") and (not _ or v.lower() in ("true", "t", "1"))


def ativa(flags, *nomes):
    """Flag booleana ligada: sem valor ou com valor verdadeiro (pflag); `--web=false` não liga."""
    return any(v is True or str(v).lower() in ("true", "t", "1") for n in nomes for v in flags.get(n, []))


def pede_ajuda(flags):
    return ativa(flags, "--help", "-h")


def env_mudou(env, nomes=(), prefixos=()):
    """Variáveis de `nomes` ou com `prefixos` que o comando acrescentou, trocou ou (só os prefixos) tirou."""
    def conta(k):
        return k in nomes or k.startswith(tuple(prefixos))
    return sorted({k for k, v in env.items() if conta(k) and os.environ.get(k) != v}
                  | {k for k in os.environ if k.startswith(tuple(prefixos)) and k not in env})


def unico(vals, oque):
    """A forja usa o último valor de flag repetida; o portão exige um só."""
    if len(set(vals)) > 1:
        nega(f"{oque} repetido com valores diferentes ({', '.join(map(str, vals))}). Passe um só, para o portão conferir o mesmo que a forja usa.")
    return vals[0] if vals else None


# ----------------------------------------------------------------------------- separação

ANSI_C = re.compile(r"\$'((?:[^'\\]|\\.)*)'", re.S)
ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"', "e": "\x1b", "E": "\x1b",
           "a": "\a", "b": "\b", "f": "\f", "v": "\v", "?": "?"}
ESC_RE = re.compile(r"\\(x[0-9A-Fa-f]{1,2}|u[0-9A-Fa-f]{1,4}|U[0-9A-Fa-f]{1,8}|[0-7]{1,3}|c.|.)", re.S)
# Corpo em heredoc dentro de "$(cat <<'EOF' ... EOF)": vira texto literal antes da separação.
CAT_HEREDOC = re.compile(r""""?\$\(\s*cat\s*<<-?\s*(['"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n(.*?)\n[ \t]*\2[ \t]*\n?\s*\)"?""", re.S)
HEREDOC_OP = re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
MARCA = re.compile(r"^__HEREDOC(\d+)__$")


def escape(m):
    e = m.group(1)
    if e[0] in "xuU" and len(e) > 1:
        return chr(int(e[1:], 16))
    if e[0] in "01234567":
        return chr(int(e, 8) & 0xFF)
    if e[0] == "c" and len(e) > 1:
        return chr(ord(e[1]) & 0x1F)
    return ESCAPES.get(e, "\\" + e)


def ansi_c(m):
    return shlex.quote(ESC_RE.sub(escape, m.group(1)))


def prepara(texto):
    """Lê o texto como o shell: tira comentários, junta continuação de linha (`\\` + quebra) e
    separa os corpos de heredoc reais (fora de aspas e comentário). Cada heredoc vira o marcador
    `<< __HEREDOCn__` no texto. Devolve (texto, {n: corpo})."""
    out, docs, pend, i, n, q = [], {}, [], 0, len(texto), None
    bt = False  # dentro de `...` (fora de aspas simples)
    while i < n:
        c = texto[i]
        if q == "'":
            out.append(DOLAR if c == "$" else CRASE if c == "`" else c)
            q = None if c == "'" else q
            i += 1
            continue
        if c == "\\" and i + 1 < n:
            if texto[i + 1] == "\n":
                i += 2  # continuação de linha
                continue
            if texto[i + 1] in "$`":
                if bt:  # dentro de `...` o bash desfaz o escape: \` abre crase aninhada, \$ vira $
                    if texto[i + 1] == "`":
                        nega("Crase aninhada (\\` dentro de `...`): o portão não confere o comando de dentro. Use $( ).")
                    out.append("$")
                else:  # \$ e \` são texto, dentro ou fora de aspas duplas
                    out.append(DOLAR if texto[i + 1] == "$" else CRASE)
                i += 2
                continue
            out.append(texto[i:i + 2])
            i += 2
            continue
        if c == "`":
            bt = not bt
        if q == '"':
            out.append(c)
            q = None if c == '"' else q
            i += 1
            continue
        if q is None and (texto.startswith("$((", i) or (texto.startswith("((", i) and (not out or out[-1][-1:] in " \t\n;&|("))):
            j, prof = i + (3 if c == "$" else 2), 2
            while j < n and prof > 0:
                prof += {"(": 1, ")": -1}.get(texto[j], 0)
                j += 1
            out.append(texto[i:j])  # aritmética: `<<` aqui é deslocamento, não heredoc
            i = j
            continue
        if c == "$" and texto.startswith("$'", i):
            m = ANSI_C.match(texto, i)
            if m:  # $'...' vira texto literal já decodificado (com $ e crase protegidos)
                lit = ESC_RE.sub(escape, m.group(1)).split("\x00", 1)[0]  # o bash corta no NUL
                out.append(shlex.quote(lit.replace("$", DOLAR).replace("`", CRASE)))
                i = m.end()
                continue
        if c in "'\"":
            q = c
            out.append(c)
            i += 1
            continue
        if c == "#" and (not out or out[-1][-1:] in " \t\n;&|()"):
            j = texto.find("\n", i)
            i = n if j < 0 else j  # comentário até o fim da linha
            continue
        if texto.startswith("<<", i) and not texto.startswith("<<<", i):
            m = HEREDOC_OP.match(texto, i)
            if m:
                nome = f"__HEREDOC{len(docs) + len(pend)}__"
                pend.append((m.group(3), bool(m.group(1)), nome, not m.group(2)))
                out.append(f"<< {nome} ")
                i = m.end()
                continue
        if c == "\n" and pend:
            out.append(c)
            i += 1
            for delim, tira_tab, nome, expande_corpo in pend:
                corpo = []
                while i < n:
                    j = texto.find("\n", i)
                    j = n if j < 0 else j
                    linha, i = texto[i:j], j + 1
                    if (linha.lstrip("\t") if tira_tab else linha) == delim:
                        break
                    corpo.append(linha)
                docs[int(MARCA.match(nome).group(1))] = ("\n".join(corpo), expande_corpo)
            pend = []
            continue
        out.append(c)
        i += 1
    return "".join(out), docs


def tokens(texto):
    lx = shlex.shlex(texto, posix=True, punctuation_chars=";&|()<>\n")
    lx.whitespace = " \t\r"
    lx.commenters = ""  # comentários já saíram em prepara()
    lx.wordchars += "$%{}+@:,^[]!=~*?#"
    try:
        return list(lx)
    except ValueError:
        nega("Não consegui ler o comando (aspas desbalanceadas). Reescreva o comando para o portão de PR conferir.")


def expande(palavra, env):
    def troca(m):
        nome = m.group(1) or m.group(2)
        return env[nome] if nome in env else m.group(0)
    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)", troca, palavra)


SUBST = re.compile(r"\$\(([^()]*(?:\([^()]*\)[^()]*)*)\)|`([^`]*)`")


def separa(toks, docs):
    """Agrupa os tokens em comandos simples: {w: palavras, entrada: [textos], pipe: bool, extra: [palavras]}."""
    cmds, atual = [], None

    def novo(pipe=False):
        return {"w": [], "entrada": [], "pipe": pipe, "extra": []}

    def fecha(pipe=False):
        nonlocal atual
        if atual and (atual["w"] or atual["entrada"] or atual["extra"]):
            cmds.append(atual)
        atual = novo(pipe)

    atual = novo()
    i = 0
    while i < len(toks):
        t = toks[i]
        prox = toks[i + 1] if i + 1 < len(toks) else ""
        so_pontuacao = t and all(ch in ";&|()<>\n" for ch in t)
        if t == "$" and prox.startswith("("):
            i += 1  # `$(` solto: o `(` abaixo separa
            continue
        if so_pontuacao and ("<" in t or ">" in t) and not t.endswith("("):
            if t[0] in ";|()\n":
                fecha("|" in t)
            alvo = prox
            if t.endswith("<<<"):
                atual["entrada"].append(alvo)
                atual["extra"].append(alvo)
            elif t.endswith("<<") and MARCA.match(alvo):
                corpo, expande_corpo = docs.get(int(MARCA.match(alvo).group(1)), ("", False))
                atual["entrada"].append(corpo)
                if expande_corpo:
                    atual["extra"].append(corpo)  # heredoc sem aspas expande $( )
            else:
                atual["extra"].append(alvo)  # alvo de redirecionamento: só olha subshell dentro
            i += 2
            continue
        if t == "`":
            fecha()  # crase sem aspas: o que está dentro é comando
        elif so_pontuacao:
            fecha(bool(re.search(r"(^|[^|])\|&?$", t)))
        elif t in ("{", "}") or (t in PALAVRAS and not atual["w"]):
            fecha()
        elif t.isdigit() and prox[:1] in ("<", ">"):
            pass  # descritor de arquivo (2>)
        else:
            atual["w"].append(t)
        i += 1
    fecha()
    return cmds


CHDIR = "PR_REVISAO_ENV_CHDIR"  # marca em `env`: um `env -C` abriu o comando


def opcao(argv, valor):
    """Lê a opção em argv[0] como o getopt. Devolve ([(flag, valor)], resto); letra a letra nas curtas."""
    a, achadas = argv[0], []
    if a.startswith("--"):
        if "=" in a:
            return [tuple(a.split("=", 1))], argv[1:]
        if a in valor:
            return [(a, argv[1] if len(argv) > 1 else "")], argv[2:]
        return [(a, None)], argv[1:]
    for i, c in enumerate(a[1:], 2):
        if "-" + c in valor:
            if a[i:]:
                return achadas + [("-" + c, a[i:])], argv[1:]
            return achadas + [("-" + c, argv[1] if len(argv) > 1 else "")], argv[2:]
        achadas.append(("-" + c, None))
    return achadas, argv[1:]


def desembrulha(argv, env):
    """Abre wrappers. Devolve (argv, xargs, shell) — shell = (opções, args) quando é um shell."""
    xargs = False
    while argv:
        b = os.path.basename(argv[0])
        if b in WRAPPERS:
            val, argv = WRAPPERS[b], argv[1:]
            while argv and argv[0].startswith("-") and argv[0] != "-":
                if argv[0] == "--":
                    argv = argv[1:]
                    break
                achadas, argv = opcao(argv, val)
                if b == "sudo" and any(f in ("-D", "--chdir") for f, _ in achadas):
                    env[CHDIR] = "1"  # mesmo efeito de `env -C`
            if b == "flock" and argv:  # arquivo de trava: um posicional antes do comando
                if len(argv) > 2 and argv[1] in ("-c", "--command"):
                    return [], xargs, (["-c"], [argv[2]])
                argv = argv[1:]
        elif b == "env":
            argv = argv[1:]
            while argv:
                a = argv[0]
                if a.startswith("-"):
                    achadas, resto = opcao(argv, ("-C", "-u", "-S", "--chdir", "--unset", "--split-string"))
                    argv = resto
                    for f, v in achadas:
                        if f in ("-C", "--chdir"):
                            env[CHDIR] = "1"  # despacha() nega se o comando for gh/glab
                        elif f in ("-S", "--split-string"):
                            try:
                                argv = shlex.split(restaura(v)) + argv
                            except ValueError:
                                nega("`env -S` com texto que o portão não lê.")
                elif re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", a):
                    k, v = a.split("=", 1)
                    if k != CHDIR:  # a marca do `env -C` não se apaga por atribuição
                        env[k] = v
                    argv = argv[1:]
                else:
                    break
        elif b == "timeout":
            argv = argv[1:]
            while argv and argv[0].startswith("-"):
                argv = opcao(argv, ("-s", "-k", "--signal", "--kill-after"))[1]
            argv = argv[1:]  # duração
        elif b == "xargs":
            argv, xargs = argv[1:], True
            while argv and argv[0].startswith("-"):
                argv = argv[1 + (argv[0] in ("-I", "-n", "-P", "-d", "-L", "-s", "-a", "-E")):]
        elif b in SHELLS:
            ops, args, i, fl = [], [], 0, argv[1:]
            while i < len(fl):
                a = fl[i]
                if a in ("-o", "+o", "-O", "+O", "--rcfile", "--init-file"):
                    i += 2
                    continue
                if a == "--":
                    args = fl[i + 1:]
                    break
                if a[:1] in "-+" and len(a) > 1:
                    ops.append(a)
                    i += 1
                    continue
                args = fl[i:]
                break
            return [], xargs, (ops, args)
        else:
            break
    return argv, xargs, None


def sub_cat(texto):
    """"$(cat <<'EOF' ... EOF)" vira texto literal (aspas simples) ou, sem aspas no delimitador, aspas duplas."""
    return CAT_HEREDOC.sub(lambda m: shlex.quote(m.group(3)) if m.group(1) else
                           '"' + m.group(3).replace("\\", "\\\\").replace('"', '\\"') + '"', texto)


def simples(texto, env, prof=0, todo=None, loc=None):
    """Gera (argv, xargs, env) de cada comando simples, abrindo wrappers e subshells.
    `env` = ambiente exportado (vai para os comandos); `loc` = variáveis do shell (só expandem)."""
    loc = {} if loc is None else loc
    if prof > 8:
        nega("Comando aninhado demais para o portão de PR conferir.")
    texto = sub_cat(texto)
    if todo is None:  # texto inteiro, cru e decodificado ($'..' resolvido), para as checagens de pipe e alias
        todo = texto + "\n" + restaura(prepara(texto)[0])  # Nega aqui sobe: nunca engolir
    limpo, docs = prepara(texto)
    for cmd in separa(tokens(limpo), docs):
        # Substituição de comando dentro de palavras ("$(gh pr merge)" ou `...`), inclusive em redirecionamento.
        for p in cmd["w"] + cmd["extra"]:
            for m in SUBST.finditer(p):
                yield from simples(m.group(1) if m.group(1) is not None else m.group(2), dict(env), prof + 1, todo, dict(loc))
        argv = [expande(p, {**env, **loc}) for p in cmd["w"]]
        pref = {}
        while argv and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", argv[0]):
            n, v = argv[0].split("=", 1)
            pref[n] = v
            argv = argv[1:]
        if not argv:
            # Atribuição solta: variável do shell, não exportada (só muda o ambiente se já era exportada).
            loc.update(pref)
            env.update({k: v for k, v in pref.items() if k in env})
            continue
        cenv = {**env, **pref}  # prefixo vale só para este comando
        argv, xargs, shell = desembrulha(argv, cenv)
        if shell is not None:
            ops, args = shell
            if any("c" in o[1:] for o in ops if o.startswith("-") and not o.startswith("--")):
                if args:
                    yield from simples(restaura(args[0]), dict(cenv), prof + 1, todo)
            elif args and args[0] != "-" and not any("s" in o[1:] for o in ops if o.startswith("-") and not o.startswith("--")):
                pass  # script em arquivo: cinto (o texto não está no comando)
            elif cmd["entrada"]:
                for corpo in cmd["entrada"]:
                    yield from simples(restaura(corpo), dict(cenv), prof + 1, todo)
            elif cmd["pipe"] and SENSIVEL.search(todo):
                nega("Shell lendo comandos de um pipe: o portão de PR não confere o que entra. Rode o comando direto.")
            continue
        if argv and os.path.basename(argv[0]) == "eval":
            yield from simples(restaura(" ".join(argv[1:])), dict(cenv), prof + 1, todo, dict(loc))
            continue
        if argv and argv[0] in ("export", "declare", "typeset", "local", "readonly"):
            for a in argv[1:]:
                if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", a):
                    k, v = a.split("=", 1)
                    loc[k] = v
                    if argv[0] == "export":
                        env[k] = v
                elif argv[0] == "export" and a in loc:
                    env[a] = loc[a]
            continue
        if argv and argv[0] == "alias" and SENSIVEL.search(" ".join(argv[1:])):
            nega("Alias que roda gh/glab/git push esconde o comando do portão. Rode o comando completo.")
        if argv:
            yield argv, xargs, cenv, "\n".join(restaura(e) for e in cmd["entrada"])


# ----------------------------------------------------------------------------- forjas

def tira_repo(args):
    repo, resto, i = None, [], 0
    while i < len(args):
        a = args[i]
        if a in ("-R", "--repo"):
            repo = args[i + 1] if i + 1 < len(args) else None
            i += 2
            continue
        if a.startswith("--repo="):
            repo = a.split("=", 1)[1]
        elif a.startswith("-R") and len(a) > 2:
            repo = a[2:]
        elif re.fullmatch(r"-[A-Za-z]+R.*", a) and a[1] != "R":
            # -dR, -bR…: conforme o subcomando a letra antes do R leva valor ou não (no glab, -d é descrição)
            nega(f"Opção curta combinada com R (`{a}`): o portão não sabe se o R é o repo ou parte de um valor. Passe `-R <repo>` separado.")
        else:
            resto.append(a)
        i += 1
    return repo, resto


def datas_de_push(versoes):
    """Datas das versões do MR que trouxeram commit novo. O GitLab também cria versão quando só
    a base muda (outro MR entrou na branch de destino); se o commit do MR é o mesmo da versão
    anterior, não houve push e o rótulo humano continua valendo."""
    datas, anterior = [], None
    for v in sorted((v for v in versoes if v.get("created_at")), key=lambda v: data(v["created_at"])):
        cabeca = v.get("head_commit_sha")
        if cabeca is None or cabeca != anterior:
            datas.append(v["created_at"])
        anterior = cabeca
    return datas


def checa_rotulo_valores(vals, onde):
    for v in vals:
        if nao_literal(v) or v.startswith("@"):
            nega(f"{onde} com valor que o portão não consegue ler (`{v}`). Use nome de rótulo literal. O rótulo `{ROTULO}` só o responsável põe.")
        if ROTULO in [x.strip() for x in v.split(",")]:
            nega(f"O rótulo `{ROTULO}` é a revisão humana: só o responsável põe, pelo site da forja. O Claude não aplica nem cria esse rótulo. Peça a revisão ao responsável.")


MAX_CORPO = 1024 * 1024


def le(caminho):
    caminho = restaura(caminho)
    if not os.path.isfile(caminho):  # antes do open: FIFO travaria o portão
        if os.path.lexists(caminho):
            nega(f"O corpo do PR/MR precisa vir de um arquivo comum: `{caminho}`.")
        nega(f"Não consegui ler o arquivo do corpo do PR/MR (não existe ou sem permissão): `{caminho}`.")
    try:
        with open(caminho, encoding="utf-8", errors="replace") as f:
            texto = f.read(MAX_CORPO + 1)
    except OSError:
        nega(f"Não consegui ler o arquivo do corpo do PR/MR (não existe ou sem permissão): `{caminho}`.")
    if len(texto) > MAX_CORPO:
        nega(f"Arquivo do corpo do PR/MR grande demais (mais de 1 MiB): `{caminho}`.")
    return texto


MSG_GLOB = "Caminho do corpo do PR/MR com `*`, `?`, `[`, `]`, `{` ou `}`: o shell pode trocar pelo nome de outro arquivo. Use o nome literal."


def corpo_de(flags, nomes_arquivo, nomes_corpo, cwd):
    arqs, corpos = valores(flags, *nomes_arquivo), valores(flags, *nomes_corpo)
    if len(arqs) + len(corpos) > 1:
        nega("Corpo do PR/MR passado mais de uma vez (a forja usa só um). Passe um corpo só.")
    for p in arqs:
        if p == "-":
            nega("Corpo do PR/MR pela entrada padrão não pode ser conferido. Grave o corpo num arquivo e passe o caminho.")
        if nao_literal(p):
            nega(f"Caminho do corpo com variável que o portão não resolve (`{p}`). Use o caminho literal.")
        if re.search(r"[*?\[\]{}]", p):
            nega(MSG_GLOB)
        if p.startswith("~"):
            nega("Caminho do corpo do PR/MR começando com `~`: o portão não sabe se o shell expande. Use caminho relativo à pasta do repo ou absoluto.")
        return le(os.path.join(cwd, p))
    for v in corpos:
        m = re.fullmatch(r"\s*\$\(\s*(?:cat\s+|<\s*)([^\s$`()]+)\s*\)\s*", v or "")
        if m:
            if re.search(r"[*?\[\]{}]", m.group(1)):
                nega(MSG_GLOB)
            return le(os.path.join(cwd, os.path.expanduser(m.group(1))))
        if nao_literal(v):
            nega("Corpo do PR/MR com expansão que o portão não confere (variável ou `$(...)` que não é `$(cat arquivo)`). Grave o corpo num arquivo e use o caminho literal.")
        return v
    return None


def checa_extras(corpo, cwd):
    for s in secoes_extras(cwd):
        m = re.search(rf"^(#{{2,3}})\s+{re.escape(s)}.*?$", corpo, re.M | re.I)
        if m:
            # A seção vai até o próximo título de nível igual ou maior (subtítulos ### ficam dentro de ##).
            resto = corpo[m.end():]
            fim = re.search(rf"^#{{1,{len(m.group(1))}}}\s", resto, re.M)
            conteudo = resto[:fim.start()] if fim else resto
        else:
            conteudo = None
        if m is None:
            nega(f"Corpo do PR/MR incompleto. Falta a seção: ## {s}. Projeto: .claude/pr-review.json (secoesExtras).")
        if s.lower() == "issues" and not re.search(r"#\d+|nenhuma issue", re.sub(r"<!--.*?-->", "", conteudo, flags=re.S), re.I):
            nega('A seção ## Issues precisa citar as issues que o MR fecha, edita ou abre (#N), ou dizer "nenhuma issue afetada". Projeto: .claude/pr-review.json (secoesExtras).')


def checa_corpo(corpo, rascunho):
    falta = [f"## {s}" for s in SECOES if not re.search(rf"^#{{2,3}}\s+{re.escape(s)}", corpo, re.M | re.I)]
    if falta:
        nega(f"Corpo do PR/MR incompleto. Faltam as seções: {', '.join(falta)}. Siga o padrão (~/.claude/CLAUDE.md § Commits e PRs; modelo do projeto em .github/pull_request_template.md ou .gitlab/merge_request_templates/Default.md).")
    m = re.search(r"^#{2,3}\s+Revisão.*?$(.*?)(?=^#{1,3}\s|\Z)", corpo, re.M | re.S | re.I)
    v = VEREDITO.search(m.group(1)) if m else None
    if not v:
        nega("A seção ## Revisão precisa da linha do veredito com UM valor em negrito: `- PR reviewer (Fable): **aprovado**` (ou **aprovado com ajustes**, **bloqueado**, **dispensado**). Rode a revisão final (pr-reviewer com o code-reviewer no Fable em alto risco, no Opus no resto) antes de abrir o PR/MR.")
    linha = m.group(1)[v.start():].split("\n", 1)[0]
    if len({x.lower() for x in re.findall(r"\*\*(aprovado com ajustes|aprovado|bloqueado|dispensado)\*\*", linha, re.I)}) > 1:
        nega("A linha do veredito tem mais de um valor em negrito. Deixe UM só: `- PR reviewer (Fable): **aprovado**`.")
    veredito = v.group(1).lower()
    if veredito == "bloqueado" and not rascunho:
        nega("O revisor final bloqueou este trabalho. Corrija os achados e revise de novo, ou abra como rascunho (--draft) deixando claro que está bloqueado.")
    if veredito != "dispensado":
        sem_comentario = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S)
        seg = re.search(r"^[ \t]*-[ \t]*Segurança:[ \t]*\*\*([^*\n]+)\*\*", sem_comentario, re.M | re.I)
        if not seg:
            nega("Falta a linha `- Segurança: **...**` (veredito do revisor-seguranca) na seção de revisão do PR/MR.")
        valor = seg.group(1).strip().lower()
        if valor not in ("sem achados", "aprovado com ajustes") and not (valor == "bloqueado" and rascunho):
            nega("Valor de Segurança fora do conjunto: use **sem achados** ou **aprovado com ajustes** (**bloqueado** só em rascunho, --draft).")
    checa_atribuicao_corpo(corpo)
    return veredito


def checa_atribuicao_corpo(corpo):
    if re.search(r"^[ \t>*+-]*Claude-Session:|claude\.ai/code/session|Generated with \[?Claude Code", corpo, re.I | re.M):
        nega("O corpo do PR/MR tem a atribuição padrão do Claude Code (Claude-Session, link de sessão ou \"Generated with\"). Tire essas linhas.")
    linhas = corpo.rstrip().splitlines()
    if not linhas or linhas[-1].strip() != RODAPE_PR:
        nega(f"O corpo do PR/MR termina com a linha `{RODAPE_PR}`. Ponha essa linha no fim.")


def checa_create(forja, args, ctx, repo=None):
    cwd, env = ctx["cwd"], ctx["env"]
    if forja == "gh":
        flags, _ = opcoes(args, {"-b", "--body", "-F", "--body-file", "-B", "--base", "-t", "--title", "-l", "--label",
                                 "-T", "--template", "-H", "--head", "-a", "--assignee", "-r", "--reviewer", "-m",
                                 "--milestone", "-p", "--project", "--recover"})
        checa_rotulo_valores(valores(flags, "-l", "--label"), "Rótulo no PR")
        if ativa(flags, "--web", "-w") or pede_ajuda(flags):
            return
        corpo = corpo_de(flags, ["-F", "--body-file"], ["-b", "--body"], cwd)
        rascunho = tem(flags, "--draft", "-d")
        base = unico(valores(flags, "-B", "--base"), "Branch de destino (--base)")
    else:
        flags, _ = opcoes(args, {"-d", "--description", "-t", "--title", "-b", "--target-branch", "-s", "--source-branch",
                                 "-l", "--label", "-a", "--assignee", "--reviewer", "-m", "--milestone", "--target-project",
                                 "-H", "--head", "--description-file"})
        checa_rotulo_valores(valores(flags, "-l", "--label"), "Rótulo no MR")
        if ativa(flags, "--web", "-w") or pede_ajuda(flags):
            return
        corpo = corpo_de(flags, ["--description-file"], ["-d", "--description"], cwd)
        titulo = (valores(flags, "-t", "--title") or [""])[-1] or ""
        rascunho = tem(flags, "--draft", "--wip") or bool(re.match(r"^\s*(draft:|\[draft\]|\(draft\)|wip:)", titulo, re.I))
        base = unico(valores(flags, "-b", "--target-branch"), "Branch de destino (--target-branch)")
    if corpo is None:
        nega("PR/MR sem corpo (ou só com --fill/--template). O corpo precisa do padrão: ## Contexto, ## O que mudou, ## Como testar, ## Riscos e ## Revisão (veredito do pr-reviewer).")
    veredito = checa_corpo(corpo, rascunho)
    checa_extras(corpo, cwd)
    if veredito == "dispensado":
        if nao_literal(base):
            nega("Branch de destino com variável: o portão não confere a dispensa da revisão.")
        if not base:
            if forja == "gh":
                base = (roda(["gh", "repo", "view", "--json", "defaultBranchRef", "-q", ".defaultBranchRef.name"], cwd, env=env) or "").strip()
            else:
                info = jsons(roda(["glab", "repo", "view", "-F", "json"], cwd, env=env) or "")
                base = info[0].get("default_branch", "") if info else ""
        nwo = ""
        if forja == "gh" and base == "main" and not (repo and nao_literal(repo)):
            nwo = (roda(["gh", "repo", "view"] + ([repo] if repo else []) + ["--json", "nameWithOwner", "-q", ".nameWithOwner"], cwd, env=env) or "").strip()
        if nwo.lower() in DOC_NA_MAIN:
            return  # repo sem revisor por decisão do responsável (ver DOC_NA_MAIN)
        if base in ("main", "master") or not base:
            nega(f"PR/MR para `{base or '(branch padrão desconhecida)'}` é sempre importante: a revisão não pode ser dispensada.")
        arqs = (roda(["git", "diff", "--name-only", "-M", f"origin/{base}...HEAD"], cwd) or "").split()
        # Pipeline enxuto (19/10): PR/MR sem código (doc, spec, ADR, plano, CLAUDE.md, imagem)
        # não passa por revisor agente — quem aprova é o responsável, pelo rótulo no merge.
        baixo, _, _ = config(cwd)
        if not arqs:
            nega("Revisão dispensada: não foi possível listar os arquivos do PR/MR para conferir que não há código.")
        codigo = [f for f in arqs if not casa(f, baixo)]
        if codigo:
            nega(f"Revisão dispensada só vale para PR/MR sem código, e este toca `{codigo[0]}`. Rode a revisão final (pr-reviewer) e ponha o veredito no corpo.")


def checa_merge(forja, args, repo, ctx, xargs):
    # Agentes do Paperclip rodam sem isolamento e com a credencial do responsável (01/12/2026):
    # nenhum merge, nem de PR só de doc. O Paperclip passa PAPERCLIP_RUN_ID/AGENT_ID a toda execução.
    if os.environ.get("PAPERCLIP_RUN_ID") or os.environ.get("PAPERCLIP_AGENT_ID"):
        nega("Sessão de agente do Paperclip: merge nunca, nem de PR/MR só de doc. O merge é do responsável.")
    cwd, env = ctx["cwd"], ctx["env"]
    if "PATH" in env and env["PATH"] != os.environ.get("PATH") or env_mudou(env, prefixos=("GH_", "GLAB_", "GITLAB_")):
        nega("Merge com PATH ou variável GH_/GLAB_/GITLAB_ redefinida no comando não passa pelo portão. Rode o merge sem mexer no ambiente.")
    env = dict(env, PATH=os.environ.get("PATH", ""))  # a consulta usa o gh/glab do hook, nunca o do comando
    # vale o prazo que acabar primeiro: o do merge ou o global do portão (que faz roda() devolver None)
    limite = min(time.monotonic() + PRAZO_MERGE, INICIO + PRAZO - 1)
    estourou = f"A conferência do merge passou de {PRAZO_MERGE} s sem resposta da forja. Tente de novo."

    def forja_roda(args, cwd, env=None):
        resta = limite - time.monotonic()
        if resta <= 0:
            nega(estourou)
        saida = roda(args, cwd, timeout=min(TIMEOUT, resta), env=env)
        if saida is None and time.monotonic() >= limite:
            nega(estourou)
        return saida

    if forja == "gh":
        flags, pos = opcoes(args, {"-b", "--body", "-F", "--body-file", "-t", "--subject", "-A", "--author-email", "--match-head-commit"})
        if pede_ajuda(flags):
            return
        auto = tem(flags, "--auto")
        if tem(flags, "--admin"):
            nega("`gh pr merge --admin` passa por cima da proteção de branch no servidor: só o responsável usa.")
    else:
        flags, pos = opcoes(args, {"-m", "--message", "--squash-message", "--sha"})
        if pede_ajuda(flags):
            return
        # No glab recente, --auto-merge vem ligado por padrão: só conta como direto com --auto-merge=false.
        auto = tem(flags, "--when-pipeline-succeeds") or not any(v == "false" for v in flags.get("--auto-merge", []))
    alvo = pos[0] if pos else None
    if alvo is not None and nao_literal(alvo):
        nega(f"Merge com alvo que o portão não resolve (`{alvo}`). Use o número literal do PR/MR.")
    if alvo is None and xargs:
        nega("Merge por xargs: o portão não sabe qual PR/MR é. Use o número literal.")
    extra = ["-R", repo] if repo else []
    datas_push = []
    if forja == "gh":
        out = forja_roda(["gh", "pr", "view"] + ([alvo] if alvo else []) + extra + ["--json", "number,url,baseRefName,labels"], cwd, env=env)
        out = out if out is not None else forja_roda(["gh", "pr", "view"] + ([alvo] if alvo else []) + extra + ["--json", "number,url,baseRefName,labels"], cwd, env=env)  # rede instável: uma nova tentativa
        if out is None:
            nega(f"Não consegui ler o PR (`gh pr view {alvo or ''}`) para conferir a revisão humana. Merge bloqueado até dar para conferir.")
        info = json.loads(out)
        num, base = info["number"], info["baseRefName"]
        rotulos = [l["name"] for l in info.get("labels", [])]
        nwo = re.sub(r"^https://[^/]+/([^/]+/[^/]+)/pull/.*$", r"\1", info["url"])
        if nwo.lower() in REPOS_PESSOAIS:
            return  # repo pessoal: merge sem o rótulo humano (ver REPOS_PESSOAIS)
        fs = forja_roda(["gh", "api", f"repos/{nwo}/pulls/{num}/files", "--paginate", "--jq",
                   ".[] | .filename, (.previous_filename // empty)"], cwd, env=env)
        fs = fs if fs is not None else forja_roda(["gh", "api", f"repos/{nwo}/pulls/{num}/files", "--paginate", "--jq",
                                             ".[] | .filename, (.previous_filename // empty)"], cwd, env=env)  # rede instável
        arqs = sorted(set((fs or "").split("\n")) - {""})
        cheio = fs is None or len(arqs) >= 3000
        commits = forja_roda(["gh", "api", f"repos/{nwo}/pulls/{num}/commits", "--paginate", "--jq", ".[].commit.committer.date"], cwd, env=env)
        eventos = forja_roda(["gh", "api", f"repos/{nwo}/issues/{num}/events", "--paginate", "--jq",
                        f'.[] | select(.event == "labeled" and .label.name == "{ROTULO}") | .created_at'], cwd, env=env)
        datas_commit = (commits or "").split()
        datas_rotulo = (eventos or "").split()
        versoes_ok = True
    else:
        out = forja_roda(["glab", "mr", "view"] + ([alvo] if alvo else []) + extra + ["-F", "json"], cwd, env=env)
        out = out if out is not None else forja_roda(["glab", "mr", "view"] + ([alvo] if alvo else []) + extra + ["-F", "json"], cwd, env=env)  # rede instável: uma nova tentativa
        if out is None:
            nega(f"Não consegui ler o MR (`glab mr view {alvo or ''}`) para conferir a revisão humana. Merge bloqueado até dar para conferir.")
        info = json.loads(out)
        num, base, pid = info["iid"], info["target_branch"], info["project_id"]
        rotulos = list(info.get("labels", []))
        ch = jsons(forja_roda(["glab", "api", f"projects/{pid}/merge_requests/{num}/changes"], cwd, env=env) or "")
        mudancas = ch[0].get("changes", []) if ch else []
        arqs = sorted({p for c in mudancas for p in (c.get("new_path"), c.get("old_path")) if p})
        cheio = not ch or bool(ch[0].get("overflow"))
        commits = forja_roda(["glab", "api", "--paginate", f"projects/{pid}/merge_requests/{num}/commits"], cwd, env=env)
        eventos = forja_roda(["glab", "api", "--paginate", f"projects/{pid}/merge_requests/{num}/resource_label_events"], cwd, env=env)
        versoes = forja_roda(["glab", "api", "--paginate", f"projects/{pid}/merge_requests/{num}/versions"], cwd, env=env)
        datas_commit = [c.get("committed_date") for c in jsons(commits) if c.get("committed_date")] if commits else []
        datas_rotulo = [e["created_at"] for e in jsons(eventos)
                        if e.get("action") == "add" and (e.get("label") or {}).get("name") == ROTULO] if eventos else []
        # Versão do MR = cada push, com a hora do servidor (a data do commit o cliente escolhe).
        datas_push = datas_de_push(jsons(versoes)) if versoes else []
        versoes_ok = versoes is not None
    nome, ref = ("PR", f"#{num}") if forja == "gh" else ("MR", f"!{num}")
    if base in ("main", "master"):
        motivo = f"vai para `{base}` (produção)"
    elif cheio:
        motivo = "não deu para listar todos os arquivos"
    else:
        motivo = importante(arqs, cwd)
        if not motivo:
            return
    if auto:
        dica = "" if forja == "gh" else " No glab, use `--auto-merge=false`."
        nega(f"{nome} {ref} é importante ({motivo}): merge automático não, porque um commit depois da revisão entraria sem ninguém ver. Faça o merge direto depois da revisão humana.{dica}")
    if ROTULO not in rotulos:
        nega(f"{nome} {ref} é importante: {motivo}. Merge só depois da revisão humana: o responsável lê e põe o rótulo `{ROTULO}`. Peça a ele; o Claude não faz esse merge sem o rótulo.")
    if commits is None or eventos is None or not versoes_ok or not datas_rotulo or not datas_commit:
        nega(f"{nome} {ref} tem o rótulo `{ROTULO}`, mas não consegui conferir as datas do rótulo, dos commits e dos pushes. Merge bloqueado até dar para conferir.")
    ultimo = max(map(data, datas_commit + datas_push))
    rotulado = max(map(data, datas_rotulo))
    if ultimo > rotulado:
        nega(f"{nome} {ref} recebeu commit ou push ({ultimo.isoformat()}) depois do rótulo `{ROTULO}` ({rotulado.isoformat()}). A revisão humana não cobre o código novo: o responsável revisa de novo e recoloca o rótulo.")


API_ESCRITA = re.compile(r"(^|/)merges/?$|/git/refs|/contents/|/protection\b|/rulesets|/update-branch|"
                         r"repository/(files|commits|branches)|protected_branches|/push_rule")


def checa_api(forja, args):
    flags, pos = opcoes(args, {"-X", "--method", "-f", "--raw-field", "-F", "--field", "--input", "-H", "--header",
                               "-q", "--jq", "-t", "--template", "--hostname", "--cache", "-p", "--preview"})
    caminho = pos[0] if pos else ""
    metodos = valores(flags, "-X", "--method")
    metodo = metodos[-1] if metodos else None
    campos = valores(flags, "-f", "--raw-field", "-F", "--field")
    entrada = tem(flags, "--input")
    if metodo is not None and nao_literal(metodo):
        nega("Chamada de API com método que o portão não resolve (variável). Use o texto literal.")
    if metodo is None:
        metodo = "POST" if (campos or entrada) else "GET"
    metodo = metodo.upper()
    if metodo != "GET" and (nao_literal(caminho) or len(pos) > 1):
        nega("Escrita pela API com caminho que o portão não resolve (variável ou argumento a mais). Use o caminho literal.")
    junto = " ".join([caminho] + campos)
    if caminho.strip("/") == "graphql":
        q = " ".join(campos)
        if entrada or any(c.split("=", 1)[-1].startswith("@") for c in campos) or nao_literal(q):
            nega("GraphQL com consulta em arquivo, variável ou `$(...)`: o portão não confere. Escreva a consulta literal ou use o comando gh/glab próprio.")
        if re.search(r"mutation", q, re.I) and re.search(r"merge|label|approve|review|ref\b|refs|commit|protection", q, re.I):
            nega("Mutação GraphQL de merge, rótulo, aprovação, ref ou proteção é negada: passe pelo gh/glab, que o portão confere.")
        return
    if metodo == "GET":
        return
    if re.search(r"(pulls|merge_requests)/[^/]+/merge\b", caminho):
        nega("Merge pela API não passa pelo portão de revisão. Use `gh pr merge` / `glab mr merge`, que conferem o rótulo.")
    if re.search(r"merge_requests/[^/]+/(approve|unapprove)", caminho) or re.search(r"pulls/[^/]+/reviews", caminho):
        nega("Aprovação pela API é do responsável, não do Claude.")
    if API_ESCRITA.search(caminho):
        nega("Escrita de branch, ref, arquivo, commit ou proteção pela API negada: equivale a push sem PR/MR. Use `git push` na sua branch e abra o PR/MR.")
    if re.search(r"labels", caminho) or re.search(r"labels|add_labels", junto):
        if entrada or nao_literal(junto) or ROTULO in junto or any(c.split("=", 1)[-1].startswith("@") for c in campos):
            nega(f"Rótulo pela API negado: o rótulo `{ROTULO}` só o responsável põe, e valor por arquivo ou variável o portão não confere.")


def grupo_e_sub(a):
    """(grupo, sub, resto) de `a` (sem -R). None = ajuda pura, nada a conferir. Outra flag antes do grupo
    ou do sub é negada: esconderia o comando do portão."""
    if a == ["--version"]:
        return None
    for i in (0, 1):
        if i < len(a) and a[i].startswith("-") and not (i == 1 and a[0] == "api"):
            if eh_ajuda(a[i]):
                return None
            nega("Flag antes do subcomando esconde o comando do portão. Ponha as flags depois do subcomando (ex.: gh pr merge 1 --squash).")
    return a[0], (a[1] if len(a) > 1 else ""), a[2:]


def checa_gh(argv, ctx, xargs):
    repo, a = tira_repo(argv[1:])
    if not a or (pos := grupo_e_sub(a)) is None:
        return
    grupo, sub, resto = pos
    if grupo == "pr" and sub in ("create", "new"):
        checa_create("gh", resto, ctx, repo)
    elif grupo == "pr" and sub == "merge":
        checa_merge("gh", resto, repo, ctx, xargs)
    elif grupo in ("pr", "issue") and sub == "edit":
        fl, _ = opcoes(resto, {"--add-label", "--remove-label", "-b", "--body", "-t", "--title", "-F", "--body-file", "-B", "--base",
                               "--add-assignee", "--remove-assignee", "--add-reviewer", "--remove-reviewer", "--add-project",
                               "--remove-project", "-m", "--milestone"})
        checa_rotulo_valores(valores(fl, "--add-label"), "Rótulo")
    elif grupo == "issue" and sub in ("create", "new"):
        fl, _ = opcoes(resto, {"-l", "--label", "-b", "--body", "-t", "--title", "-F", "--body-file", "-a", "--assignee", "-m", "--milestone", "-p", "--project"})
        checa_rotulo_valores(valores(fl, "-l", "--label"), "Rótulo")
    elif grupo == "pr" and sub == "review":
        fl, _ = opcoes(resto, {"-b", "--body", "-F", "--body-file"})
        if tem(fl, "-a", "--approve"):
            nega("Aprovar PR é do responsável, não do Claude.")
    elif grupo == "label" and sub in ("create", "edit", "clone"):
        if sub == "clone":
            nega("`gh label clone` copia rótulos de outro repo, inclusive o de revisão humana. Crie só os rótulos de que precisa, um a um.")
        fl, pos = opcoes(resto, {"-n", "--name", "-c", "--color", "-d", "--description"})
        checa_rotulo_valores(pos[:1] + valores(fl, "-n", "--name"), "Rótulo")
    elif grupo == "api":
        checa_api("gh", a[1:])
    elif grupo == "alias" and sub in ("set", "import"):
        nega("Criar alias do gh pode esconder um merge ou um rótulo do portão. Rode o comando completo.")


def checa_glab(argv, ctx, xargs):
    repo, a = tira_repo(argv[1:])
    if not a or (pos := grupo_e_sub(a)) is None:
        return
    grupo, sub, resto = pos
    if grupo == "mr" and sub in ("create", "new"):
        checa_create("glab", resto, ctx)
    elif grupo == "mr" and sub in ("merge", "accept"):
        checa_merge("glab", resto, repo, ctx, xargs)
    elif grupo == "mr" and sub in ("approve",):
        nega("Aprovar MR é do responsável, não do Claude (o GitLab deixa aprovar o próprio MR).")
    elif grupo in ("mr", "issue") and sub in ("update", "create", "new"):
        fl, _ = opcoes(resto, {"-l", "--label", "-u", "--unlabel", "-d", "--description", "-t", "--title", "-a", "--assignee",
                               "--reviewer", "-m", "--milestone", "-b", "--target-branch", "-s", "--source-branch"})
        checa_rotulo_valores(valores(fl, "-l", "--label"), "Rótulo")
    elif grupo == "label" and sub in ("create", "new", "edit", "update"):
        fl, pos = opcoes(resto, {"-n", "--name", "-c", "--color", "-d", "--description", "--new-name"})
        checa_rotulo_valores(valores(fl, "-n", "--name", "--new-name"), "Rótulo")
    elif grupo == "api":
        checa_api("glab", a[1:])
    elif grupo == "alias" and sub in ("set",):
        nega("Criar alias do glab pode esconder um merge ou um rótulo do portão. Rode o comando completo.")


def git_sub(argv, ctx, prof=0):
    """Acha o subcomando do git (depois de -C, -c, --git-dir…), expandindo alias. Devolve (sub, resto, cwd)."""
    a, cwd, i, aliases = argv[1:], ctx["cwd"], 0, {}
    while i < len(a):
        x = a[i]
        if x == "-C" and i + 1 < len(a):
            cwd = os.path.join(cwd, os.path.expanduser(a[i + 1]))
            i += 2
        elif x == "-c" and i + 1 < len(a):
            kv = a[i + 1]
            if kv.lower().startswith("alias.") and "=" in kv:
                k, v = kv.split("=", 1)
                aliases[k[6:].lower()] = v
            i += 2
        elif x in ("--git-dir", "--work-tree", "--namespace", "--config-env", "--exec-path", "--super-prefix") :
            i += 2
        elif x.startswith("-"):
            i += 1
        else:
            break
    if i >= len(a):
        return None, [], cwd
    sub, resto = a[i], a[i + 1:]
    if prof < 4 and sub not in GIT_BUILTIN:
        v = aliases.get(sub.lower())
        if v is None:
            v = (roda(["git", "config", "--get", f"alias.{sub}"], cwd, env=ctx["env"]) or "").strip() or None
        if v is not None:
            if v.startswith("!"):
                return "!", [v[1:]] + resto, cwd
            try:
                return git_sub(["git"] + shlex.split(v) + resto, dict(ctx, cwd=cwd), prof + 1)
            except ValueError:
                nega(f"Alias do git `{sub}` que o portão não lê. Rode o comando completo.")
    return sub, resto, cwd


def branch_atual(cwd):
    return (roda(["git", "branch", "--show-current"], cwd) or "").strip()


def remoto_forja(url):
    """'gh', 'glab' ou None (remoto local, sem forja)."""
    if "github.com" in url:
        return "gh"
    if re.match(r"^(https?|ssh|git)://", url) or re.match(r"^[^/\s]+@[^/\s:]+:", url):
        return "glab"
    return None


def checa_push(resto, cwd, ctx):
    flags, pos = opcoes(resto, {"-o", "--push-option", "--receive-pack", "--exec"})
    _, _, protegidas = config(cwd)
    if tem(flags, "--all", "--mirror", "--branches"):
        nega("Push de todas as branches (--all/--mirror) negado: inclui as protegidas. Suba a sua branch pelo nome.")
    repo_flag = valores(flags, "--repo")
    if repo_flag:
        remoto, refspecs = repo_flag[-1], pos
    else:
        remoto, refspecs = (pos[0] if pos else "origin"), pos[1:]
    if tem(flags, "--tags") and not refspecs:
        return
    atual = None
    resolvidos = []
    for r in refspecs:
        if r == "@ATUAL" or ATUAL_SUBST.match(r):
            atual = atual if atual is not None else branch_atual(cwd)
            resolvidos.append(atual)
        else:
            resolvidos.append(r)
    if nao_literal(remoto) or any(nao_literal(r) for r in resolvidos):
        nega("git push com remoto ou branch que o portão não resolve (variável ou `$(...)`). Use os nomes literais.")
    destinos = []
    if not resolvidos:
        alvo = (roda(["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{push}"], cwd) or "").strip()
        alvo = alvo.split("/", 1)[1] if "/" in alvo else ""
        destinos = [alvo or branch_atual(cwd)]
        if not destinos[0]:
            nega("Não consegui saber para qual branch vai este `git push` (sem refspec e sem branch atual). Diga o destino: `git push origin <sua-branch>`.")
    for r in resolvidos:
        r = r.lstrip("+")
        if r.startswith("refs/tags/") or r == "--tags":
            continue
        dst = r.split(":", 1)[1] if ":" in r else r
        if dst in ("HEAD", "@"):
            dst = branch_atual(cwd)
            if not dst:
                nega("Não consegui ler a branch atual para conferir o destino do push. Use o nome da branch.")
        elif not dst:
            dst = r.split(":", 1)[0]
        if "*" in dst:
            nega("git push com refspec curinga (`*`) negado: pode incluir branch protegida. Suba a sua branch pelo nome.")
        destinos.append(re.sub(r"^(refs/)?heads/", "", dst))
    destinos = [d for d in destinos if d]
    for d in destinos:
        if d in protegidas:
            nega(f"Push direto em `{d}` negado: é branch protegida ({', '.join(protegidas)}). O trabalho vai numa branch própria e entra por PR/MR. Projeto que precisa de outra lista: `branchesProtegidas` em .claude/pr-review.json.")
    if not destinos or tem(flags, "--dry-run", "-n"):
        return
    url = roda(["git", "remote", "get-url", remoto], cwd)
    if url is None:
        if not re.search(r"[:/]", remoto):
            nega(f"Não consegui ler o endereço do remoto `{remoto}` para conferir o push. Tente de novo.")
        url = remoto
    url = url.strip()
    forja = remoto_forja(url)
    if forja is None:
        return
    fluxo = "sem" if sem_pr(cwd) else fluxo_registrado(url)
    if fluxo == "sem":
        return
    if fluxo is None:
        nega(f"O repo `{chave_remoto(url)}` ainda não tem registro de fluxo. Registre, na pasta do repo, com `~/.claude/hooks/pr-fluxo com` (usa PR/MR: há PR/MR na forja ou branch protegida) ou `~/.claude/hooks/pr-fluxo sem` (push direto, sem PR/MR). Na dúvida, `com`, e avise o responsável do registro feito.")
    env = ctx["env"]
    if forja == "gh":
        out = roda(["gh", "pr", "list", "--state", "open", "-L", "300", "--json", "number,labels,headRefName"], cwd, timeout=10, env=env)
        abertos = [(p["number"], p.get("headRefName"), [l["name"] for l in p["labels"]]) for p in (json.loads(out) if out else [])]
        comando = "gh pr edit {n} --remove-label " + ROTULO
    else:
        out = roda(["glab", "mr", "list", "-F", "json", "--per-page", "100"], cwd, timeout=10, env=env)
        abertos = [(p["iid"], p.get("source_branch"), p.get("labels", [])) for p in (jsons(out) if out else [])]
        comando = "glab mr update {n} --unlabel " + ROTULO
    if out is None:
        falta = "" if shutil.which(forja) else f" (`{forja}` não está instalado)"
        nega(f"Não consegui conferir na forja{falta} se a branch `{', '.join(destinos)}` tem PR/MR com o rótulo `{ROTULO}`. Push bloqueado até dar para conferir: confira o login (`{forja} auth status`) e tente de novo.")
    for n, head, rot in abertos:
        if head in destinos and ROTULO in rot:
            nega(f"A branch `{head}` tem PR/MR {n} com o rótulo `{ROTULO}`: um commit novo deixaria a revisão humana velha. Tire o rótulo antes (`{comando.format(n=n)}`), suba o commit e peça ao responsável para revisar de novo.")


def checa_curl(argv):
    junto = " ".join(argv[1:])
    if re.search(r"api\.github\.com|/api/v[34]/|/graphql", junto) and re.search(r"merge|labels|approve|mutation|git/refs|contents|repository/(files|commits)", junto, re.I):
        nega("Chamada direta à API da forja (curl/wget) para merge, rótulo, aprovação ou escrita de branch é negada: passe pelo gh/glab, que o portão confere.")


def checa_git(argv, ctx, prof=0):
    if env_mudou(ctx["env"], prefixos=("GIT_CONFIG",)):
        nega("Variável GIT_CONFIG_* no comando pode esconder um alias do portão. Rode o git sem ela.")
    sub, resto, cwd = git_sub(argv, ctx)
    if sub == "!":
        for a2, x2, _, in2 in simples(restaura(" ".join([resto[0]] + [shlex.quote(r) for r in resto[1:]])), dict(ctx["env"]), 1):
            despacha(a2, dict(ctx, cwd=cwd, stdin=in2), x2, prof + 1)
    elif sub == "push":
        checa_push(resto, cwd, ctx)
    elif sub == "commit":
        externo = env_mudou(ctx["env"], nomes=("GIT_DIR", "GIT_WORK_TREE")) or any(
            x.split("=", 1)[0] in ("--git-dir", "--work-tree") for x in argv[1:])
        checa_commit(resto, ctx.get("stdin", ""), cwd, externo)


def em_repo_temporario(cwd):
    """Isenção de repo temporário; só o ambiente do hook conta (nunca o do comando)."""
    if os.environ.get("PR_REVISAO_SEM_ISENCAO_TMP"):
        return False
    raizes = ["/tmp", "/var/tmp"] + ([os.environ["TMPDIR"]] if os.environ.get("TMPDIR") else [])
    real = os.path.realpath(cwd)
    return any(real == r or real.startswith(r.rstrip("/") + "/") for r in map(os.path.realpath, raizes))


def checa_commit(resto, stdin, cwd, repo_externo=False):
    """Só confere mensagem legível no comando (-m, ou -F - com heredoc); o resto passa.
    `repo_externo` (--git-dir, --work-tree, GIT_DIR, GIT_WORK_TREE): o repo não é o do cwd, sem isenção."""
    if not repo_externo and em_repo_temporario(cwd):
        return
    flags, _ = opcoes(resto, {"-m", "--message", "-F", "--file", "-C", "-c", "--reuse-message", "--reedit-message",
                              "--fixup", "--squash", "--author", "--date", "-t", "--template", "--cleanup", "--trailer"})
    if tem(flags, "-C", "-c", "--reuse-message", "--reedit-message", "--fixup", "--squash", "--no-edit"):
        return
    partes = [v for v in valores(flags, "-m", "--message") if not nao_literal(v)]
    arqs = valores(flags, "-F", "--file")
    if arqs == ["-"]:
        partes.append(stdin)
    elif arqs or not partes:
        return
    msg = "\n".join(partes + valores(flags, "--trailer"))  # o git põe os --trailer no fim da mensagem
    if re.search(r"Claude-Session:", msg, re.I):
        nega("A mensagem do commit tem `Claude-Session:`. O commit termina só com `" + TRAILER + "`.")
    if re.search(r"Generated with \[?Claude Code", msg, re.I):
        nega("A mensagem do commit tem a atribuição \"Generated with Claude Code\". O commit termina só com `" + TRAILER + "`.")
    linhas = [l.strip() for l in msg.splitlines() if l.strip()]
    if any(re.match(r"co-authored-by:.*<noreply@anthropic\.com>", l, re.I) and l != TRAILER for l in linhas):
        nega("Trailer Co-Authored-By do Claude fora do padrão. Use exatamente `" + TRAILER + "`.")
    if not linhas or linhas[-1] != TRAILER:
        nega("A mensagem do commit precisa terminar com o trailer `" + TRAILER + "`.")


def despacha(argv, ctx, xargs, prof=0):
    if prof > 4:
        nega("Comando aninhado demais para o portão de PR conferir.")
    b = os.path.basename(argv[0].lstrip("="))  # `=gh` do zsh
    if b in OMZ:
        modelo, args = OMZ[b], argv[1:]
        novo = []
        for p in modelo:
            if p == "@ARGS":
                novo.extend(args or ["@ATUAL"])
                args = []
            else:
                novo.append(p)
        argv, b = novo + args, "git"
    if b in ("cd", "pushd") and len(argv) > 1 and not nao_literal(argv[1]):
        ctx["cwd"] = os.path.normpath(os.path.join(ctx["cwd"], os.path.expanduser(argv[1])))
    elif b in ("gh", "glab"):
        if ctx["env"].pop(CHDIR, None):
            nega("Comando de forja com `env -C`/`--chdir`: o portão confere o corpo e o repo pela pasta da sessão e não acompanha a troca de pasta. Rode da pasta do repo, sem `env -C`.")
        (checa_gh if b == "gh" else checa_glab)(argv, ctx, xargs)
    elif b == "git":
        checa_git(argv, ctx, prof)
    elif b in ("curl", "wget", "http", "https"):
        checa_curl(argv)


def avalia(cmd, cwd):
    ctx = {"cwd": cwd, "env": dict(os.environ)}
    for argv, xargs, env, stdin in simples(cmd, ctx["env"]):
        ctx["env"], ctx["stdin"] = env, stdin
        despacha(argv, ctx, xargs)


def main():
    try:
        dados = json.load(sys.stdin)
    except ValueError:
        return
    cmd = (dados.get("tool_input") or {}).get("command") or ""
    cwd = dados.get("cwd") or os.getcwd()
    if not os.path.isdir(cwd):
        cwd = os.getcwd()
    # Pré-filtro barato: sem aspas e barras (pega `g""h`, `g\\h`); com `$` ou crase sempre confere.
    if not re.search(r"\b(gh|glab|git|curl|wget|http|https|eval|bash|sh|zsh|dash|ksh|xargs|env|alias)\b|[$`]|" + OMZ_RE,
                     re.sub(r"[\"'\\]", "", cmd)):
        return
    try:
        avalia(cmd, cwd)
    except Nega as e:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": str(e)}}, ensure_ascii=False))
    except Exception as e:  # erro do portão: fecha só o que é sensível
        if re.search(r"\b(gh|glab)\b.*\b(merge|create|new|label|api|approve|edit|update)\b|\bgit\b.*\bpush\b|\bcurl\b|" + OMZ_RE, cmd, re.S):
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": f"Erro interno do portão de PR ({type(e).__name__}: {e}). Comando sensível bloqueado; avise o responsável."}},
                             ensure_ascii=False))


if __name__ == "__main__":
    main()
