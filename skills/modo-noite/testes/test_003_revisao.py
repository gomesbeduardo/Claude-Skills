"""Achados da revisao final da spec 003."""
import json
import os
import unittest

from ambiente import Ambiente, md_com, tarefa
from test_noite import Base, EXEC, ok
from test_trem import branch_de, criar_branch

B18 = branch_de(18)


class TestAchado2(Base):
    def test_003_revisao_achado2_teto_vale_apos_reinicio_na_mesma_noite(self):
        self.a = a = Ambiente([tarefa(25)])
        a.cenario({EXEC % 25: [{"status": "continuar", "unico": True}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.sessoes(EXEC % 25)), 4)
        noite = a.fila()["noite_atual"]
        r = a.rodar_py()  # Restart=on-failure: mesma noite, processo novo
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.fila()["noite_atual"], noite)
        self.assertEqual(len(a.sessoes(EXEC % 25)), 4)


class TestAchado4(Base):
    def test_003_revisao_achado4_resposta_de_noite_igual_em_duas_tarefas_nao_vira_contexto(self):
        noite = {"pendencia": "P3", "pergunta": "Parei: como seguir?", "resposta": "tentar de novo"}
        prep = {"pendencia": "preparar", "pergunta": "q?", "resposta": "r"}
        self.a = a = Ambiente([tarefa(11, respostas=[dict(noite), dict(prep)]),
                               tarefa(12, respostas=[dict(noite), dict(prep)]), tarefa(13)],
                              teto_noite_horas=0)
        a.rodar_py()
        f = a.fila()
        self.assertEqual(f["contexto"], [dict(prep)])
        self.assertEqual(a.tar(11)["respostas"], [noite])
        self.assertEqual(a.tar(12)["respostas"], [noite])


class TestAchado5(Base):
    def test_003_revisao_achado5_branch_nova_nao_traz_dependencia_transitiva_para_a_base(self):
        B22 = branch_de(22)
        self.a = a = Ambiente([tarefa(18, status="feita", pr=30, branch=B18),
                               tarefa(22, status="feita", pr=31, branch=B22, depende_de=[18], mergeado=True),
                               tarefa(20, depende_de=[22])])
        criar_branch(a, B18, arquivo="f18.txt")
        # a #22 já está em staging e a sua branch sumiu: não é arquivada nem entra no trem, mas ainda liga a #20 à #18
        a.cenario({EXEC % 20: [ok(toca={"f20.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.sessoes(EXEC % 20), [])
        self.assertEqual(a.tar(20)["status"], "bloqueada")
        self.assertIn("a base não contém a #18", a.md())
        ramo = branch_de(20)
        if a.git("branch", "--list", ramo):
            self.assertFalse(a.git("branch", "--contains", B18, "--list", ramo).strip())


class TestAchado1(Base):
    def test_003_revisao_achado1_dependencia_feita_com_pendencia_aberta_trava_dependentes(self):
        self.a = a = Ambiente([tarefa(18, status="feita", pr=30, branch=B18),
                               tarefa(20, depende_de=[18]),
                               tarefa(21, depende_de=[20])])
        criar_branch(a, B18, arquivo="f18.txt")
        a.escrever_md(md_com([(34, 18, "Tarefa 18", "")]))
        a.cenario({EXEC % 20: [ok(toca={"f20.txt": "x"})], EXEC % 21: [ok(toca={"f21.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.sessoes(EXEC % 20), [])
        self.assertEqual(a.sessoes(EXEC % 21), [])
        self.assertEqual(a.tar(20)["status"], "pendente")
        self.assertIn("#20 parada pela P34", a.md())
