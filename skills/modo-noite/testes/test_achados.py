"""Achados da revisao da spec 002: pai do PR depois de ajuste (1), trem atualizado em ordem (7),
tarefa feita nunca rebaixada (4) e dependente de tarefa tirada da fila (6)."""
import subprocess
import unittest

from ambiente import Ambiente, md_com, tarefa
from test_ajuste import AJUSTAR, PUBLICAR, AUT, prompts
from test_noite import Base, EXEC, ok
from test_trem import branch_de, commit_em, contem, criar_branch

B11, B12, B13 = branch_de(11), branch_de(12), branch_de(13)


def arquivos(a, rev):
    return a.git("ls-tree", "-r", "--name-only", rev).split()


class TestAchados(Base):
    def test_achado1_pr_da_12_aponta_para_a_11_depois_do_ajuste_da_11(self):
        self.a = a = Ambiente([tarefa(11, status="feita", pr=38, branch=B11, ajuste_pendente=True),
                               tarefa(12, status="feita", branch=B12, depende_de=[11],
                                      publicar_pendente=True, revisao_feita=True)], autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        criar_branch(a, B12, base=B11, arquivo="f12.txt")
        a.cenario({AJUSTAR % 11: [ok(toca={"aj11.txt": "1"})],
                   PUBLICAR % 11: [{"texto": "ok", "pr": 38}],
                   PUBLICAR % 12: [{"texto": "ok", "pr": 39}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        pub12 = a.sessoes(PUBLICAR % 12)
        self.assertEqual(len(pub12), 1)
        self.assertEqual(pub12[0]["env"]["NOITE_PR_BASE"], B11)
        self.assertEqual(pub12[0]["env"]["NOITE_PR_PAI"], "38")
        self.assertEqual(a.tar(12)["pr_base"], B11)

    def test_achado7_trem_atualizado_em_ordem_da_fila(self):
        self.a = a = Ambiente([tarefa(11, status="feita", branch=B11), tarefa(12, status="feita", branch=B12,
                                                                                depende_de=[11]),
                               tarefa(13, status="feita", branch=B13, depende_de=[12]),
                               tarefa(14, depende_de=[13])])
        criar_branch(a, B11, arquivo="f11.txt")
        criar_branch(a, B12, base=B11, arquivo="f12.txt")
        criar_branch(a, B13, base=B12, arquivo="f13.txt")
        commit_em(a, B11, "aj11.txt", "novo")
        self.assertFalse(contem(a, B11, B12))
        a.cenario({EXEC % 14: [ok(toca={"f14.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(contem(a, B11, B12))
        self.assertTrue(contem(a, B12, B13))
        diff = a.git("diff", "--name-only", B12 + "..." + B13).split()
        self.assertEqual(diff, ["f13.txt"])
        self.assertEqual(a.tar(12)["status"], "feita")

    def test_achado4_excecao_no_ajuste_mantem_feita_e_dependente_roda(self):
        self.a = a = Ambiente([tarefa(11, status="feita", pr=38, branch=B11, ajuste_pendente=True),
                               tarefa(12, depende_de=[11])], autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        a.git("checkout", "-q", B11)  # a branch fica em uso no repo principal: o checkout da worktree falha
        a.cenario({EXEC % 12: [ok(toca={"f12.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = a.tar(11)
        self.assertEqual(t["status"], "feita")
        self.assertTrue(t["ajuste_pendente"])
        self.assertIn("· #11 ·", a.md())
        self.assertEqual(len(a.sessoes(EXEC % 12)), 1)
        self.assertEqual(a.tar(12)["status"], "feita")

    def test_achado4_tres_ajustes_sem_mudanca_nao_desistem_da_feita(self):
        self.a = a = Ambiente([tarefa(11, status="feita", pr=38, branch=B11, ajuste_pendente=True),
                               tarefa(12, depende_de=[11])], autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        a.cenario({AJUSTAR % 11: [{"status": "continuar"}] * 5, EXEC % 12: [ok(toca={"f12.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = a.tar(11)
        self.assertEqual(t["status"], "feita")
        self.assertTrue(t["ajuste_pendente"])
        self.assertEqual(len(a.sessoes(AJUSTAR % 11)), 3)
        self.assertIn("· #11 ·", a.md())
        self.assertEqual(len(a.sessoes(EXEC % 12)), 1)
        self.assertEqual(a.tar(12)["status"], "feita")

    def test_achado6_dependente_de_tarefa_tirada_da_fila_e_listada(self):
        self.a = a = Ambiente([tarefa(11), tarefa(13), tarefa(29, depende_de=[13])])
        a.escrever_md(md_com([(1, 13, "Tarefa 13", "tirar da fila")]))
        a.cenario({EXEC % 11: [ok(toca={"f11.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIsNone(a.tar(13))
        self.assertEqual(a.tar(29)["status"], "pendente")
        self.assertEqual(a.sessoes(EXEC % 29), [])
        self.assertIn("#29 pulada: dependência #13 tirada da fila", a.md())


if __name__ == "__main__":
    unittest.main()
