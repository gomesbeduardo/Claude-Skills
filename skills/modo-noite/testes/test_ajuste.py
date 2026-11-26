"""Spec 002, fatia 3: resposta a pendencia de tarefa feita vira ajuste (R-08, C7)."""
import json
import os
import subprocess
import unittest

from ambiente import Ambiente, md_com, tarefa
from test_hooks import rodar_py, Base as HookBase
from test_noite import Base, EXEC, ok
from test_trem import criar_branch

AJUSTAR = "/modo-noite ajustar #%d"
PUBLICAR = "/modo-noite publicar #%d"
REV = "/pr-reviewer noite/11-tarefa-11"
AUT = {"push_branch": True, "abrir_pr": True}


def feita_com_pr(**kw):
    return tarefa(11, status="feita", pr=38, branch="noite/11-tarefa-11", **kw)


def prompts(a):
    return [s["prompt"] for s in a.sessoes()]


class TestC7Ajuste(Base):
    def _amb(self, verificar="true", resposta="use 2 casas", **kw):
        a = Ambiente([feita_com_pr(verificar=verificar, **kw)], autorizacoes=AUT)
        criar_branch(a, "noite/11-tarefa-11", arquivo="f11.txt")
        a.escrever_md(md_com([(1, 11, "Tarefa 11", resposta)]))
        return a

    def test_c7_resposta_em_tarefa_feita_vira_ajuste(self):
        self.a = a = self._amb()
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})],
                   PUBLICAR % 11: [{"texto": "aberto", "pr": 38}],
                   REV: [{"texto": "revisado"}], EXEC % 11: [ok()]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(prompts(a), [AJUSTAR % 11, PUBLICAR % 11])
        self.assertEqual(a.sessoes(REV), [])
        self.assertEqual(a.sessoes()[0]["env"]["NOITE_SESSAO"], "ajustar")
        t = a.tar(11)
        self.assertEqual(t["status"], "feita")
        self.assertFalse(t["ajuste_pendente"])
        self.assertIn("use 2 casas", json.dumps(t["respostas"], ensure_ascii=False))

    def test_c7_ajuste_roda_antes_das_tarefas_novas(self):
        self.a = a = Ambiente([feita_com_pr(), tarefa(12)], autorizacoes=AUT)
        criar_branch(a, "noite/11-tarefa-11", arquivo="f11.txt")
        a.escrever_md(md_com([(1, 11, "Tarefa 11", "ajuste")]))
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})], PUBLICAR % 11: [{"pr": 38}],
                   EXEC % 12: [ok(toca={"f12.txt": "1"})]})
        a.rodar_py()
        self.assertEqual(prompts(a)[:2], [AJUSTAR % 11, PUBLICAR % 11])
        self.assertIn(EXEC % 12, prompts(a))

    def test_c7_ajuste_bloqueado_mantem_feita(self):
        self.a = a = self._amb()
        a.cenario({AJUSTAR % 11: [{"status": "bloqueada", "resumo": "qual formato?"}]})
        a.rodar_py()
        t = a.tar(11)
        self.assertEqual(t["status"], "feita")
        self.assertFalse(t["ajuste_pendente"])  # spec 003 R-01: bloqueada desliga o ajuste
        self.assertEqual(prompts(a), [AJUSTAR % 11])
        self.assertIn("· #11 ·", a.md())

    def test_c7_ajuste_verificar_falha_conta_tentativa(self):
        self.a = a = self._amb(verificar="false")
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})]})
        a.rodar_py()
        t = a.tar(11)
        self.assertEqual(set(prompts(a)), {AJUSTAR % 11})
        self.assertGreaterEqual(t["tentativas"], 1)
        self.assertNotEqual(t["status"], "pendente")
        self.assertEqual(a.sessoes(PUBLICAR % 11), [])
        self.assertEqual(a.sessoes(REV), [])
        if t["status"] == "feita":
            self.assertFalse(t["ajuste_pendente"])  # spec 003 R-01: ajuste que desiste desliga

    def test_c7_continuar_abre_nova_sessao_ajustar(self):
        self.a = a = self._amb()
        a.cenario({AJUSTAR % 11: [{"status": "continuar", "toca": {"a1.txt": "1"}}, ok(toca={"a2.txt": "1"})],
                   PUBLICAR % 11: [{"pr": 38}]})
        a.rodar_py()
        self.assertEqual(prompts(a), [AJUSTAR % 11, AJUSTAR % 11, PUBLICAR % 11])
        self.assertFalse(a.tar(11)["ajuste_pendente"])

    def test_c7_sem_autorizacao_nao_publica(self):
        self.a = a = self._amb()
        a.salvar_fila({**a.fila(), "autorizacoes": {**a.fila()["autorizacoes"], "push_branch": False,
                                                    "abrir_pr": False}})
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})]})
        a.rodar_py()
        self.assertEqual(prompts(a), [AJUSTAR % 11])
        self.assertEqual(a.tar(11)["status"], "feita")

    def test_c7_tirar_da_fila_ainda_remove(self):
        self.a = a = self._amb(resposta="tirar da fila")
        a.cenario({})
        a.rodar_py()
        self.assertIsNone(a.tar(11))
        self.assertEqual(a.sessoes(), [])

    def test_c7_tentar_de_novo_em_feita_tambem_e_ajuste(self):
        self.a = a = self._amb(resposta="tentar de novo")
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})], PUBLICAR % 11: [{"pr": 38}]})
        a.rodar_py()
        self.assertEqual(prompts(a), [AJUSTAR % 11, PUBLICAR % 11])
        self.assertEqual(a.tar(11)["status"], "feita")

    def test_c7_feita_com_publicar_pendente_e_resposta_ajusta_e_publica_sem_revisao(self):
        # achado 2 (19/11): a resposta liga o ajuste também com publicar_pendente; antes ia direto para a publicação
        self.a = a = self._amb(publicar_pendente=True)
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})], REV: [{"texto": "revisado"}],
                   PUBLICAR % 11: [{"pr": 38}]})
        a.rodar_py()
        self.assertEqual(prompts(a), [AJUSTAR % 11, PUBLICAR % 11])
        self.assertFalse(a.tar(11).get("ajuste_pendente"))

    def test_c7_feita_com_publicar_pendente_sem_resposta_segue_como_hoje(self):
        self.a = a = Ambiente([tarefa(11, status="feita", branch="noite/11-tarefa-11", publicar_pendente=True)],
                              autorizacoes=AUT)  # sem PR aberto: nunca foi publicada nem revisada
        criar_branch(a, "noite/11-tarefa-11", arquivo="f11.txt")
        a.cenario({REV: [{"texto": "revisado"}], PUBLICAR % 11: [{"pr": 38}]})
        a.rodar_py()
        self.assertEqual(prompts(a), ["/pr-reviewer noite/11-tarefa-11", PUBLICAR % 11])
        self.assertFalse(a.tar(11).get("ajuste_pendente"))


class TestC7Hooks(HookBase):
    def test_c7_sessao_ajustar_exige_bloco_de_status(self):
        env = dict(self.env, NOITE_SESSAO="ajustar")
        ent = {"session_id": "s1", "hook_event_name": "Stop", "last_assistant_message": "terminei"}
        r = rodar_py("saida.py", ent, env)
        self.assertEqual(json.loads(r.stdout)["decision"], "block")

    def test_c7_sessao_ajustar_conta_compactacao(self):
        env = dict(self.env, NOITE_SESSAO="ajustar")
        rodar_py("compactacao.py", {"session_id": "s1"}, env)
        self.assertEqual((self.noite / "compactacoes" / "s1").read_text(), "1")

    def test_c7_sessao_ajustar_reinjeta_contexto(self):
        env = dict(self.env, NOITE_SESSAO="ajustar")
        r = rodar_py("retoma.py", {"session_id": "s1"}, env)
        self.assertIn("NOITE_STATUS", r.stdout)


class TestMergeadaNaoAjusta(Base):
    def test_merged_feita_resposta_nao_ajusta(self):
        self.a = a = Ambiente([feita_com_pr(), tarefa(12, depende_de=[11])], autorizacoes=AUT)
        criar_branch(a, "noite/11-tarefa-11")  # sem commit novo: já está em origin/staging
        a.escrever_md(md_com([(1, 11, "Tarefa 11", "use 2 casas")]))
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})], PUBLICAR % 11: [{"pr": 38}],
                   EXEC % 12: [ok(toca={"f12.txt": "1"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([p for p in prompts(a) if p.endswith(" #11")], [])
        # spec 003 R-09: a #11 está mergeada, então sai da fila e vai para .noite/fila-arquivo.json
        self.assertIsNone(a.tar(11))
        arq = json.load(open(os.path.join(a.repo, ".noite", "fila-arquivo.json")))
        t = [x for x in arq if x["issue"] == 11][0]
        self.assertEqual(t["status"], "feita")
        self.assertFalse(t["ajuste_pendente"])
        self.assertIn("use 2 casas", json.dumps(t["respostas"], ensure_ascii=False))
        self.assertIn("respostas da #11 chegaram depois do merge; "
                      "o que pedir código vira trabalho de dia", a.md())
        self.assertEqual(a.tar(12)["status"], "feita")
        self.assertEqual(a.git("rev-parse", "noite/12-tarefa-12^"), a.git("rev-parse", "origin/staging"))
        self.assertNotIn("parte da branch", a.md())

    def test_feita_nao_mergeada_resposta_ainda_ajusta(self):
        self.a = a = Ambiente([feita_com_pr()], autorizacoes=AUT)
        criar_branch(a, "noite/11-tarefa-11", arquivo="f11.txt")
        a.escrever_md(md_com([(1, 11, "Tarefa 11", "use 2 casas")]))
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})], PUBLICAR % 11: [{"pr": 38}]})
        a.rodar_py()
        self.assertEqual(prompts(a)[0], AJUSTAR % 11)
        self.assertNotIn("depois do merge", a.md())


if __name__ == "__main__":
    unittest.main()
