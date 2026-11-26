"""Achados da revisao da spec 002: pai do PR depois de ajuste (1), trem atualizado em ordem (7),
tarefa feita nunca rebaixada (4) e dependente de tarefa tirada da fila (6)."""
import os
import re
import subprocess
import unittest

from ambiente import Ambiente, md_com, tarefa, SUFIXO_OPUS
from test_ajuste import AJUSTAR, PUBLICAR, AUT, prompts
from test_noite import Base, EXEC, ok
from test_validador import Base as ValBase, issue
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

    def test_achado4_excecao_no_ajuste_mantem_feita_e_dependente_fica_parada(self):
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
        # spec 003 R-07: a pendência aberta da #11 (feita) trava quem depende dela
        self.assertEqual(len(a.sessoes(EXEC % 12)), 0)
        self.assertEqual(a.tar(12)["status"], "pendente")

    def test_achado4_tres_ajustes_sem_mudanca_nao_desistem_da_feita(self):
        self.a = a = Ambiente([tarefa(11, status="feita", pr=38, branch=B11, ajuste_pendente=True),
                               tarefa(12, depende_de=[11])], autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        a.cenario({AJUSTAR % 11: [{"status": "continuar"}] * 5, EXEC % 12: [ok(toca={"f12.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = a.tar(11)
        self.assertEqual(t["status"], "feita")
        self.assertFalse(t["ajuste_pendente"])  # spec 003 R-01: ajuste que para desliga; resposta nova liga
        self.assertEqual(len(a.sessoes(AJUSTAR % 11)), 3)
        self.assertIn("· #11 ·", a.md())
        # spec 003 R-07: a pendência aberta da #11 (feita) trava quem depende dela
        self.assertEqual(len(a.sessoes(EXEC % 12)), 0)
        self.assertEqual(a.tar(12)["status"], "pendente")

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


REV11 = "/pr-reviewer " + B11 + SUFIXO_OPUS


class TestAchados2358(ValBase):
    def test_achado2_resposta_em_feita_com_publicar_pendente_ajusta_antes_de_publicar(self):
        self.a = a = Ambiente([tarefa(12, status="feita", branch=B12, publicar_pendente=True,
                                      revisao_feita=True)], autorizacoes=AUT)
        criar_branch(a, B12, arquivo="f12.txt")
        a.escrever_md(md_com([(20, 12, "Tarefa 12", "Segurar o PR até ligar o banco real")]))
        a.cenario({AJUSTAR % 12: [ok(toca={"aj12.txt": "1"})], PUBLICAR % 12: [{"texto": "ok", "pr": 40}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(prompts(a), [AJUSTAR % 12, PUBLICAR % 12])
        self.assertEqual(a.sessoes("/pr-reviewer " + B12), [])
        t = a.tar(12)
        self.assertEqual(t["status"], "feita")
        self.assertFalse(t["ajuste_pendente"])
        self.assertFalse(t["publicar_pendente"])

    def _ajuste_sem_pr(self, **kw):
        a = Ambiente([tarefa(11, status="feita", branch=B11, **kw)], autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        a.escrever_md(md_com([(1, 11, "Tarefa 11", "use 2 casas")]))
        a.cenario({AJUSTAR % 11: [ok(toca={"aj.txt": "1"})], REV11: [{"texto": "revisado"}],
                   PUBLICAR % 11: [{"texto": "ok", "pr": 38}]})
        return a

    def test_ajuste_em_tarefa_nunca_revisada_revisa_uma_vez(self):
        self.a = a = self._ajuste_sem_pr()
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(prompts(a), [AJUSTAR % 11, REV11, PUBLICAR % 11])

    def test_ajuste_em_tarefa_ja_revisada_nao_revisa(self):
        self.a = a = self._ajuste_sem_pr(revisao_feita=True)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(prompts(a), [AJUSTAR % 11, PUBLICAR % 11])

    def _legado(self, com_relatorio):
        a = Ambiente([tarefa(11, status="feita", branch=B11, publicar_pendente=True)], autorizacoes=AUT)
        criar_branch(a, B11, arquivo="f11.txt")
        if com_relatorio:
            pasta = os.path.join(a.repo, ".git", "pr-reviewer")
            os.makedirs(pasta)
            with open(os.path.join(pasta, "noite-11-tarefa-11-abc1234.md"), "w") as f:
                f.write("relatório\n")
        a.cenario({REV11: [{"texto": "revisado"}], PUBLICAR % 11: [{"texto": "ok", "pr": 38}]})
        return a

    def test_achado3_tarefa_legada_com_relatorio_da_pr_reviewer_nao_revisa_de_novo(self):
        self.a = a = self._legado(True)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(prompts(a), [PUBLICAR % 11])

    def test_achado3_tarefa_legada_sem_relatorio_revisa(self):
        self.a = a = self._legado(False)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(prompts(a), [REV11, PUBLICAR % 11])

    def test_achado5_divida_paga_na_ponta_do_trem_nao_recusa(self):
        self.a = a = Ambiente([tarefa(12, status="feita", branch=B12),
                               tarefa(13, status="feita", branch=B13, depende_de=[12])])
        criar_branch(a, B12, arquivo="e2e.test.ts", texto="// noite-divida: #13 e2e\n")
        criar_branch(a, B13, base=B12, arquivo="e2e.test.ts", texto="it('x')\n")
        r = self.launcher(a, [issue(12), issue(13, "CLOSED")])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_achado5_divida_na_ponta_do_trem_com_issue_fechada_recusa(self):
        self.a = a = Ambiente([tarefa(12, status="feita", branch=B12),
                               tarefa(13, status="feita", branch=B13, depende_de=[12])])
        criar_branch(a, B12, arquivo="e2e.test.ts", texto="it('x')\n")
        criar_branch(a, B13, base=B12, arquivo="e2e.test.ts", texto="// noite-divida: #13 e2e\n")
        r = self.launcher(a, [issue(12), issue(13, "CLOSED")])
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("dívida esquecida: e2e.test.ts:1 aponta para a #13, fechada", r.stderr)

    def test_achado8_notas_depois_da_secao_de_puladas_sobrevivem_a_outro_finalizar(self):
        self.a = a = Ambiente([tarefa(11, status="bloqueada"), tarefa(12, depende_de=[11])])
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("#12 pulada: depende da #11", a.md())
        with open(a.md_path, "a") as f:
            f.write("\nA revisão (/pr-reviewer) da #11 falhou; o PR não foi aberto.\n")
        fila = a.fila()  # noite retomada: o orquestrador caiu antes de concluir
        fila["noite_atual"] = re.search(r"noite-id: (\S+) -->", a.md()).group(1)
        a.salvar_fila(fila)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        md = a.md()
        self.assertIn("A revisão (/pr-reviewer) da #11 falhou", md)
        self.assertEqual(md.count("#12 pulada"), 1)


if __name__ == "__main__":
    unittest.main()
