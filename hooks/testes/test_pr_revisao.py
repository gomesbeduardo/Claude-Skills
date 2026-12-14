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
                       capture_output=True, text=True, timeout=120, env=env)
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


class PortaoSemRedeMixin(RepoGitMixin):
    """Roda o hook com `gh` e `glab` falsos (exit 1) no PATH do hook: nenhuma consulta de forja dá certo."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._bin = tempfile.TemporaryDirectory()
        for nome in ("gh", "glab"):
            p = Path(cls._bin.name) / nome
            p.write_text("#!/bin/sh\nexit 1\n")
            p.chmod(0o755)

    @classmethod
    def tearDownClass(cls):
        cls._bin.cleanup()
        super().tearDownClass()

    def decide(self, cmd, cwd=None, isencao_tmp=False):
        entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd or self.cwd})
        env = dict(os.environ, PATH=self._bin.name + ":" + os.environ["PATH"])
        if not isencao_tmp:
            env["PR_REVISAO_SEM_ISENCAO_TMP"] = "1"
        p = subprocess.run([sys.executable, "-I", str(HOOK)], input=entrada, capture_output=True, text=True,
                           timeout=120, env=env)
        self.assertEqual(p.returncode, 0)
        return json.loads(p.stdout)["hookSpecificOutput"] if p.stdout.strip() else None


class PrRevisaoAjudaComValorTest(PortaoSemRedeMixin, unittest.TestCase):
    def test_30_help_falso_nao_pula_a_conferencia(self):
        for cmd in ("gh pr merge 12 --squash --help=false", "gh pr merge 12 --squash --help=0",
                    "gh pr merge 12 --squash --help=False", "glab mr merge 12 --help=false",
                    "gh pr create --title x --body 'sem nada' --help=false"):
            with self.subTest(cmd=cmd):
                self.assert_deny(cmd)

    def test_31_help_verdadeiro_passa(self):
        self.assert_allow("gh pr merge 12 --help=true")


class PrRevisaoFlagAntesDoSubcomandoTest(PortaoSemRedeMixin, unittest.TestCase):
    MSG = "Flag antes do subcomando esconde o comando do portão"

    def test_32_flag_escondendo_o_comando(self):
        for cmd in ("gh --help=false pr merge 1 --squash", "glab --help=false mr merge 1",
                    "gh pr --help=false merge 1 --squash", "glab mr --help=false merge 1",
                    "gh --help=false pr review 1 --approve", "glab --help=false mr approve 1",
                    "gh --help=false label create revisado-por-humano"):
            with self.subTest(cmd=cmd):
                self.assert_deny(cmd, self.MSG)

    def test_33_repo_antes_do_grupo_chega_na_conferencia(self):
        self.assert_deny("gh -R o/r pr merge 1 --squash", "Não consegui ler")

    def test_34_ajuda_e_leitura_passam(self):
        self.assert_allow("gh --help")
        self.assert_allow("gh -R o/r pr view 1")


class PrRevisaoAmbienteDoComandoTest(PortaoSemRedeMixin, unittest.TestCase):
    MSG_MERGE = "Merge com PATH ou variável GH_/GLAB_/GITLAB_ redefinida no comando"
    MSG_GIT = "Variável GIT_CONFIG_* no comando pode esconder um alias do portão"

    def test_35_merge_com_ambiente_redefinido(self):
        for cmd in ("PATH=/tmp/x:$PATH gh pr merge 1 --squash", "export PATH=/tmp/x:$PATH; gh pr merge 1 --squash",
                    "GH_HOST=example.com gh pr merge 1 --squash"):
            with self.subTest(cmd=cmd):
                self.assert_deny(cmd, self.MSG_MERGE)

    def test_36_gh_do_comando_nunca_roda(self):
        with tempfile.TemporaryDirectory() as d:
            marca = Path(d) / "rodou"
            falso = Path(d) / "gh"
            falso.write_text(f"#!/bin/sh\ntouch {marca}\necho '{{\"number\":1,\"url\":\"https://github.com/o/r/pull/1\","
                             "\"baseRefName\":\"main\",\"labels\":[{\"name\":\"revisado-por-humano\"}]}'\n")
            falso.chmod(0o755)
            self.assert_deny(f"PATH={d}:$PATH gh pr merge 1 --squash")
            self.assertFalse(marca.exists())

    def test_37_alias_de_git_por_ambiente(self):
        for cmd in ("GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=alias.ship GIT_CONFIG_VALUE_0='!gh pr merge 1 --squash' git ship",
                    "GIT_CONFIG_GLOBAL=/tmp/x.cfg git ship"):
            with self.subTest(cmd=cmd):
                self.assert_deny(cmd, self.MSG_GIT)
        self.assert_allow("git status")


class PrRevisaoIsencaoTmpTest(PortaoSemRedeMixin, unittest.TestCase):
    """Isenção de repo temporário ATIVA: só vale para o repo que o commit realmente usa."""
    FORA = str(HOOK.parent / "nao-existe-pr-revisao-teste")
    COMMIT = 'commit -m "fix: x"'

    def decide(self, cmd, cwd=None):
        return super().decide(cmd, cwd, isencao_tmp=True)

    def test_38_menos_C_para_fora_do_tmp_nega(self):
        self.assert_deny(f"git -C {self.FORA} {self.COMMIT}", "trailer")

    def test_39_menos_C_para_repo_tmp_passa(self):
        self.assertIsNone(self.decide(f"git -C {self.cwd} {self.COMMIT}", cwd=str(HOOK.parent)))

    def test_40_git_dir_e_work_tree_fora_do_tmp_negam(self):
        self.assert_deny(f"GIT_DIR={self.FORA}/.git GIT_WORK_TREE={self.FORA} git {self.COMMIT}", "trailer")
        self.assert_deny(f"git --git-dir={self.FORA}/.git {self.COMMIT}", "trailer")


class PrRevisaoWebEVersaoTest(PortaoSemRedeMixin, unittest.TestCase):
    def test_41_web_falso_nao_pula_a_conferencia(self):
        self.assert_deny("gh pr create --title x --body 'sem nada' --web=false")
        self.assert_deny("glab mr create --title x --description 'sem nada' --web=false")

    def test_42_web_verdadeiro_passa(self):
        self.assert_allow("gh pr create --web")

    def test_43_version_sozinha_passa(self):
        self.assert_allow("gh --version")
        self.assert_allow("glab --version")

    def test_44_version_com_mais_argumentos_nega(self):
        self.assert_deny("gh --version pr merge 1", "Flag antes do subcomando")


class PrRevisaoCorpoDeArquivoTest(PortaoSemRedeMixin, unittest.TestCase):
    MR = "glab mr create --title 'feat: x' --target-branch main"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Path(cls.cwd, "corpo.md").write_text(CORPO + FINAL + "\n")
        Path(cls.cwd, "sem-revisao.md").write_text(CORPO.split("## Revisão")[0] + FINAL + "\n")
        Path(cls.cwd, "pasta").mkdir()

    def test_45_description_file_valido_passa(self):
        self.assert_allow(f"{self.MR} --description-file corpo.md")

    def test_46_description_file_com_igual_passa(self):
        self.assert_allow(f"{self.MR} --description-file=corpo.md")

    def test_47_description_file_sem_revisao_nega(self):
        self.assert_deny(f"{self.MR} --description-file sem-revisao.md", "Faltam as seções: ## Revisão")

    def test_48_description_file_inexistente_nega(self):
        self.assert_deny(f"{self.MR} --description-file nao-existe.md", "não existe ou sem permissão")

    def test_49_description_file_diretorio_nega(self):
        self.assert_deny(f"{self.MR} --description-file pasta", "arquivo comum")

    def test_50_description_file_stdin_nega(self):
        self.assert_deny(f"{self.MR} --description-file -", "entrada padrão")

    def test_51_description_e_description_file_negam(self):
        self.assert_deny(f"{self.MR} -d 'x' --description-file corpo.md", "mais de uma vez")

    def test_52_gh_body_file(self):
        self.assert_allow("gh pr create --title 'feat: x' --body-file corpo.md")
        self.assert_deny("gh pr create --title 'feat: x' --body-file sem-revisao.md", "Faltam as seções: ## Revisão")

    def test_53_arquivo_grande_demais_nega(self):
        Path(self.cwd, "grande.md").write_text("x" * (1024 * 1024 + 1))
        self.assert_deny(f"{self.MR} --description-file grande.md", "grande demais")

    def test_54_env_C_antes_do_glab_nega(self):
        Path(self.cwd, "sub").mkdir(exist_ok=True)
        self.assert_deny(f"env -C sub {self.MR} --description-file corpo.md", "env -C")

    def test_55_env_chdir_igual_nega(self):
        self.assert_deny(f"env --chdir=sub {self.MR} --description-file corpo.md", "env -C")

    def test_56_env_C_colado_antes_do_gh_nega(self):
        self.assert_deny("env -Csub gh pr create --title 'feat: x' --body-file corpo.md", "env -C")

    def test_57_env_chdir_separado_antes_do_gh_nega(self):
        self.assert_deny("env --chdir sub gh pr create --title 'feat: x' --body-file corpo.md", "env -C")

    def test_58_caminho_com_til_entre_aspas_nega(self):
        self.assert_deny(f"{self.MR} --description-file '~/corpo.md'", "começando com `~`")

    def test_59_caminho_com_til_no_gh_nega(self):
        self.assert_deny("gh pr create --title 'feat: x' --body-file ~/corpo.md", "começando com `~`")

    def test_60_env_sem_chdir_passa(self):
        self.assert_allow(f"env FOO=1 {self.MR} --description-file corpo.md")

    def test_61_env_C_com_atribuicao_da_marca_nega(self):
        Path(self.cwd, "sub").mkdir(exist_ok=True)
        self.assert_deny(f"env -C sub PR_REVISAO_ENV_CHDIR= {self.MR} --description-file corpo.md", "env -C")

    def _grava(self, nome, texto):
        Path(self.cwd, nome).write_text(texto)

    def _tempo(self, cmd):
        t0 = time.monotonic()
        roda(cmd, self.cwd)
        return time.monotonic() - t0

    def test_62_corpo_com_muitas_linhas_vazias_na_revisao_nao_trava(self):
        sem_seg = CORPO.replace("- Segurança: **sem achados**\n", "\n" * 200000)
        self._grava("vazias-revisao.md", sem_seg + FINAL + "\n")
        self.assertLess(self._tempo(f"{self.MR} --description-file vazias-revisao.md"), 2.0)

    def test_63_corpo_com_muitas_linhas_vazias_no_inicio_nao_trava(self):
        self._grava("vazias-inicio.md", "\n" * 200000 + CORPO + FINAL + "\n")
        self.assertLess(self._tempo("gh pr create --title 'feat: x' --body-file vazias-inicio.md"), 2.0)

    def test_64_caminho_com_colchetes_nega(self):
        self._grava("[r]uim.md", CORPO + FINAL + "\n")
        self._grava("ruim.md", "lixo\n")
        self.assert_deny(f"{self.MR} --description-file [r]uim.md", "Use o nome literal")

    def test_65_caminho_com_chaves_nega(self):
        self._grava("{corpo,ruim}.md", CORPO + FINAL + "\n")
        self._grava("ruim.md", "lixo\n")
        self.assert_deny(f"{self.MR} --description-file={{corpo,ruim}}.md", "Use o nome literal")

    def test_66_flag_curta_com_igual_le_o_valor_sem_o_igual(self):
        self._grava("=ruim.md", CORPO + FINAL + "\n")
        self._grava("ruim.md", "lixo\n")
        self.assert_deny("gh pr create --title 'feat: x' -F=ruim.md", "Faltam as seções")

    def test_67_flag_curta_com_igual_valido_passa(self):
        self.assert_allow("gh pr create --title 'feat: x' -F=corpo.md")


class PrRevisaoInvolucrosTest(PortaoSemRedeMixin, unittest.TestCase):
    CRIA = "gh pr create --title 'feat: x' --body-file corpo.md"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Path(cls.cwd, "corpo.md").write_text(CORPO + FINAL + "\n")
        Path(cls.cwd, "ruim.md").write_text("lixo\n")
        Path(cls.cwd, "sub").mkdir()

    def test_68_env_opcao_curta_combinada_com_C_marca_o_chdir(self):
        self.assert_deny("env -vC sub gh pr merge 5", "env -C")

    def test_69_env_opcao_curta_combinada_com_u_chega_no_gh(self):
        self.assert_deny("gh pr merge 5")  # sem invólucro: o portão nega, então "deny" prova que o gh foi lido
        self.assert_deny("env -vu X gh pr merge 5")

    def test_70_env_i_e_C_combinados_marcam_o_chdir(self):
        self.assert_deny(f"env -iC sub {self.CRIA}", "env -C")

    def test_71_env_C_com_valor_colado_depois_de_flag_marca_o_chdir(self):
        self.assert_deny(f"env -vCsub {self.CRIA}", "env -C")

    def test_72_flock_com_arquivo_de_trava_chega_no_gh(self):
        self.assert_deny("flock lk gh pr merge 5")

    def test_73_flock_com_comando_em_texto_chega_no_gh(self):
        self.assert_deny("flock lk -c 'gh pr merge 5'")

    def test_74_timeout_opcao_curta_combinada_chega_no_gh(self):
        self.assert_deny("timeout -vk 5 10 gh pr merge 5")

    def test_75_ionice_opcao_curta_combinada_chega_no_gh(self):
        self.assert_deny("ionice -tc 3 gh pr merge 5")

    def test_76_sudo_D_marca_o_chdir(self):
        self.assert_deny(f"sudo -D sub {self.CRIA}", "env -C")

    def test_77_timeout_com_k_separado_passa(self):
        self.assert_allow(f"timeout -k 5 30 {self.CRIA}")

    def test_78_nice_com_n_separado_passa(self):
        self.assert_allow(f"nice -n 5 {self.CRIA}")
