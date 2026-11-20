"""Merge automatico opt-in (autorizacoes.merge_automatico), autorizado pelo responsavel em 20/11/2026."""
import json
import unittest

from ambiente import Ambiente, tarefa
from test_noite import Base, EXEC, ok

APROVADO = "## Revisão\n- PR reviewer (Fable): **aprovado**\n"
AUT = {"push_branch": True, "abrir_pr": True, "merge_automatico": True}
VERDE = [{"name": "ci", "bucket": "pass"}, {"name": "lint", "bucket": "skipping"}]


def view(base="staging", body=APROVADO, state="OPEN", draft=False):
    return {"state": state, "baseRefName": base, "body": body, "headRefOid": "abc", "isDraft": draft}


def cena(issue=11, pr=58):
    return {EXEC % issue: [ok(toca={"s%d.txt" % issue: "1"})],
            "/pr-reviewer noite/%d-tarefa-%d" % (issue, issue): [{"texto": "revisado"}],
            "/modo-noite publicar #%d" % issue: [{"texto": "aberto", "pr": pr}]}


def merges(a):
    return [r for r in a.registros("gh") if r["argv"][:2] == ["pr", "merge"]]


class TestMerge(Base):
    def rodar(self, a, view_=None, checks=None, merge="ok"):
        env = {"FAKE_GH_MERGE": merge,
               "FAKE_GH_PRVIEW": json.dumps({"58": view_ if view_ is not None else view()}),
               "FAKE_GH_CHECKS": json.dumps({"58": VERDE if checks is None else checks})}
        r = a.rodar_py(NOITE_TESTE_SEM_SLEEP="1", **env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def test_flag_desligada_nao_mescla(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"push_branch": True, "abrir_pr": True})
        a.cenario(cena())
        self.rodar(a)
        self.assertEqual(merges(a), [])
        self.assertFalse(a.tar(11).get("mergeado"))

    def test_mescla_com_veredito_ci_verde_e_base(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        a.cenario(cena())
        self.rodar(a)
        self.assertEqual([m["argv"] for m in merges(a)], [["pr", "merge", "58", "--merge", "--delete-branch"]])
        self.assertTrue(a.tar(11)["mergeado"])
        self.assertIn("PR #58 da #11 mesclado na staging", a.md())
        self.assertIn("#58 (mesclado)", a.md())

    def test_veredito_ausente_ou_bloqueado_nao_mescla(self):
        for corpo in ("sem veredito\n", "- PR reviewer (Fable): **bloqueado**\n"):
            self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
            a.cenario(cena())
            self.rodar(a, view_=view(body=corpo))
            self.assertEqual(merges(a), [])
            self.assertIn("veredito", a.md())
            a.limpar()

    def test_aprovado_com_ajustes_mescla(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        a.cenario(cena())
        self.rodar(a, view_=view(body="- PR reviewer (Fable): **aprovado com ajustes**\n"))
        self.assertEqual([m["argv"] for m in merges(a)], [["pr", "merge", "58", "--merge", "--delete-branch"]])
        self.assertTrue(a.tar(11)["mergeado"])

    def test_bloqueado_e_dispensado_nao_mesclam(self):
        for v in ("bloqueado", "dispensado", "reprovado", "aprovado com ressalvas"):
            self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
            a.cenario(cena())
            self.rodar(a, view_=view(body="- PR reviewer (Opus): **%s**\n" % v))
            self.assertEqual(merges(a), [], v)
            a.limpar()

    def test_ci_falhando_nao_mescla_e_nomeia_o_check(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        a.cenario(cena())
        self.rodar(a, checks=[{"name": "e2e", "bucket": "fail"}, {"name": "ci", "bucket": "pass"}])
        self.assertEqual(merges(a), [])
        self.assertIn("e2e", a.md())

    def test_ci_pendente_espera_e_depois_mescla(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        a.cenario(cena())
        pend = [{"name": "ci", "bucket": "pending"}]
        self.rodar(a, checks=[pend, pend, VERDE])
        self.assertEqual(len(merges(a)), 1)
        self.assertTrue(a.tar(11)["mergeado"])

    def test_sem_checks_mescla(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        a.cenario(cena())
        self.rodar(a, checks=[])
        self.assertEqual(len(merges(a)), 1)

    def test_rascunho_nao_mescla(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        a.cenario(cena())
        self.rodar(a, view_=view(draft=True))
        self.assertEqual(merges(a), [])
        self.assertIn("rascunho", a.md())

    def test_merge_falhando_anota_e_a_noite_segue(self):
        self.a = a = Ambiente([tarefa(11), tarefa(12)], autorizacoes=AUT)
        c = cena()
        c.update({EXEC % 12: [ok(toca={"s12.txt": "1"})]})
        a.cenario(c)
        self.rodar(a, merge="falha")
        self.assertFalse(a.tar(11).get("mergeado"))
        self.assertEqual(a.tar(12)["status"], "feita")
        self.assertIn("merge do PR #58 falhou", a.md())

    def test_base_e_outra_branch_nao_mescla_e_depois_do_religar_mescla(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=AUT)
        a.cenario(cena())
        # leituras do PR: base empilhada logo apos publicar; na volta do laco, ja religado para staging
        self.rodar(a, view_=[view(base="noite/10-x"), view()])
        self.assertEqual(len(merges(a)), 1)
        self.assertIn("a base é noite/10-x", a.md())
        self.assertTrue(a.tar(11)["mergeado"])


if __name__ == "__main__":
    unittest.main()
