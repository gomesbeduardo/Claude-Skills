"""Spec 003, fatia A: R-01 a R-04 (criterios C1 a C7)."""
import importlib.util
import json
import os
import shutil
import sys
import unittest

from ambiente import Ambiente, NOITE_PY, tarefa
from test_noite import Base, EXEC, ok
from test_trem import branch_de, contem, criar_branch

AUT = {"push_branch": True, "abrir_pr": True}
AJUSTAR = "/modo-noite ajustar #%d"
PUBLICAR = "/modo-noite publicar #%d"


def rev(i, base=None):
    if base:
        return "/pr-reviewer base=%s %s" % (base, branch_de(i))
    return "/pr-reviewer %s" % branch_de(i)


def carregar_noite():
    spec = importlib.util.spec_from_file_location("noite_mod", NOITE_PY)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def responder(a, texto):
    md = a.md().replace("**Resposta:** \n", "**Resposta:** %s\n" % texto, 1)
    a.escrever_md(md)


class TestR01(Base):
    def _amb(self):
        a = Ambiente([tarefa(18, status="feita", branch=branch_de(18), ajuste_pendente=True,
                             publicar_pendente=True)], autorizacoes=AUT, teto_noite_horas=0.003)
        criar_branch(a, branch_de(18), arquivo="f18.txt")
        a.cenario({AJUSTAR % 18: [{"status": "bloqueada", "resumo": "qual formato?"}]})
        return a

    def test_003_c1_ajustar_nao_repete(self):
        self.a = a = self._amb()
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        prompts = [s["prompt"] for s in a.sessoes()]
        self.assertEqual(prompts, [AJUSTAR % 18], "sessoes: %d" % len(prompts))
        self.assertFalse(a.tar(18)["ajuste_pendente"])
        self.assertEqual(a.tar(18)["status"], "feita")

    def test_003_c2_resposta_nova_liga_ajuste_de_novo(self):
        self.a = a = self._amb()
        a.rodar_py()
        self.assertEqual(len(a.sessoes(AJUSTAR % 18)), 1)
        self.assertFalse(a.tar(18)["ajuste_pendente"])
        responder(a, "use 2 casas")
        # a retomada liga o ajuste de novo
        fila_antes = a.fila()
        n = carregar_noite().Noite(a.repo)
        n.retomada(a.md())
        self.assertTrue(a.tar(18)["ajuste_pendente"])
        a.salvar_fila(fila_antes)
        # e a noite seguinte abre exatamente mais uma sessao ajustar
        a.cenario({AJUSTAR % 18: [{"status": "bloqueada", "resumo": "ainda nao sei"}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.sessoes(AJUSTAR % 18)), 2)
        self.assertEqual(a.sessoes(PUBLICAR % 18), [])


class TestR02(Base):
    def test_003_c3_teto_de_sessoes_por_tarefa(self):
        self.a = a = Ambiente([tarefa(25), tarefa(26)], teto_noite_horas=0.003)
        a.cenario({EXEC % 25: [{"status": "continuar", "unico": True}],
                   EXEC % 26: [ok(toca={"f26.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.sessoes(EXEC % 25)), 4)
        self.assertEqual(a.tar(25)["status"], "pendente")
        self.assertIn("#25 parou no teto de 4 sessões nesta noite", a.md())
        self.assertEqual(len(a.sessoes(EXEC % 26)), 1)
        prompts = [s["prompt"] for s in a.sessoes()]
        self.assertLess(max(i for i, p in enumerate(prompts) if p == EXEC % 25),
                        prompts.index(EXEC % 26))

    def test_003_c3_campo_teto_sessoes_tarefa_da_fila(self):
        self.a = a = Ambiente([tarefa(25)], teto_noite_horas=0.003, teto_sessoes_tarefa=2)
        a.cenario({EXEC % 25: [{"status": "continuar", "unico": True}]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes(EXEC % 25)), 2)
        self.assertIn("#25 parou no teto de 2 sessões nesta noite", a.md())


class TestR03(Base):
    def _fila(self, **kw):
        n = carregar_noite()
        f = {"projeto": "p", "base": "staging", "tarefas": [tarefa(11)]}
        f.update(kw)
        return n.validar_fila(f)

    def test_003_c4_teto_acima_do_padrao_sem_motivo(self):
        erros = self._fila(teto_sessao_min=120)
        self.assertIn("teto_sessao_min 120 acima do padrão 90: explique em motivo_tetos", erros)

    def test_003_c4_turnos_e_tentativas(self):
        erros = self._fila(teto_turnos=250, tentativas_max=5)
        self.assertIn("teto_turnos 250 acima do padrão 150: explique em motivo_tetos", erros)
        self.assertIn("tentativas_max 5 acima do padrão 3: explique em motivo_tetos", erros)

    def test_003_c4_com_motivo_ou_no_padrao_passa(self):
        self.assertEqual(self._fila(teto_sessao_min=120, motivo_tetos="spec grande"), [])
        self.assertEqual(self._fila(teto_sessao_min=90, teto_turnos=150, tentativas_max=3), [])

    def test_003_c4_noite_recusa_fila(self):
        self.a = a = Ambiente([tarefa(11)], teto_sessao_min=120)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("teto_sessao_min 120 acima do padrão 90: explique em motivo_tetos", r.stdout + r.stderr)
        self.assertEqual(a.sessoes(), [])


def feita(i, **kw):
    return tarefa(i, status="feita", branch=branch_de(i), **kw)


def env_de(a, prompt):
    return a.sessoes(prompt)[0]["env"]


class TestR04(Base):
    def test_003_c5_base_sem_dependencia_direta_sai_da_origin(self):
        self.a = a = Ambiente([feita(15), feita(17), feita(18), feita(22),
                               tarefa(20, depende_de=[15, 17, 22])], autorizacoes=AUT)
        for i in (15, 17, 22):
            criar_branch(a, branch_de(i))  # sem commit novo: ja contidas em origin/staging
        criar_branch(a, branch_de(18), arquivo="a18.txt")
        a.cenario({EXEC % 20: [ok(toca={"f20.txt": "x"})], rev(20): [{"texto": "revisado"}],
                   PUBLICAR % 20: [{"texto": "aberto", "pr": 50}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(20)["status"], "feita")
        self.assertFalse(contem(a, branch_de(18), branch_de(20)))
        self.assertTrue(contem(a, "origin/staging", branch_de(20)))
        self.assertEqual(env_de(a, PUBLICAR % 20)["NOITE_PR_BASE"], "staging")
        self.assertEqual(a.tar(20)["pr_base"], "staging")

    def test_003_c6_dependencia_direta_nao_mergeada_serve_de_base(self):
        self.a = a = Ambiente([feita(22, pr=39), tarefa(20, depende_de=[22])], autorizacoes=AUT)
        criar_branch(a, branch_de(22), arquivo="a22.txt")
        b = branch_de(22)
        a.cenario({EXEC % 20: [ok(toca={"f20.txt": "x"})], rev(20, b): [{"texto": "revisado"}],
                   PUBLICAR % 20: [{"texto": "aberto", "pr": 50}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(20)["status"], "feita")
        self.assertTrue(contem(a, b, branch_de(20)))
        self.assertEqual(env_de(a, PUBLICAR % 20)["NOITE_PR_BASE"], b)
        self.assertEqual(env_de(a, PUBLICAR % 20)["NOITE_PR_PAI"], "39")
        self.assertEqual(a.tar(20)["pr_base"], b)

    def test_003_c7_duas_dependencias_base_na_ultima_e_merge_da_outra(self):
        self.a = a = Ambiente([feita(17), feita(22), tarefa(20, depende_de=[17, 22])])
        criar_branch(a, branch_de(17), arquivo="a17.txt")
        criar_branch(a, branch_de(22), arquivo="a22.txt")
        a.cenario({EXEC % 20: [ok(toca={"f20.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(20)["status"], "feita")
        self.assertTrue(contem(a, branch_de(22), branch_de(20)))
        self.assertTrue(contem(a, branch_de(17), branch_de(20)))
        arqs = a.git("ls-tree", "-r", "--name-only", branch_de(20))
        self.assertIn("a17.txt", arqs)
        self.assertIn("a22.txt", arqs)

    def test_003_c7_conflito_aborta_e_bloqueia_citando_a_dependencia(self):
        self.a = a = Ambiente([feita(17), feita(22), tarefa(20, depende_de=[17, 22])])
        criar_branch(a, branch_de(17), arquivo="x.txt", texto="da 17\n")
        criar_branch(a, branch_de(22), arquivo="x.txt", texto="da 22\n")
        a.cenario({EXEC % 20: [ok(toca={"f20.txt": "x"})]})
        a.rodar_py()
        self.assertEqual(a.tar(20)["status"], "bloqueada")
        self.assertEqual(len(a.sessoes(EXEC % 20)), 0)
        self.assertIn("· #20 ·", a.md())
        self.assertIn("a base não contém a #17", a.md())
        self.assertEqual(a.git("status", "--porcelain", cwd=a.wt), "")


if __name__ == "__main__":
    unittest.main()
