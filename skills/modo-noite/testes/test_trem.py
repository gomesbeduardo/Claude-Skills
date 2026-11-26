"""Spec 002, fatia 2: base pela ponta do trem (R-05), conferencia (R-06) e pulo (R-07)."""
import os
import unittest

from ambiente import Ambiente, tarefa
from test_noite import Base, EXEC, ok

GRAFO = [(11, []), (12, [11]), (13, [12]), (29, [12]), (14, [11, 12]), (15, [14]), (16, [15]),
         (17, [15]), (18, [15, 17]), (20, [15, 17]), (22, [12]), (30, [12, 14])]


def fila_c1():
    return [tarefa(i, depende_de=d) for i, d in GRAFO]


def cenario_c1(bloqueia):
    c = {}
    for i, _ in GRAFO:
        if i == bloqueia:
            c[EXEC % i] = [{"status": "bloqueada", "resumo": "travou", "toca": {"f%d.txt" % i: "x"}}]
        else:
            c[EXEC % i] = [ok(toca={"f%d.txt" % i: "x"})]
    return c


def branch_de(i):
    return "noite/%d-tarefa-%d" % (i, i)


def criar_branch(a, nome, base="staging", arquivo=None, texto="x"):
    """Cria branch local no repo principal, com um commit opcional, e volta para staging."""
    a.git("checkout", "-q", "-b", nome, base)
    if arquivo:
        with open(os.path.join(a.repo, arquivo), "w") as f:
            f.write(texto)
        a.git("add", arquivo)
        a.git("commit", "-q", "-m", "c " + nome)
    a.git("checkout", "-q", "staging")


def commit_em(a, nome, arquivo, texto):
    a.git("checkout", "-q", nome)
    with open(os.path.join(a.repo, arquivo), "w") as f:
        f.write(texto)
    a.git("add", arquivo)
    a.git("commit", "-q", "-m", "ajuste " + nome)
    a.git("checkout", "-q", "staging")


def contem(a, ancestral, descendente):
    r = a.env()
    import subprocess
    return subprocess.run(["git", "merge-base", "--is-ancestor", ancestral, descendente],
                          cwd=a.repo, env=r).returncode == 0


class TestTrem(Base):
    def test_c1_trem_pula_bloqueada(self):
        self.a = a = Ambiente(fila_c1())
        a.cenario(cenario_c1(13))
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(13)["status"], "bloqueada")
        feitas = [i for i, _ in GRAFO if i != 13]
        for i in feitas:
            self.assertEqual(a.tar(i)["status"], "feita", i)
        # spec 003 (R-04): sem trem por ordem da fila; a #22 depende só da #12 e não herda a #29
        self.assertFalse(contem(a, branch_de(29), branch_de(22)))
        for i, deps in GRAFO:
            if i == 13:
                continue
            for d in deps:
                self.assertTrue(contem(a, branch_de(d), branch_de(i)), "%s deve conter dep %s" % (i, d))
        self.assertNotIn("pulada", a.md())

    def test_c2_trem_pula_dependentes_da_bloqueada(self):
        self.a = a = Ambiente(fila_c1())
        a.cenario(cenario_c1(14))
        a.rodar_py()
        self.assertEqual(a.tar(14)["status"], "bloqueada")
        for i in (15, 16, 17, 18, 20, 30):
            self.assertEqual(a.tar(i)["status"], "pendente", i)
            self.assertIn("#%d pulada: depende da #14, bloqueada" % i, a.md())
            self.assertEqual(len(a.sessoes(EXEC % i)), 0)
        for i in (11, 12, 13, 29, 22):
            self.assertEqual(a.tar(i)["status"], "feita", i)
        self.assertFalse(contem(a, branch_de(29), branch_de(22)))  # spec 003 (R-04): sem trem por ordem da fila

    def test_c3_feita_em_noite_anterior_serve_de_base(self):
        self.a = a = Ambiente([tarefa(11, status="feita", branch=branch_de(11)),
                               tarefa(12, depende_de=[11], status="feita", branch=branch_de(12)),
                               tarefa(29, depende_de=[12])])
        criar_branch(a, branch_de(11), arquivo="a11.txt")
        criar_branch(a, branch_de(12), base=branch_de(11), arquivo="a12.txt")
        a.cenario({EXEC % 29: [ok(toca={"f29.txt": "x"})]})
        a.rodar_py()
        self.assertEqual(a.tar(29)["status"], "feita")
        self.assertTrue(contem(a, branch_de(12), branch_de(29)))
        self.assertIn("a12.txt", a.git("ls-tree", "-r", "--name-only", branch_de(29)))

    def test_c4_mergeada_em_origin_base_volta_para_origin(self):
        self.a = a = Ambiente([tarefa(11, status="feita", branch=branch_de(11)),
                               tarefa(12, depende_de=[11])])
        criar_branch(a, branch_de(11))  # sem commit novo: ja esta contida em origin/staging
        a.cenario({EXEC % 12: [ok(toca={"f12.txt": "x"})]})
        a.rodar_py()
        self.assertEqual(a.tar(12)["status"], "feita")
        self.assertEqual(a.git("rev-parse", branch_de(12) + "^"), a.git("rev-parse", "origin/staging"))
        self.assertNotIn("parte da branch", a.md())

    def test_c5_base_sem_dependencia_bloqueia_sem_sessao(self):
        # spec 003 (R-04): a #12 e a #11 foram feitas em noites anteriores, cada uma saida de origin/staging;
        # a base da #14 e a #11 (ultima na fila) e o merge da #12 conflita: aborta e bloqueia sem sessao.
        self.a = a = Ambiente([tarefa(12, status="feita", branch=branch_de(12)),
                               tarefa(11, status="feita", branch=branch_de(11)),
                               tarefa(14, depende_de=[11, 12])])
        criar_branch(a, branch_de(12), arquivo="x.txt", texto="da 12\n")
        criar_branch(a, branch_de(11), arquivo="x.txt", texto="da 11\n")
        a.cenario({EXEC % 14: [ok(toca={"f14.txt": "x"})]})
        a.rodar_py()
        self.assertEqual(a.tar(14)["status"], "bloqueada")
        self.assertEqual(len(a.sessoes(EXEC % 14)), 0)
        self.assertIn("a base não contém a #12", a.md())
        self.assertIn("· #14 ·", a.md())

    def test_c6_retomada_recebe_merge_da_dependencia_atualizada(self):
        self.a = a = Ambiente([tarefa(12, status="feita", branch=branch_de(12)),
                               tarefa(13, depende_de=[12], branch=branch_de(13))])
        criar_branch(a, branch_de(12), arquivo="a12.txt")
        criar_branch(a, branch_de(13), base=branch_de(12), arquivo="a13.txt")
        commit_em(a, branch_de(12), "ajuste12.txt", "novo")
        self.assertFalse(contem(a, branch_de(12), branch_de(13)))
        a.cenario({EXEC % 13: [ok(toca={"f13.txt": "x"})]})
        a.rodar_py()
        self.assertEqual(a.tar(13)["status"], "feita")
        self.assertEqual(len(a.sessoes(EXEC % 13)), 1)
        self.assertTrue(contem(a, branch_de(12), branch_de(13)))
        self.assertIn("ajuste12.txt", a.git("ls-tree", "-r", "--name-only", branch_de(13)))

    def test_c6_conflito_aborta_merge_e_bloqueia(self):
        self.a = a = Ambiente([tarefa(12, status="feita", branch=branch_de(12)),
                               tarefa(13, depende_de=[12], branch=branch_de(13))])
        criar_branch(a, branch_de(12), arquivo="x.txt", texto="base\n")
        criar_branch(a, branch_de(13), base=branch_de(12), arquivo="x.txt", texto="da 13\n")
        commit_em(a, branch_de(12), "x.txt", "da 12\n")
        a.cenario({EXEC % 13: [ok(toca={"f13.txt": "x"})]})
        a.rodar_py()
        self.assertEqual(a.tar(13)["status"], "bloqueada")
        self.assertEqual(len(a.sessoes(EXEC % 13)), 0)
        self.assertIn("· #13 ·", a.md())
        self.assertIn("a base não contém a #12", a.md())
        self.assertEqual(a.git("status", "--porcelain", cwd=a.wt), "")


if __name__ == "__main__":
    unittest.main()
