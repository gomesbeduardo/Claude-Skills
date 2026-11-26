"""Spec 002, fatia 5: teste reduzido vira divida com dono (R-12, C16 a C18) e seguranca do retarget."""
import json
import os
import unittest

from ambiente import Ambiente, md_com, tarefa
from test_noite import Base, EXEC, ok
from test_pilha import AUT, B11, B12, feita11, gh_edits
from test_trem import criar_branch
from test_validador import Base as ValBase, issue

ARQ = "tests/t55.test.ts"
AJUSTAR = "/modo-noite ajustar #%d"


def com_marca(a, n=14, texto=None):
    """Põe o teste reduzido, com a marca, em origin/staging e no checkout."""
    p = os.path.join(a.repo, ARQ)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(texto or "// noite-divida: #%d T55 sobre conta\nit('x', () => {})\n" % n)
    a.git("add", ARQ)
    a.git("commit", "-q", "-m", "teste reduzido")
    a.git("push", "-q", "origin", "staging")


def rodar(self, a, *numeros):
    """rodar_py com o gh falso listando as issues (a fila precisa existir no gh)."""
    return a.rodar_py(**self.issues(a, [issue(n) for n in numeros]))


class TestC16C17(ValBase):
    def test_c16_divida_aberta_impede_feita(self):
        self.a = a = Ambiente([tarefa(14)], tentativas_max=1)
        com_marca(a)
        a.cenario({EXEC % 14: [ok(toca={"f14.txt": "1"})]})
        r = rodar(self, a, 14)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = a.tar(14)
        self.assertNotEqual(t["status"], "feita")
        self.assertGreaterEqual(t["tentativas"], 1)
        self.assertIn("dívida aberta: %s:1" % ARQ, a.md())

    def test_c17_divida_paga_vira_feita(self):
        self.a = a = Ambiente([tarefa(14)])
        com_marca(a)
        a.cenario({EXEC % 14: [ok(toca={ARQ: "it('x', () => {})\n"})]})
        r = rodar(self, a, 14)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(14)["status"], "feita")

    def test_marca_de_outra_issue_nao_impede(self):
        self.a = a = Ambiente([tarefa(14)])
        com_marca(a, n=15)
        a.cenario({EXEC % 14: [ok(toca={"f14.txt": "1"})]})
        rodar(self, a, 14, 15)
        self.assertEqual(a.tar(14)["status"], "feita")

    def test_divida_bloqueia_fim_do_ajuste(self):
        self.a = a = Ambiente([tarefa(11, status="feita", pr=38, branch=B11)],
                              autorizacoes=AUT, tentativas_max=1)
        criar_branch(a, B11, arquivo="t55.test.ts", texto="// noite-divida: #11 falta a tabela\n")
        a.escrever_md(md_com([(1, 11, "Tarefa 11", "use 2 casas")]))
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})]})
        r = rodar(self, a, 11)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = a.tar(11)
        self.assertFalse(t["ajuste_pendente"])  # spec 003 R-01: ajuste que desiste desliga
        self.assertGreaterEqual(t["tentativas"], 1)
        self.assertEqual([x for x in a.sessoes() if "publicar" in x["prompt"]], [])


class TestC18(ValBase):
    def _msg(self, a, lista):
        com_marca(a, n=33, texto="// noite-divida: #33 T55 sobre conta\n")
        r = self.launcher(a, lista)
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])
        self.assertEqual(a.sessoes(), [])
        return r.stderr

    def test_c18_divida_esquecida_recusa_noite(self):
        self.a = a = Ambiente([tarefa(14)])
        err = self._msg(a, [issue(14), issue(33, "CLOSED")])
        self.assertIn("dívida esquecida: %s:1 aponta para a #33, fechada" % ARQ, err)

    def test_divida_para_issue_inexistente_recusa(self):
        self.a = a = Ambiente([tarefa(14)])
        err = self._msg(a, [issue(14)])
        self.assertIn("dívida esquecida: %s:1 aponta para a #33, que não existe" % ARQ, err)

    def test_divida_para_issue_aberta_passa(self):
        self.a = a = Ambiente([tarefa(14)])
        com_marca(a, n=33, texto="// noite-divida: #33 T55\n")
        r = self.launcher(a, [issue(14), issue(33)])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_divida_esquecida_em_branch_da_fila(self):
        self.a = a = Ambiente([tarefa(14, status="feita", branch=B11)])
        criar_branch(a, B11, arquivo="t55.test.ts", texto="# noite-divida: #33 falta\n")
        r = self.launcher(a, [issue(14), issue(33, "CLOSED")])
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("dívida esquecida: t55.test.ts:1 aponta para a #33, fechada", r.stderr)


class TestRetargetSemMerge(ValBase):
    def _amb(self):
        a = Ambiente([feita11(), tarefa(12, status="feita", pr=39, branch=B12, depende_de=[11], pr_base=B11)],
                     autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")  # B11 nunca vai para origin: "apagada"
        criar_branch(a, B12, base=B11, arquivo="f12.txt")
        return a

    def test_religar_base_apagada_sem_merge_nao_troca(self):
        self.a = a = self._amb()
        r = a.rodar_py(FAKE_GH_PRSTATE=json.dumps({"38": "OPEN"}), **self.issues(a, [issue(11), issue(12)]))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(gh_edits(a), [])
        self.assertEqual(a.tar(12)["pr_base"], B11)
        self.assertIn("sem merge", a.md())

    def test_religar_base_apagada_com_pr_mergeado_troca(self):
        self.a = a = self._amb()
        r = a.rodar_py(FAKE_GH_PRSTATE=json.dumps({"38": "MERGED"}), **self.issues(a, [issue(11), issue(12)]))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(gh_edits(a), [["pr", "edit", "39", "--base", "staging"]])
        self.assertEqual(a.tar(12)["pr_base"], "staging")


if __name__ == "__main__":
    unittest.main()
