"""Achados da revisao final da spec 003."""
import json
import os
import unittest

from ambiente import Ambiente, md_com, tarefa
from test_noite import Base, EXEC, ok
from test_trem import branch_de, criar_branch

B18 = branch_de(18)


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
