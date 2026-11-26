"""Spec 002, fatia 4: PR empilhado (R-11, C13 a C15) e revisao_feita (complemento de R-08)."""
import json
import re
import unittest

from ambiente import Ambiente, tarefa, SUFIXO_OPUS
from test_noite import Base, EXEC, ok
from test_trem import criar_branch

AUT = {"push_branch": True, "abrir_pr": True}
B11 = "noite/11-tarefa-11"
B12 = "noite/12-tarefa-12"
PUB = "/modo-noite publicar #%d"


def feita11(**kw):
    return tarefa(11, status="feita", pr=38, branch=B11, **kw)


def linha(md, issue):
    return next(l for l in md.splitlines() if l.startswith("| #%d " % issue))


def gh_edits(a):
    return [r["argv"] for r in a.registros("gh") if r["argv"][:2] == ["pr", "edit"]]


class TestC13(Base):
    def test_c13_pr_empilhado_usa_branch_da_fatia_de_baixo(self):
        self.a = a = Ambiente([feita11(), tarefa(12, depende_de=[11])], autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        rev = "/pr-reviewer base=%s %s" % (B11, B12) + SUFIXO_OPUS
        a.cenario({EXEC % 12: [ok(toca={"f12.txt": "1"})], rev: [{"texto": "revisado"}],
                   PUB % 12: [{"texto": "aberto", "pr": 39}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.sessoes(rev)), 1, [s["prompt"] for s in a.sessoes()])
        for prompt in (rev, PUB % 12):
            env = a.sessoes(prompt)[0]["env"]
            self.assertEqual(env["NOITE_PR_BASE"], B11)
            self.assertEqual(env["NOITE_PR_PAI"], "38")
        self.assertEqual(a.tar(12)["pr"], 39)
        self.assertEqual(a.tar(12)["pr_base"], B11)
        cols = [c.strip() for c in linha(a.md(), 12).split("|")]
        self.assertIn(B11, cols)


class TestC14(Base):
    def _mergear_11(self, a):
        a.git("push", "-q", "origin", B11)
        a.git("merge", "-q", "--ff-only", B11)
        a.git("push", "-q", "origin", "staging")

    def _amb(self, **kw12):
        a = Ambiente([feita11(), tarefa(12, status="feita", pr=39, branch=B12, depende_de=[11], **kw12)],
                     autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        criar_branch(a, B12, base=B11, arquivo="f12.txt")
        return a

    def test_c14_retarget_quando_base_mergeada(self):
        self.a = a = self._amb(pr_base=B11)
        self._mergear_11(a)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(gh_edits(a), [["pr", "edit", "39", "--base", "staging"]])
        self.assertEqual(a.tar(12)["pr_base"], "staging")
        self.assertRegex(a.md(), r"(?s)#39.*staging|staging.*#39")
        self.assertIn("--base staging", a.md())
        self.assertEqual(a.sessoes(), [])

    def test_c14_base_ainda_nao_mergeada_nao_troca(self):
        self.a = a = self._amb(pr_base=B11)
        a.git("push", "-q", "origin", B11)
        a.rodar_py()
        self.assertEqual(gh_edits(a), [])
        self.assertEqual(a.tar(12)["pr_base"], B11)

    def test_c14_base_lida_do_gh_quando_nao_gravada(self):
        self.a = a = self._amb()
        self._mergear_11(a)
        r = a.rodar_py(FAKE_GH_PRBASE=json.dumps({"39": B11}))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(gh_edits(a), [["pr", "edit", "39", "--base", "staging"]])

    def test_c14_pr_ja_na_base_da_fila_nao_chama_edit(self):
        self.a = a = self._amb()
        self._mergear_11(a)
        a.rodar_py(FAKE_GH_PRBASE=json.dumps({"39": "staging"}))
        self.assertEqual(gh_edits(a), [])


class TestC15(Base):
    def test_c15_sem_pai_usa_base_da_fila(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        rev = "/pr-reviewer %s" % B11 + SUFIXO_OPUS
        a.cenario({EXEC % 11: [ok(toca={"f11.txt": "1"})], rev: [{"texto": "revisado"}],
                   PUB % 11: [{"pr": 38}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.sessoes(rev)), 1, [s["prompt"] for s in a.sessoes()])
        for prompt in (rev, PUB % 11):
            env = a.sessoes(prompt)[0]["env"]
            self.assertEqual(env["NOITE_PR_BASE"], "staging")
            self.assertEqual(env["NOITE_PR_PAI"], "")
        self.assertEqual(a.tar(11)["pr_base"], "staging")
        self.assertIn("staging", linha(a.md(), 11))


class TestRevisaoFeita(Base):
    def test_revisao_ok_marca_revisao_feita_mesmo_com_publicar_bloqueado(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        rev = "/pr-reviewer %s" % B11
        a.cenario({EXEC % 11: [ok(toca={"f11.txt": "1"})], rev: [{"texto": "revisado"}],
                   PUB % 11: [{"status": "bloqueada", "resumo": "sem permissão"}]})
        a.rodar_py()
        t = a.tar(11)
        self.assertTrue(t["revisao_feita"])
        self.assertTrue(t["publicar_pendente"])

    def test_revisao_feita_pula_revisao_no_publicar_repetido(self):
        self.a = a = Ambiente([feita11(publicar_pendente=True, revisao_feita=True)], autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        a.cenario({PUB % 11: [{"pr": 38}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([s["prompt"] for s in a.sessoes()], [PUB % 11])
        self.assertFalse(a.tar(11)["publicar_pendente"])

    def test_revisao_falhou_repete_revisao(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        rev = "/pr-reviewer %s" % B11 + SUFIXO_OPUS
        a.cenario({EXEC % 11: [ok(toca={"f11.txt": "1"})], rev: [{"is_error": True, "subtype": "error"}]})
        a.rodar_py()
        t = a.tar(11)
        self.assertFalse(t.get("revisao_feita"))
        self.assertTrue(t["publicar_pendente"])
        self.assertEqual(a.sessoes(PUB % 11), [])
        # noite seguinte: o estado gravado segue para a revisao de novo
        a.virar_noite()
        a.cenario({rev: [{"texto": "revisado"}], PUB % 11: [{"pr": 38}]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes(rev)), 2, [s["prompt"] for s in a.sessoes()])
        self.assertTrue(a.tar(11)["revisao_feita"])


if __name__ == "__main__":
    unittest.main()
