"""Ambiente de teste: repo git temporario com origin bare e ferramentas falsas no PATH."""
import copy
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(AQUI)
NOITE_PY = os.path.join(SKILL, "noite.py")
LAUNCHER = os.path.join(SKILL, "noite")
# spec 004: à noite o prompt do /pr-reviewer sempre leva o sufixo do revisor no Opus
SUFIXO_OPUS = (" (revisor no Opus com esforço médio em qualquer risco: pedido do Gomes de 20/11/2026 para poupar a cota "
               "semanal do Fable; use o code-reviewer com model: opus, com effort: medium)")


def sh(args, cwd, env=None):
    r = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("falhou %s: %s %s" % (args, r.stdout, r.stderr))
    return r.stdout.strip()


def tarefa(issue, titulo=None, verificar="true", **kw):
    t = {
        "issue": issue, "titulo": titulo or "Tarefa %d" % issue,
        "spec": "docs/specs/x.md", "risco": "comum", "verificar": verificar,
        "depende_de": [], "status": "pendente", "tentativas": 0,
        "branch": None, "pr": None, "respostas": [],
    }
    t.update(kw)
    return t


FILA_BASE = {
    "projeto": "proj", "repo": "x/proj", "base": "staging",
    "preparada_em": "2026-11-18T22:40-03:00", "noite_atual": None,
    "teto_noite_horas": 9, "teto_sessao_min": 90, "teto_turnos": 150,
    "tentativas_max": 3,
    "autorizacoes": {"push_branch": False, "abrir_pr": False, "dependencias": [],
                     "areas_sensiveis": [], "advisor_fable": True},
    "tarefas": [],
}


class Ambiente:
    def __init__(self, tarefas=None, autorizacoes=None, **fila_extra):
        self.tmp = tempfile.mkdtemp(prefix="noite-teste-", dir=os.environ.get("TMPDIR"))
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        for nome in os.listdir(os.path.join(AQUI, "falsos")):
            dest = os.path.join(self.bin, nome)
            shutil.copy(os.path.join(AQUI, "falsos", nome), dest)
            os.chmod(dest, os.stat(dest).st_mode | stat.S_IXUSR)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.log = os.path.join(self.tmp, "fake.log")
        self.estado = os.path.join(self.tmp, "fake-estado")
        self.cenario_path = os.path.join(self.tmp, "cenario.json")
        self.origin = os.path.join(self.tmp, "origin.git")
        self.repo = os.path.join(self.tmp, "proj")
        self.wt = os.path.join(self.tmp, "proj-noite")
        env = self.env()
        sh(["git", "init", "-q", "--bare", self.origin], self.tmp, env)
        sh(["git", "symbolic-ref", "HEAD", "refs/heads/staging"], self.origin, env)
        sh(["git", "init", "-q", "-b", "staging", self.repo], self.tmp, env)
        sh(["git", "remote", "add", "origin", self.origin], self.repo, env)
        with open(os.path.join(self.repo, "README.md"), "w") as f:
            f.write("proj\n")
        sh(["git", "add", "-A"], self.repo, env)
        sh(["git", "commit", "-q", "-m", "inicio"], self.repo, env)
        sh(["git", "push", "-q", "-u", "origin", "staging"], self.repo, env)
        os.makedirs(os.path.join(self.repo, "docs"))
        fila = copy.deepcopy(FILA_BASE)
        fila.update(fila_extra)
        if autorizacoes:
            fila["autorizacoes"].update(autorizacoes)
        fila["tarefas"] = tarefas if tarefas is not None else [tarefa(11)]
        self.salvar_fila(fila)
        self.cenario({})

    # --- arquivos
    @property
    def fila_path(self):
        return os.path.join(self.repo, "docs", "noite-fila.json")

    @property
    def md_path(self):
        return os.path.join(self.repo, "docs", "noite.md")

    def salvar_fila(self, fila):
        with open(self.fila_path, "w") as f:
            json.dump(fila, f, indent=2)

    def fila(self):
        return json.load(open(self.fila_path))

    def tar(self, issue):
        for t in self.fila()["tarefas"]:
            if t["issue"] == issue:
                return t
        return None

    def escrever_md(self, texto):
        with open(self.md_path, "w") as f:
            f.write(texto)

    def md(self):
        return open(self.md_path).read() if os.path.exists(self.md_path) else ""

    def cenario(self, d):
        with open(self.cenario_path, "w") as f:
            json.dump(d, f)

    # --- execucao
    def env(self, **extra):
        e = dict(os.environ)
        e["PATH"] = self.bin + os.pathsep + os.environ.get("PATH", "")
        e.update({
            "HOME": self.home, "FAKE_LOG": self.log, "FAKE_STATE": self.estado,
            "NOITE_SCENARIO": self.cenario_path,
            "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@t",
            "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@t",
            "GIT_CONFIG_NOSYSTEM": "1", "PYTHONDONTWRITEBYTECODE": "1",
        })
        e.update(extra)
        return e

    def rodar_py(self, **extra):
        return subprocess.run(["python3", "-I", NOITE_PY, self.repo], cwd=self.repo,
                              env=self.env(**extra), capture_output=True, text=True, timeout=120)

    def iniciar_py(self, **extra):
        return subprocess.Popen(["python3", "-I", NOITE_PY, self.repo], cwd=self.repo,
                                env=self.env(**extra), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def rodar_launcher(self, **extra):
        return subprocess.run(["bash", LAUNCHER, self.repo], cwd=self.repo,
                              env=self.env(**extra), capture_output=True, text=True, timeout=60)

    def registros(self, tool=None):
        if not os.path.exists(self.log):
            return []
        regs = [json.loads(l) for l in open(self.log) if l.strip()]
        return [r for r in regs if tool is None or r["tool"] == tool]

    def sessoes(self, prompt=None):
        r = [x for x in self.registros("claude") if "-p" in x["argv"]]
        return [x for x in r if prompt is None or x["prompt"] == prompt]

    def git(self, *args, cwd=None):
        return sh(["git", *args], cwd or self.repo, self.env())

    def virar_noite(self):
        """Simula a noite seguinte: o rodar_py seguinte reaproveita o mesmo noite_id (mesmo minuto), mas
        sem os logs da noite anterior (spec 003 R-01/R-02 contam sessões pelos logs da noite)."""
        raiz = os.path.join(self.repo, ".noite", "noites")
        for nome in os.listdir(raiz):
            if not nome.endswith("-anterior"):
                os.rename(os.path.join(raiz, nome), os.path.join(raiz, nome + "-anterior"))

    def worktrees(self):
        return self.git("worktree", "list", "--porcelain")

    def fotografia(self):
        """Hash de tudo que o launcher nao pode alterar numa recusa."""
        def h(p):
            return hashlib.sha1(open(p, "rb").read()).hexdigest() if os.path.exists(p) else None
        excl = os.path.join(self.repo, ".git", "info", "exclude")
        return {
            "fila": h(self.fila_path), "md": h(self.md_path), "exclude": h(excl),
            "lock": os.path.exists(os.path.join(self.repo, ".noite", "lock")),
            "noite_dir": os.path.exists(os.path.join(self.repo, ".noite")),
            "wt": os.path.exists(self.wt), "worktrees": self.worktrees(),
        }

    def limpar(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


def md_com(pendencias, noite_id="20261117-2300"):
    """noite.md de uma noite anterior. pendencias: lista de (n, issue, titulo, resposta)."""
    out = ["# Noite de 17/11/2026", "<!-- noite-id: %s -->" % noite_id, "",
           "Início 23:00, fim 06:00. Parou por: fila concluída.", "", "## Resumo", "", "## Pendências (responda no campo Resposta)"]
    for n, issue, titulo, resp in pendencias:
        out += ["### P%d · #%d · %s" % (n, issue, titulo), "Pergunta: arredondar para cima ou para baixo?",
                "Exemplo: 1,5", "Recomendação: cima", "Parado: tudo", "Resposta:" + (" " + resp if resp else ""), ""]
    out += ["## Detalhe por tarefa", ""]
    return "\n".join(out)
