"""Spec 004: achados da revisão final."""
import json
import os
import shutil
import sys
import unittest
from pathlib import Path

from ambiente import Ambiente, NOITE_PY, tarefa
from test_noite import Base, EXEC, ok
from test_004_hook import payload, rodar as rodar_hook, MSG

sys.path.insert(0, os.path.dirname(NOITE_PY))
import noite as N  # noqa: E402

SKILL = Path(os.path.dirname(NOITE_PY))
ORC = {"subtype": "error_max_budget_usd", "is_error": True, "result": "", "unico": True}
REV = "/pr-reviewer noite/11-tarefa-11" + N.SUFIXO_REVISOR_OPUS
PUB = "/modo-noite publicar #11"
AUT_PR = {"push_branch": True, "abrir_pr": True}


class TestAchado1Ajustar(Base):
    def test_004_revisao_achado1_ajustar_no_teto_nao_conta_falha(self):
        self.a = a = Ambiente([tarefa(11, status="feita", ajuste_pendente=True, branch="noite/11-tarefa-11")])
        a.cenario({"/modo-noite ajustar #11": [ORC, ok()]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes("/modo-noite ajustar #11")), 2)
        self.assertEqual(a.tar(11)["tentativas"], 0)
        self.assertIn("#11 parou no teto de US$ 10 da sessão", a.md())


class TestAchado2Spec(unittest.TestCase):
    def test_004_revisao_achado2_write_spec_fica_e_spec_writer_nao_roda(self):
        self.assertIn("write-spec", N.MANTER_SKILLS)
        txt = (SKILL / "SKILL.md").read_text()
        self.assertNotIn("no Fable", txt)
        self.assertIn("`spec-writer` não roda à noite", txt)
        self.assertLess(len(txt.encode()), 8192)


class TestAchado3Sufixo(Base):
    def test_004_revisao_achado3_alto_risco_sem_revisor_opus_leva_o_sufixo(self):
        self.a = a = Ambiente([tarefa(11, risco="alto")], autorizacoes=dict(AUT_PR, revisor_opus=False))
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})], "*": [{"texto": "x", "pr": 31}]})
        a.rodar_py()
        rev = [s for s in a.sessoes() if s["prompt"].startswith("/pr-reviewer")]
        self.assertEqual(len(rev), 1)
        self.assertTrue(rev[0]["prompt"].endswith(N.SUFIXO_REVISOR_OPUS), rev[0]["prompt"])


class TestAchado4Teto(Base):
    def test_004_revisao_achado4_mensagem_da_revisao(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT_PR)
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})], REV: [ORC]})
        a.rodar_py()
        self.assertIn("#11 parou no teto de US$ 10 da sessão (revisão)", a.md())
        self.assertNotIn("A revisão (/pr-reviewer) da #11 falhou", a.md())

    def test_004_revisao_achado4_mensagem_do_publicar(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT_PR)
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})], REV: [{"texto": "ok"}], PUB: [ORC]})
        a.rodar_py()
        self.assertIn("#11 parou no teto de US$ 10 da sessão (publicar)", a.md())
        self.assertNotIn("A sessão de publicar da #11 falhou", a.md())

    def _noite(self, a, passos):
        shutil.rmtree(a.estado, ignore_errors=True)
        a.cenario({EXEC % 11: passos})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        raiz = os.path.join(a.repo, ".noite", "noites")
        for nome in os.listdir(raiz):
            if nome.endswith("-anterior"):
                shutil.rmtree(os.path.join(raiz, nome))
        a.virar_noite()

    def test_004_revisao_achado4_duas_noites_no_teto_viram_pendencia(self):
        self.a = a = Ambiente([tarefa(11)])
        self._noite(a, [ORC])
        self.assertNotIn("bateu o teto", a.md())
        self._noite(a, [ORC])
        self.assertIn("a #11 bateu o teto de US$ 10 em todas as sessões de 2 noites seguidas: "
                      "dividir a tarefa ou subir teto_usd_sessao?", a.md())
        antes = len(a.sessoes(EXEC % 11))
        self._noite(a, [ok(toca={"fim.txt": "1"})])
        self.assertEqual(len(a.sessoes(EXEC % 11)), antes)  # noite 3: parada até a resposta
        self.assertEqual(a.tar(11)["status"], "pendente")

    def test_004_revisao_achado4_sessao_sem_teto_zera_a_contagem(self):
        self.a = a = Ambiente([tarefa(11)])
        self._noite(a, [ORC])
        self._noite(a, [{"status": "continuar", "unico": True}, ORC])
        self.assertNotIn("bateu o teto", a.md())
        self._noite(a, [ORC])
        self.assertNotIn("bateu o teto", a.md())
        self.assertEqual(a.tar(11)["status"], "pendente")


class TestAchado5Valor(unittest.TestCase):
    def test_004_revisao_achado5_teto_precisa_ser_numero_positivo(self):
        for v in ("10", 0, -1, True):
            fila = {"projeto": "p", "base": "staging", "tarefas": [tarefa(11)], "teto_usd_sessao": v}
            self.assertIn("teto_usd_sessao precisa ser um número maior que 0", N.validar_fila(fila), v)
        fila["teto_usd_sessao"] = 5
        self.assertEqual(N.validar_fila(fila), [])


class TestAchado6Baixos(Base):
    def test_004_revisao_achado6_limpeza_guarda_resumo_de_tarefa_com_pendencia_de_ajuste_ou_publicar(self):
        self.a = a = Ambiente([tarefa(11, status="feita", ajuste_pendente=True),
                               tarefa(12, status="feita", publicar_pendente=True), tarefa(13, status="feita")])
        raiz = os.path.join(a.repo, ".noite")
        os.makedirs(raiz)
        for nome in ("resumo-11.md", "handoff-12.md", "resumo-12.md", "resumo-13.md", "handoff-13.md"):
            open(os.path.join(raiz, nome), "w").write("x")
        n = N.Noite(a.repo)
        n.noite_id = "20261201-2300"
        n.limpar_noite()
        self.assertEqual(set(os.listdir(raiz)), {"resumo-11.md", "handoff-12.md", "resumo-12.md"})

    def test_004_revisao_achado6_validador_recusa_settings_agents_e_fallback(self):
        for extra in (["--settings", "x.json"], ["--agents", "{}"], ["--fallback-model", "opus"],
                      ["--settings=x.json"]):
            fila = {"projeto": "p", "base": "staging", "claude_args_extra": extra, "tarefas": [tarefa(11)]}
            self.assertIn("claude_args_extra não pode trocar settings, agentes nem modelo de reserva",
                          N.validar_fila(fila), extra)

    def test_004_revisao_achado6_hook_cobre_multiedit(self):
        r = rodar_hook(payload("MultiEdit", file_path="/x/.noite/a.md", edits=[]))
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn(MSG, r.stderr)
        cfg = json.load(open("/home/gomes/.claude/settings.json"))
        matchers = [g["matcher"] for g in cfg["hooks"]["PreToolUse"]
                    if "noite-reservada" in json.dumps(g["hooks"])]
        self.assertEqual(matchers, ["Write|Edit|MultiEdit|NotebookEdit"])


if __name__ == "__main__":
    unittest.main()
