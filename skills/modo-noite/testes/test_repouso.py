"""Repouso da maquina: o tempo suspenso nao conta no teto da noite nem como tentativa; energia do GNOME."""
import json
import os
import sys
import time
import unittest
from unittest import mock

from ambiente import Ambiente, tarefa, SKILL
from test_noite import Base, EXEC, ok

sys.path.insert(0, SKILL)
import noite  # noqa: E402


def escrever(path, texto):
    with open(path, "w") as f:
        f.write(texto)


class TestElapsed(Base):
    def _noite(self):
        self.a = a = Ambiente([tarefa(11)])
        return noite.Noite(a.repo)

    def test_elapsed_desconta_o_tempo_suspenso(self):
        n = self._noite()
        n.susp_inicio = 1000.0
        with mock.patch.object(noite, "suspenso_total", return_value=1000.0):
            antes = n.elapsed()
        with mock.patch.object(noite, "suspenso_total", return_value=1000.0 + 3420):
            depois = n.elapsed()
        self.assertAlmostEqual(antes - depois, 3420, delta=2)

    def test_elapsed_reboot_nao_desconta(self):
        n = self._noite()
        n.susp_inicio = 5000.0
        with mock.patch.object(noite, "suspenso_total", return_value=10.0):
            e = n.elapsed()
        self.assertGreaterEqual(e, 0)
        self.assertLess(e, 5)


class TestMarca(Base):
    def _rodar(self, susp_arq, marca):
        self.a = a = Ambiente([tarefa(11)], teto_noite_horas=1, noite_atual="N1")
        a.cenario({EXEC % 11: [ok()]})
        os.makedirs(os.path.join(a.repo, ".noite"), exist_ok=True)
        arq = os.path.join(a.tmp, "susp")
        escrever(arq, str(susp_arq))
        mp = os.path.join(a.repo, ".noite", "noite-inicio.json")
        escrever(mp, json.dumps(marca))
        a.rodar_py(NOITE_TESTE_SUSPENSO_ARQ=arq)
        return a, mp

    def test_marca_nova_grava_susp(self):
        a, mp = self._rodar(777.5, {"noite_id": "outra", "epoch": time.time()})
        self.assertEqual(json.load(open(mp))["susp"], 777.5)

    def test_retomada_le_susp_da_marca(self):
        # ja passaram 2h (teto 1h), mas 2h foram de repouso: a noite ainda tem folga
        a, mp = self._rodar(7200, {"noite_id": "N1", "epoch": time.time() - 7200, "susp": 0})
        self.assertEqual(len(a.sessoes()), 1)

    def test_retomada_sem_susp_usa_o_atual(self):
        a, mp = self._rodar(7200, {"noite_id": "N1", "epoch": time.time() - 7200})
        self.assertEqual(len(a.sessoes()), 0)


class TestSessaoCortadaAposRepouso(Base):
    CORTA = {"sleep": 30, "suspende": 120, "status": "pronto"}

    def _amb(self, passos, **kw):
        self.a = a = Ambiente([tarefa(11)], teto_sessao_min=0.03, **kw)
        a.cenario({EXEC % 11: passos})
        a.rodar_py(NOITE_TESTE_SUSPENSO_ARQ=os.path.join(a.tmp, "susp"))
        return a

    def test_timeout_apos_repouso_nao_conta_e_roda_de_novo(self):
        a = self._amb([self.CORTA, ok(toca={"s.txt": "1"})], tentativas_max=1)
        self.assertEqual(a.tar(11)["tentativas"], 0)
        self.assertEqual(a.tar(11)["status"], "feita")
        self.assertEqual(len(a.sessoes()), 2)
        self.assertIn("repouso da máquina", a.md())

    def test_quarto_caso_conta_normalmente(self):
        a = self._amb([self.CORTA] * 4, tentativas_max=1)
        self.assertEqual(len(a.sessoes()), 4)
        self.assertEqual(a.tar(11)["tentativas"], 1)
        self.assertEqual(a.tar(11)["status"], "desistida")

    def test_timeout_sem_repouso_conta_tentativa(self):
        a = self._amb([{"sleep": 30, "status": "pronto"}], tentativas_max=1)
        self.assertEqual(a.tar(11)["tentativas"], 1)
        self.assertEqual(a.tar(11)["status"], "desistida")
        self.assertNotIn("repouso da máquina", a.md())


CG = "0::/user.slice/user-1000.slice/user@1000.service/app.slice/claude-noite-proj.service\n"


class TestEnergia(Base):
    def _rodar(self, cgroup=CG, **env):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok()]})
        cg = os.path.join(a.tmp, "cgroup")
        escrever(cg, cgroup)
        a.rodar_py(NOITE_TESTE_CGROUP=cg, **env)
        return a

    def test_liga_unidade_auxiliar_com_bindsto_e_execstop(self):
        a = self._rodar()
        runs = a.registros("systemd-run")
        self.assertEqual(len(runs), 1)
        argv = runs[0]["argv"]
        self.assertIn("claude-noite-energia-proj.service", argv)
        for p in ("BindsTo=claude-noite-proj.service", "After=claude-noite-proj.service",
                  "Type=oneshot", "RemainAfterExit=yes"):
            self.assertIn(p, argv)
        stops = [x for x in argv if x.startswith("ExecStop=")]
        self.assertEqual(len(stops), 2)
        self.assertTrue(any("sleep-inactive-battery-type suspend" in x for x in stops))
        self.assertTrue(any("sleep-inactive-ac-type suspend" in x for x in stops))
        self.assertIn("nothing", argv[-1])
        self.assertTrue(any(r["argv"][:2] == ["--user", "stop"] and "claude-noite-energia-proj.service" in r["argv"]
                            for r in a.registros("systemctl")))

    def test_sem_cgroup_da_unidade_nao_faz_nada(self):
        a = self._rodar(cgroup="0::/user.slice/session-3.scope\n")
        self.assertEqual(a.registros("systemd-run"), [])
        self.assertEqual(a.registros("gsettings"), [])

    def test_ja_em_nothing_nao_cria_unidade(self):
        a = self._rodar(FAKE_GS_BATTERY="nothing", FAKE_GS_AC="nothing")
        self.assertEqual(a.registros("systemd-run"), [])

    def test_falha_na_leitura_nao_cria_unidade_nem_quebra(self):
        a = self._rodar(FAKE_GS_FALHA="1")
        self.assertEqual(a.registros("systemd-run"), [])
        self.assertEqual(a.tar(11)["status"], "feita")


if __name__ == "__main__":
    unittest.main()
