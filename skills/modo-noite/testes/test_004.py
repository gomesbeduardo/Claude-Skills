"""Spec 004 (noite leve): R-01 a R-06. Hook do R-08 em test_004_hook.py."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from ambiente import Ambiente, NOITE_PY, tarefa
from test_noite import Base, EXEC, ok

sys.path.insert(0, os.path.dirname(NOITE_PY))
import noite as N  # noqa: E402

SKILL = Path(os.path.dirname(NOITE_PY))
MSG_ARGS = "claude_args_extra não pode escolher modelo, esforço ou advisor"
PUBLICAR = "/modo-noite publicar #%d"


def par(argv, flag):
    return argv[argv.index(flag) + 1]


class TestC1Modelo(Base):
    def test_004_c1_argv_de_cada_tipo_de_sessao(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"push_branch": True, "abrir_pr": True})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})], "/modo-noite publicar #11": [{"texto": "aberto", "pr": 31}],
                   "*": [{"texto": "revisado"}]})
        a.rodar_py()
        sess = a.sessoes()
        tipos = {s["env"]["NOITE_SESSAO"] for s in sess}
        self.assertEqual(tipos, {"executar", "revisao", "publicar"})
        for s in sess:
            self.assertEqual(par(s["argv"], "--model"), "sonnet", s["prompt"])
            self.assertEqual(par(s["argv"], "--effort"), "medium", s["prompt"])

    def test_004_c1_argv_da_sessao_ajustar(self):
        self.a = a = Ambiente([tarefa(11, status="feita", ajuste_pendente=True, branch="noite/11-tarefa-11")])
        a.cenario({"/modo-noite ajustar #11": [ok()]})
        a.rodar_py()
        s = a.sessoes("/modo-noite ajustar #11")
        self.assertEqual(len(s), 1)
        self.assertEqual(par(s[0]["argv"], "--model"), "sonnet")
        self.assertEqual(par(s[0]["argv"], "--effort"), "medium")

    def test_004_c1_validador_recusa_modelo_esforco_e_advisor(self):
        for extra in (["--model", "opus"], ["--effort", "high"], ["--advisor", "fable"], ["--model=opus"]):
            fila = {"projeto": "p", "base": "staging", "claude_args_extra": extra,
                    "tarefas": [tarefa(11)]}
            erros = N.validar_fila(fila)
            self.assertIn(MSG_ARGS, erros, extra)

    def test_004_c1_args_extra_comuns_passam(self):
        fila = {"projeto": "p", "base": "staging", "claude_args_extra": ["--verbose"], "tarefas": [tarefa(11)]}
        self.assertNotIn(MSG_ARGS, N.validar_fila(fila))

    def test_004_c1_revisor_continua_no_opus(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"push_branch": True, "abrir_pr": True, "revisor_opus": True})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})], "*": [{"texto": "x", "pr": 31}]})
        a.rodar_py()
        rev = [s for s in a.sessoes() if s["prompt"].startswith("/pr-reviewer")]
        self.assertEqual(len(rev), 1)
        self.assertIn("model: opus", rev[0]["prompt"])
        self.assertNotIn("sem model", rev[0]["prompt"])


class TestC3Advisor(Base):
    def test_004_c3_sem_advisor_mesmo_com_advisor_fable(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"advisor_fable": True})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        s = a.sessoes()[0]
        self.assertNotIn("--advisor", s["argv"])
        self.assertEqual(s["env"]["CLAUDE_CODE_DISABLE_ADVISOR_TOOL"], "1")

    def test_004_c3_validador_avisa_que_advisor_fable_nao_tem_efeito(self):
        fila = {"projeto": "p", "base": "staging", "tarefas": [tarefa(11)],
                "autorizacoes": {"advisor_fable": True}}
        self.assertEqual(N.validar_fila(fila), [])  # não é erro
        avisos = N.avisos_fila(fila)
        self.assertEqual(len(avisos), 1)
        self.assertIn("advisor_fable", avisos[0])
        self.assertIn("não tem efeito", avisos[0])
        fila["autorizacoes"]["advisor_fable"] = False
        self.assertEqual(N.avisos_fila(fila), [])

    def test_004_c3_settings_so_opus_e_sonnet(self):
        cfg = json.load(open(SKILL / "noite-settings.json"))
        self.assertEqual(cfg["availableModels"], ["opus", "sonnet"])


class TestC4Teto(Base):
    def test_004_c4_error_max_budget_vira_continuar(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [{"subtype": "error_max_budget_usd", "is_error": True, "result": "",
                                "toca": {"parcial.txt": "meio"}},
                               ok(toca={"fim.txt": "1"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        sess = a.sessoes(EXEC % 11)
        self.assertEqual(len(sess), 2)
        self.assertEqual(par(sess[0]["argv"], "--max-budget-usd"), "10")
        t = a.tar(11)
        self.assertEqual(t["status"], "feita")
        self.assertEqual(t["tentativas"], 0)
        self.assertIn("#11 parou no teto de US$ 10 da sessão", a.md())
        log = a.git("log", "--format=%s", "noite/11-tarefa-11")
        self.assertIn("wip(noite): sessão 1 da #11", log)

    def test_004_c4_conta_no_teto_de_4_sessoes(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [{"subtype": "error_max_budget_usd", "is_error": True, "result": "",
                                "unico": True}]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes(EXEC % 11)), 4)
        t = a.tar(11)
        self.assertEqual(t["status"], "pendente")
        self.assertEqual(t["tentativas"], 0)

    def test_004_c4_teto_configuravel_e_em_todo_tipo_de_sessao(self):
        self.a = a = Ambiente([tarefa(11)], teto_usd_sessao=4,
                              autorizacoes={"push_branch": True, "abrir_pr": True})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})], "*": [{"texto": "x", "pr": 31}]})
        a.rodar_py()
        sess = a.sessoes()
        self.assertGreaterEqual(len(sess), 3)
        for s in sess:
            self.assertEqual(par(s["argv"], "--max-budget-usd"), "4", s["prompt"])

    def test_004_c4_validador_recusa_acima_de_10_sem_motivo(self):
        fila = {"projeto": "p", "base": "staging", "tarefas": [tarefa(11)], "teto_usd_sessao": 20}
        erros = N.validar_fila(fila)
        self.assertTrue(any("teto_usd_sessao 20 acima do padrão 10" in e for e in erros), erros)
        fila["motivo_tetos"] = "tarefa grande"
        self.assertEqual(N.validar_fila(fila), [])
        fila.pop("motivo_tetos")
        fila["teto_usd_sessao"] = 10
        self.assertEqual(N.validar_fila(fila), [])


class TestC5Env(Base):
    def test_004_c5_ambiente_das_sessoes(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        e = a.sessoes()[0]["env"]
        self.assertEqual(e["CLAUDE_CODE_AUTO_COMPACT_WINDOW"], "200000")
        self.assertEqual(e["CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS"], "1")
        self.assertEqual(e["CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS"], "1")


def _skill(raiz, nome):
    d = Path(raiz) / nome
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text("---\nname: %s\n---\n" % nome)


class TestC6Settings(Base):
    def _raizes(self):
        tmp = tempfile.mkdtemp(prefix="noite-skills-", dir=os.environ.get("TMPDIR"))
        user, repo = os.path.join(tmp, "user"), os.path.join(tmp, "repo", ".claude", "skills")
        for n in ("graphify", "impeccable", "forja", "tdd", "modo-noite", "stop-slop"):
            _skill(user, n)
        _skill(repo, "pathwise-tdd")
        _skill(user, "pathwise-tdd")  # mesmo nome em duas raízes: o do projeto vale
        os.makedirs(os.path.join(user, "synced", "sem-skill"))  # pasta sem SKILL.md não conta
        return tmp, user, repo

    def test_004_c6_settings_gerado_desliga_so_o_que_a_noite_nao_usa(self):
        tmp, user, repo = self._raizes()
        base = json.load(open(SKILL / "noite-settings.json"))
        cfg = N.gerar_settings(base, [user], repo, ["vercel@mkt", "frontend-design@x"])
        ov = cfg["skillOverrides"]
        self.assertEqual(ov["graphify"], "off")
        self.assertEqual(ov["impeccable"], "off")
        self.assertFalse([k for k in ov if ":" in k])  # chave plugin:skill não tem efeito
        for n in ("forja", "tdd", "modo-noite", "stop-slop", "pathwise-tdd", "synced", "sem-skill"):
            self.assertNotIn(n, ov)
        self.assertEqual(cfg["hooks"], base["hooks"])
        self.assertEqual(cfg["permissions"], base["permissions"])
        self.assertEqual(cfg["availableModels"], ["opus", "sonnet"])

    def test_004_c6_plugins_desligados_por_enabledplugins(self):
        tmp = tempfile.mkdtemp(prefix="noite-plug-", dir=os.environ.get("TMPDIR"))
        js = os.path.join(tmp, "installed_plugins.json")
        json.dump({"version": 2, "plugins": {"vercel@mkt": [{"installPath": "/x"}],
                                              "impeccable@impeccable": [{"installPath": "/y"}]}}, open(js, "w"))
        self.assertEqual(sorted(N.plugins_instalados(js)), ["impeccable@impeccable", "vercel@mkt"])
        self.assertEqual(N.plugins_instalados(os.path.join(tmp, "nao-existe.json")), [])
        base = {"enabledPlugins": {"outro@y": True}}
        cfg = N.gerar_settings(base, [], os.path.join(tmp, "sem"), N.plugins_instalados(js))
        self.assertEqual(cfg["enabledPlugins"], {"outro@y": True, "vercel@mkt": False, "impeccable@impeccable": False})

    def test_004_c6_noite_grava_settings_na_pasta_da_noite_e_usa_no_argv(self):
        tmp, user, repo_skills = self._raizes()
        self.a = a = Ambiente([tarefa(11)])
        _skill(os.path.join(a.repo, ".claude", "skills"), "do-projeto")
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_py(NOITE_SKILLS_USER=user)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        arq = os.path.join(self.tmp_da_noite(a), "settings.json")
        self.assertTrue(os.path.exists(arq))
        cfg = json.load(open(arq))
        self.assertEqual(cfg["skillOverrides"]["graphify"], "off")
        self.assertNotIn("forja", cfg["skillOverrides"])
        self.assertNotIn("do-projeto", cfg["skillOverrides"])
        self.assertIn("hooks", cfg)
        argv = a.sessoes()[0]["argv"]
        self.assertEqual(os.path.realpath(par(argv, "--settings")), os.path.realpath(arq))


class TestC8Resumo(Base):
    def test_004_c8_skill_md_tem_passo_do_resumo_e_ordem_nova(self):
        txt = (SKILL / "SKILL.md").read_text()
        self.assertLess(len(txt.encode()), 8192)
        self.assertIn(".noite/resumo-", txt)
        self.assertIn("resumo-<N>.md", txt)
        self.assertIn("testes de aceite", txt)
        self.assertIn("caminho e o intervalo de linhas", txt)  # R-07
        # ordem de leitura: o resumo vem antes da issue
        i_resumo, i_issue = txt.index("Orientação"), txt.index("gh issue view")
        self.assertLess(txt.index("resumo-<N>.md", i_resumo), i_issue)

    def test_004_c8_limpeza_apaga_resumo_de_tarefa_feita_ou_fora_da_fila(self):
        self.a = a = Ambiente([tarefa(11, status="feita"), tarefa(25)])
        raiz = os.path.join(a.repo, ".noite")
        os.makedirs(raiz)
        for nome in ("resumo-11.md", "resumo-25.md", "resumo-99.md", "handoff-25.md", "resumo-25.md.nota"):
            open(os.path.join(raiz, nome), "w").write("x")
        n = N.Noite(a.repo)
        n.noite_id = "20261201-2300"
        n.limpar_noite()
        presentes = set(os.listdir(raiz))
        self.assertEqual(presentes, {"resumo-25.md", "handoff-25.md", "resumo-25.md.nota"})


if __name__ == "__main__":
    unittest.main()
