import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "pr-revisao.py"
FINAL = "Desenvolvido com apoio do Claude Code."
TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"
CORPO = (
    "## Contexto\nx\n\n## O que mudou\nx\n\n## Como testar\nx\n\n## Riscos\nx\n\n"
    "## Revisão\n- PR reviewer (Opus): **aprovado**\n- Segurança: **sem achados**\n\n"
)
SEM_SEGURANCA = CORPO.replace("- Segurança: **sem achados**\n", "")
DISPENSADO = SEM_SEGURANCA.replace("**aprovado**", "**dispensado**")


def roda(cmd, cwd, isencao_tmp=False):
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd})
    env = dict(os.environ)
    if not isencao_tmp:  # repos de teste ficam em /tmp: sem isto o commit seria isento da conferência
        env["PR_REVISAO_SEM_ISENCAO_TMP"] = "1"
    p = subprocess.run([sys.executable, "-I", str(HOOK)], input=entrada,
                       capture_output=True, text=True, timeout=30, env=env)
    return p.returncode, p.stdout


class RepoGitMixin:
    """Repo git temporário e helpers de decisão, compartilhados pelas classes de teste."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.cwd = cls._tmp.name
        subprocess.run(["git", "init", "-q", cls.cwd], check=True)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def decide(self, cmd):
        code, out = roda(cmd, self.cwd)
        self.assertEqual(code, 0)
        return json.loads(out)["hookSpecificOutput"] if out.strip() else None

    def assert_allow(self, cmd):
        self.assertIsNone(self.decide(cmd))

    def assert_deny(self, cmd, trecho=None):
        d = self.decide(cmd)
        self.assertIsNotNone(d, "esperava deny, veio allow")
        self.assertEqual(d["permissionDecision"], "deny")
        if trecho:
            self.assertIn(trecho, d["permissionDecisionReason"])

    def pr(self, corpo):
        return f"gh pr create --title 'feat: x' --body '{corpo}'"


class PrRevisaoAtribuicaoTest(RepoGitMixin, unittest.TestCase):
    # PR/MR
    def test_01_corpo_valido(self):
        self.assert_allow(self.pr(CORPO + FINAL))

    def test_02_corpo_com_claude_session(self):
        self.assert_deny(self.pr(CORPO + "Claude-Session: https://claude.ai/code/session_01ABC\n" + FINAL),
                         "Claude-Session")

    def test_03_corpo_generated_with(self):
        self.assert_deny(self.pr(CORPO + "🤖 Generated with [Claude Code](https://claude.com/claude-code)"),
                         "Generated with")

    def test_04_corpo_sem_linha_final(self):
        self.assert_deny(self.pr(CORPO.rstrip()), FINAL)

    # git commit
    def test_05_commit_com_trailer(self):
        self.assert_allow(f'git commit -m "fix: x" -m "{TRAILER}"')

    def test_06_commit_heredoc_trailer_com_versao(self):
        cmd = ("git commit -F - <<'EOF'\nfix: x\n\n"
               "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nEOF")
        self.assert_deny(cmd, "Co-Authored-By")

    def test_07_commit_com_claude_session(self):
        self.assert_deny(f'git commit -m "fix: x" -m "{TRAILER}" '
                         '-m "Claude-Session: https://claude.ai/code/session_01ABC"', "Claude-Session")

    def test_08_commit_sem_trailer(self):
        self.assert_deny('git commit -m "fix: x"', "Co-Authored-By")

    def test_09_commit_amend_no_edit(self):
        self.assert_allow("git commit --amend --no-edit")

    def test_10_commit_coautor_humano(self):
        self.assert_allow(f'git commit -m "fix: x" -m "Co-Authored-By: Ana <ana@example.com>" -m "{TRAILER}"')

    def test_11_commit_cat_heredoc(self):
        cmd = f"git commit -m \"$(cat <<'EOF'\nfix: x\n\n{TRAILER}\nEOF\n)\""
        self.assert_allow(cmd)


if __name__ == "__main__":
    unittest.main()


class PrRevisaoSegurancaEAjudaTest(RepoGitMixin, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
        (Path(cls.cwd) / "a.txt").write_text("a")
        subprocess.run(["git", "-C", cls.cwd, "add", "a.txt"], check=True)
        subprocess.run(g[:1] + ["-C", cls.cwd] + g[1:] + ["commit", "-q", "-m", "a"], check=True)
        subprocess.run(["git", "-C", cls.cwd, "update-ref", "refs/remotes/origin/feat", "HEAD"], check=True)
        (Path(cls.cwd) / "nota.md").write_text("n")
        subprocess.run(["git", "-C", cls.cwd, "add", "nota.md"], check=True)
        subprocess.run(g[:1] + ["-C", cls.cwd] + g[1:] + ["commit", "-q", "-m", "n"], check=True)

    def test_10_sem_linha_de_seguranca(self):
        self.assert_deny(self.pr(SEM_SEGURANCA + FINAL), "Falta a linha `- Segurança: **...**`")

    def test_11_com_linha_de_seguranca(self):
        self.assert_allow(self.pr(CORPO + FINAL))

    def test_12_dispensado_sem_codigo_nao_exige_seguranca(self):
        self.assert_allow(f"gh pr create --base feat --title 'docs: x' --body '{DISPENSADO}{FINAL}'")

    def test_13_ajuda_nao_e_pr_sem_corpo(self):
        for cmd in ("glab mr create --help", "gh pr create --help", "gh pr create -h", "gh pr merge --help"):
            with self.subTest(cmd=cmd):
                self.assert_allow(cmd)


def carrega_modulo():
    spec = importlib.util.spec_from_file_location("pr_revisao_mod", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class PrRevisaoPrazoMergeTest(unittest.TestCase):
    CTX = {"cwd": "/", "env": {}}

    def test_14_forja_lenta_nega_dentro_do_prazo(self):
        mod = carrega_modulo()
        mod.PRAZO_MERGE = 2
        mod.roda = lambda *a, **k: time.sleep(3)  # bloqueia além do prazo e devolve None
        t0 = time.monotonic()
        with self.assertRaises(mod.Nega) as c:
            mod.checa_merge("gh", ["5"], None, self.CTX, False)
        self.assertLess(time.monotonic() - t0, 4)
        self.assertIn("passou de 2 s sem resposta da forja", str(c.exception))

    def test_15_forja_rapida_mantem_decisao(self):
        mod = carrega_modulo()
        info = json.dumps({"number": 5, "url": "https://github.com/acme/app/pull/5", "baseRefName": "main", "labels": []})

        def forja(args, *a, **k):
            return info if args[:3] == ["gh", "pr", "view"] else ""

        mod.roda = forja
        with self.assertRaises(mod.Nega) as c:
            mod.checa_merge("gh", ["5"], None, self.CTX, False)
        self.assertIn("Merge só depois da revisão humana", str(c.exception))
        info_pessoal = info.replace("acme/app", "gomesbeduardo/claude-skills")
        mod.roda = lambda args, *a, **k: info_pessoal
        self.assertIsNone(mod.checa_merge("gh", ["5"], None, self.CTX, False))

    def test_16_ambiente_do_comando_nao_muda_o_prazo(self):
        mod = carrega_modulo()
        mod.roda = lambda *a, **k: None
        with self.assertRaises(mod.Nega):
            mod.checa_merge("gh", ["5"], None, {"cwd": "/", "env": {"PRAZO_MERGE": "999"}}, False)
        self.assertEqual(mod.PRAZO_MERGE, 45)

    def test_17_prazo_global_esgotado_nega_em_vez_de_decidir_sem_dados(self):
        mod = carrega_modulo()
        mod.INICIO = time.monotonic() - mod.PRAZO  # o prazo global do portão já acabou: roda() devolve None
        with self.assertRaises(mod.Nega) as c:
            mod.checa_merge("gh", ["5"], None, self.CTX, False)
        self.assertIn("passou de 45 s sem resposta da forja", str(c.exception))


class PrRevisaoAtribuicaoRefinadaTest(RepoGitMixin, unittest.TestCase):
    def test_20_commit_com_flag_trailer(self):
        self.assert_allow(f"git commit -m 'fix: x' --trailer '{TRAILER}'")
        self.assert_allow(f"git commit -m 'fix: x' --trailer='{TRAILER}'")

    def test_21_commit_generated_with(self):
        self.assert_deny(f'git commit -m "fix: x" -m "{TRAILER}" '
                         '-m "Generated with [Claude Code](https://claude.com/claude-code)"', "Generated with")

    def test_22_commit_texto_depois_do_trailer(self):
        self.assert_deny(f'git commit -m "fix: x" -m "{TRAILER}" -m "texto depois"', "Co-Authored-By")

    def test_23_commit_coautor_jean_claude(self):
        self.assert_allow('git commit -m "fix: x" -m "Co-authored-by: Jean-Claude <jc@example.com>" '
                          f'-m "{TRAILER}"')

    def test_24_commit_isencao_em_repo_temporario(self):
        cmd = 'git commit -m "fix: x"'
        code, out = roda(cmd, self.cwd, isencao_tmp=True)
        self.assertEqual((code, out.strip()), (0, ""))
        # variavel no ambiente do comando nao liga nem desliga a isencao
        code, out = roda("PR_REVISAO_SEM_ISENCAO_TMP=1 " + cmd, self.cwd, isencao_tmp=True)
        self.assertEqual((code, out.strip()), (0, ""))
        self.assert_deny(cmd, "Co-Authored-By")

    def test_25_corpo_generated_with_no_meio_do_texto(self):
        self.assert_allow(self.pr(CORPO.replace("## Riscos\nx", "## Riscos\nTipos generated with openapi-typescript.")
                                  + FINAL))
        self.assert_allow(self.pr(CORPO.replace("## Riscos\nx", "## Riscos\nO hook nega a linha Claude-Session: no corpo.")
                                  + FINAL))

    def test_26_seguranca_dentro_de_comentario_html(self):
        corpo = SEM_SEGURANCA.replace("**aprovado**\n", "**aprovado**\n<!--\n- Segurança: **sem achados**\n-->\n")
        self.assert_deny(self.pr(corpo + FINAL), "Segurança")

    def test_27_seguranca_conjunto_fechado(self):
        def com(valor):
            return CORPO.replace("**sem achados**", valor) + FINAL
        self.assert_allow(self.pr(com("**aprovado com ajustes**")))
        self.assert_deny(self.pr(com("**ok**")), "fora do conjunto")
        self.assert_deny(self.pr(com("**bloqueado**")), "fora do conjunto")
        self.assert_allow(self.pr(com("**bloqueado**")).replace("gh pr create", "gh pr create --draft"))
