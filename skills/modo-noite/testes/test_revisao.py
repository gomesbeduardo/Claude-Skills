"""Testes dos achados da revisao final (R1..R11 e extras)."""
import json
import os
import signal
import time
import unittest

from ambiente import Ambiente, md_com, tarefa, NOITE_PY
from test_noite import Base, EXEC, ok

CAB = ("# Noite de 17/11/2026\n<!-- noite-id: 20261117-2300 -->\n\nInício 23:00, fim 06:00. "
       "Parou por: fila concluída.\n\n## Resumo\n\n## Pendências (responda no campo Resposta)\n")
DET = "\n## Detalhe por tarefa\n"


def morto(pid):
    try:
        return "State:\tZ" in open("/proc/%d/status" % pid).read()
    except OSError:
        return True


class TestR1FalhaFechado(Base):
    def _recusa(self, corpo, esperado=None):
        self.a = a = Ambiente([tarefa(12, status="bloqueada")])
        a.escrever_md(CAB + corpo + DET)
        antes = a.fotografia()
        r = a.rodar_launcher()
        saida = r.stdout + r.stderr
        self.assertNotEqual(r.returncode, 0, saida)
        self.assertIn("linha", saida + "linha" if esperado is None else saida)
        self.assertEqual(antes, a.fotografia())
        self.assertEqual(a.registros("systemd-run"), [])
        return a, saida

    def test_R1_cabecalho_com_hifen(self):
        a, s = self._recusa("### P1 - #12 - Saldo\nPergunta: x\nResposta: cima\n")
        self.assertIn("linha", s)

    def test_R1_cabecalho_com_issue_por_extenso(self):
        a, s = self._recusa("### P1 · Issue #12 · Saldo\nPergunta: x\nResposta: cima\n")
        self.assertIn("linha", s)

    def _continua_aberta(self, corpo):
        """Spec 003 R-07: pendência sem resposta não recusa mais a noite; ela passa adiante, sem resposta,
        e a tarefa dela fica como está (antes o lançador recusava com código 2)."""
        self.a = a = Ambiente([tarefa(12, status="bloqueada")])
        a.escrever_md(CAB + corpo + DET)
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(12)["status"], "bloqueada")
        self.assertEqual(a.sessoes(), [])
        self.assertIn("### P1 · #12 · Saldo", a.md())

    def test_R1_resposta_seguida_de_obs_continua_aberta(self):
        self._continua_aberta("### P1 · #12 · Saldo\nPergunta: x\nResposta:\nObs: nada\n")

    def test_R1_resposta_seguida_de_parado_continua_aberta(self):
        self._continua_aberta("### P1 · #12 · Saldo\nPergunta: x\nResposta:\nParado: x\n")

    def test_R1_resposta_com_so_comentario_html_continua_aberta(self):
        self._continua_aberta("### P1 · #12 · Saldo\nPergunta: x\nResposta:\n<!-- responda -->\n")

    def test_R1_resposta_fora_de_bloco_valido_recusa(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada")])
        a.escrever_md(CAB + DET + "Resposta: sim\n")
        r = a.rodar_launcher()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("linha", r.stdout + r.stderr)

    def test_R1_noite_py_tambem_recusa_formato_ruim_sem_apagar_nada(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada")])
        a.escrever_md(CAB + "### P1 - #12 - Saldo\nResposta: cima\n" + DET)
        antes = a.fotografia()
        r = a.rodar_py()
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(a.sessoes(), [])
        self.assertEqual(antes, a.fotografia())

    def test_R1_noite_md_antigo_e_arquivado_nao_apagado(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada", titulo="Saldo")])
        velho = md_com([(1, 12, "Saldo", "para cima")])
        a.escrever_md(velho)
        a.cenario({EXEC % 12: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        arq = os.path.join(a.repo, ".noite", "noite-20261117-2300.md")
        self.assertTrue(os.path.exists(arq))
        self.assertEqual(open(arq).read(), velho)

    def test_R1_resposta_com_comentario_e_texto_conta_como_respondida(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada", titulo="Saldo")])
        a.escrever_md(CAB + "### P1 · #12 · Saldo\nPergunta: x\nResposta: <!-- c --> cima\n" + DET)
        a.cenario({EXEC % 12: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class TestR2NoiteSuja(Base):
    def test_R2_noite_seguinte_apos_noite_suja_importa_respostas_e_roda(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada", titulo="Saldo")], noite_atual="20261117-2300")
        a.escrever_md(md_com([(1, 12, "Saldo", "para cima")]))
        os.makedirs(os.path.join(a.repo, ".noite"))
        json.dump({"noite_id": "20261117-2300", "epoch": time.time() - 10 * 86400},
                  open(os.path.join(a.repo, ".noite", "noite-inicio.json"), "w"))
        a.cenario({EXEC % 12: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(os.path.exists(os.path.join(a.repo, ".noite", "nova")))
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(12)["status"], "feita")
        self.assertIn("para cima", json.dumps(a.tar(12)["respostas"], ensure_ascii=False))
        self.assertFalse(os.path.exists(os.path.join(a.repo, ".noite", "nova")))
        self.assertNotIn("20261117-2300", a.md())

    def test_R2_restart_sem_marcador_continua_a_mesma_noite(self):
        self.a = a = Ambiente([tarefa(11)], noite_atual="20261118-2302")
        a.escrever_md(md_com([], noite_id="20261118-2302"))
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertIn("noite-id: 20261118-2302", a.md())

    def test_R2_sigterm_roda_finalizar(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [{"sleep": 30, "status": "pronto"}]})
        p = a.iniciar_py()
        for _ in range(100):
            if a.sessoes(EXEC % 11):
                break
            time.sleep(0.1)
        self.assertTrue(a.sessoes(EXEC % 11))
        p.send_signal(signal.SIGTERM)
        p.communicate(timeout=30)
        self.assertFalse(os.path.exists(os.path.join(a.repo, ".noite", "lock")))
        self.assertRegex(a.md(), r"Parou por: [^\n]*interrompid")
        self.assertIsNotNone(a.fila()["noite_atual"])


class TestR3ErroPorTarefa(Base):
    def test_R3_erro_de_git_numa_tarefa_vira_pendencia_e_a_noite_segue(self):
        self.a = a = Ambiente([tarefa(11), tarefa(12)])
        a.git("checkout", "-q", "-b", "noite/11-tarefa-11")
        a.cenario({EXEC % 12: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(12)["status"], "feita")
        self.assertEqual(a.tar(11)["status"], "bloqueada")
        md = a.md()
        self.assertIn("· #11 ·", md)
        self.assertIn("already checked out", md)


class TestR4Systemd(Base):
    def test_R4_argv_do_systemd_run(self):
        self.a = a = Ambiente(projeto="meu.proj x")
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        argv = a.registros("systemd-run")[0]["argv"]
        self.assertIn("--collect", argv)
        for p in ("StartLimitIntervalSec=1h", "StartLimitBurst=3", "RestartPreventExitStatus=2 4 64"):
            self.assertEqual(argv[argv.index(p) - 1], "-p")
        self.assertEqual(argv[argv.index("--unit") + 1], "claude-noite-meu-proj-x")
        self.assertIn("claude-noite-meu-proj-x", r.stdout)

    def test_R4_recusas_do_noite_py_usam_codigos_sem_restart(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada")])
        # spec 003 R-07: pendência aberta não recusa mais; o formato ilegível continua saindo com código 2
        a.escrever_md(md_com([(1, 12, "Saldo", "")]).replace("### P1 · #12", "### P1 - #12"))
        self.assertEqual(a.rodar_py().returncode, 2)
        f = a.fila()
        del f["tarefas"][0]["verificar"]
        a.salvar_fila(f)
        a.escrever_md("")
        self.assertEqual(a.rodar_py().returncode, 4)


class TestR5LimiteDe5h(Base):
    def test_R5_espera_o_reset_sem_contar_tentativa(self):
        self.a = a = Ambiente([tarefa(11)])
        reset = time.time() + 3 * 3600
        a.cenario({EXEC % 11: [
            {"rate_limit": {"status": "rejected", "resetsAt": reset}, "exit": 124, "result": "limite"},
            ok(toca={"s.txt": "1"})]})
        r = a.rodar_py(NOITE_TESTE_SEM_SLEEP="1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = a.tar(11)
        self.assertEqual(t["status"], "feita")
        self.assertEqual(t["tentativas"], 0)
        self.assertEqual(len(a.sessoes(EXEC % 11)), 2)
        dormiu = float(open(os.path.join(a.repo, ".noite", "dormiu")).read().split()[0])
        self.assertTrue(3 * 3600 + 100 <= dormiu <= 3 * 3600 + 400, dormiu)


class TestR6Retomada(Base):
    def test_R6_pendencia_respondida_em_tarefa_feita_vira_ajuste(self):
        # spec 002 R-08: antes a tarefa feita voltava a pendente e rodava `executar`; agora segue feita e roda `ajustar`.
        self.a = a = Ambiente([tarefa(12, status="feita", titulo="Saldo")])
        a.escrever_md(md_com([(1, 12, "Saldo", "pode seguir")]))
        a.cenario({"/modo-noite ajustar #12": [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes("/modo-noite ajustar #12")), 1)
        self.assertEqual(a.sessoes(EXEC % 12), [])
        self.assertEqual(a.tar(12)["status"], "feita")
        self.assertIn("pode seguir", json.dumps(a.tar(12)["respostas"], ensure_ascii=False))

    def test_R6_publicar_bloqueada_gera_pendencia_e_republica_depois_da_resposta(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"push_branch": True, "abrir_pr": True})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})],
                   "/pr-reviewer noite/11-tarefa-11": [{"texto": "revisado"}],
                   "/modo-noite publicar #11": [{"status": "bloqueada", "resumo": "qual base?"}]})
        a.rodar_py()
        t = a.tar(11)
        self.assertEqual(t["status"], "feita")
        self.assertTrue(t["publicar_pendente"])
        self.assertIn("· #11 ·", a.md())
        a.escrever_md(a.md().replace("**Resposta:** \n", "**Resposta:** staging\n", 1))
        a.virar_noite()  # noite seguinte: revisão e publicar rodam uma vez por noite (spec 003 R-01)
        # achado 2 (19/11): a resposta em tarefa feita com publicar_pendente roda `ajustar` antes de publicar
        a.cenario({EXEC % 11: [ok()], "/modo-noite ajustar #11": [ok(toca={"aj.txt": "1"})],
                   "/pr-reviewer noite/11-tarefa-11": [{"texto": "revisado"}],
                   "/modo-noite publicar #11": [{"texto": "aberto", "pr": 31}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.sessoes(EXEC % 11)), 1)
        self.assertEqual(len(a.sessoes("/modo-noite ajustar #11")), 1)
        self.assertEqual(len(a.sessoes("/modo-noite publicar #11")), 2)
        t = a.tar(11)
        self.assertEqual(t["pr"], 31)
        self.assertFalse(t["publicar_pendente"])


class TestRevisorOpus(Base):
    SUF = (" (revisor no Opus com esforço médio em qualquer risco: pedido do Gomes de 20/11/2026 para poupar a cota "
           "semanal do Fable; use o code-reviewer com model: opus, com effort: medium)")

    def _rodar(self, aut, prompt):
        self.a = a = Ambiente([tarefa(11)], autorizacoes=dict({"push_branch": True, "abrir_pr": True}, **aut))
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})],
                   prompt: [{"texto": "revisado"}],
                   "/modo-noite publicar #11": [{"texto": "aberto", "pr": 31}]})
        a.rodar_py()
        return a

    def test_revisor_opus_acrescenta_o_sufixo_no_prompt_da_revisao(self):
        base = "/pr-reviewer noite/11-tarefa-11"
        a = self._rodar({"revisor_opus": True}, base + self.SUF)
        self.assertEqual(len(a.sessoes(base + self.SUF)), 1)

    def test_sem_revisor_opus_o_prompt_da_revisao_leva_o_sufixo_mesmo_assim(self):
        # spec 004 (revisão): à noite o Fable está barrado, então o sufixo do Opus vale sempre
        base = "/pr-reviewer noite/11-tarefa-11"
        a = self._rodar({}, base + self.SUF)
        self.assertEqual(len(a.sessoes(base + self.SUF)), 1)
        a = self._rodar({"revisor_opus": False}, base + self.SUF)
        self.assertEqual(len(a.sessoes(base + self.SUF)), 1)


class TestR7Cabecalho(Base):
    def test_R7_nao_trunca_md_reescrito_sem_o_titulo_exato(self):
        self.a = a = Ambiente([tarefa(11)])
        novo = ("## Pendencias\n### P1 · #11 · Mantida\nPergunta: x\nResposta:\n\n"
                "## Detalhe por tarefa\nnotas importantes da sessao\n")
        a.cenario({EXEC % 11: [ok(toca={"$NOITE_MD": novo})]})
        a.rodar_py()
        md = a.md()
        self.assertIn("### P1 · #11 · Mantida", md)
        self.assertIn("notas importantes da sessao", md)
        self.assertRegex(md, r"Parou por: fila concluída")


class TestR8Travas(Base):
    def test_R8_git_travado_tem_timeout_e_limpa_o_lock(self):
        self.a = a = Ambiente([tarefa(11)])
        t0 = time.time()
        r = a.rodar_py(FAKE_GIT_HANG="fetch", NOITE_GIT_TIMEOUT="2")
        self.assertNotEqual(r.returncode, 0)
        self.assertLess(time.time() - t0, 40)
        self.assertFalse(os.path.exists(os.path.join(a.repo, ".noite", "lock")))

    def test_R8_claude_travado_vira_124_e_conta_tentativa(self):
        self.a = a = Ambiente([tarefa(11)], teto_sessao_min=0.03, tentativas_max=1)
        a.cenario({EXEC % 11: [{"sleep": 30, "status": "pronto"}]})
        t0 = time.time()
        a.rodar_py()
        self.assertLess(time.time() - t0, 25)
        self.assertEqual(a.tar(11)["status"], "desistida")
        self.assertEqual(a.tar(11)["tentativas"], 1)

    def test_R8_comando_usa_timeout_com_kill_after(self):
        # o fake registra so o argv do claude; o timeout aparece na linha de comando do processo pai
        self.a = a = Ambiente([tarefa(11)], teto_sessao_min=45)
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_py(NOITE_TESTE_ECOA_CMD="1")
        cmd = open(os.path.join(a.repo, ".noite", "ultimo-comando")).read()
        self.assertTrue(cmd.startswith("timeout -k 60 45m claude -p"), cmd)


TEMPLATE = r"Parado: [^\n]*\n\n\*\*Resposta:\*\* \n\n---\n\n"


class TestFormatoResposta(Base):
    def _launcher(self, corpo):
        self.a = a = Ambiente([tarefa(12, status="bloqueada")])
        a.escrever_md(CAB + "### P1 · #12 · Saldo\nPergunta: x\nExemplo: y\nRecomendação: z\nParado: w\n\n"
                      + corpo + DET)
        return a, a.rodar_launcher()

    def _aberta(self, corpo):
        """Spec 003 R-07: sem resposta lida, a noite abre e a pendência P1 passa adiante, ainda aberta."""
        a, r = self._launcher(corpo)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.rodar_py().returncode, 0)
        self.assertEqual(a.tar(12)["status"], "bloqueada")
        self.assertEqual(a.sessoes(), [])
        self.assertIn("### P1 · #12 · Saldo", a.md())

    def test_formato_novo_aberto_continua_aberto(self):
        self._aberta("**Resposta:** \n\n---\n")

    def test_formato_novo_respondido_na_mesma_linha(self):
        a, r = self._launcher("**Resposta:** para cima\n\n---\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_formato_novo_respondido_na_linha_seguinte(self):
        a, r = self._launcher("**Resposta:**\n\npara cima\n\n---\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_formato_novo_com_dois_pontos_fora_dos_asteriscos(self):
        a, r = self._launcher("**Resposta**: para cima\n\n---\n")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_separador_logo_depois_do_marcador_nao_e_resposta(self):
        self._aberta("**Resposta:**\n---\ntexto solto depois do separador\n")

    def test_asteriscos_sozinhos_nao_sao_resposta(self):
        self._aberta("**Resposta:** **\n\n---\n")

    def test_marcador_novo_fora_de_bloco_recusa(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada")])
        a.escrever_md(CAB + DET + "**Resposta:** sim\n")
        r = a.rodar_launcher()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("linha", r.stdout + r.stderr)

    def test_pendencia_bloqueada_gerada_segue_o_template(self):
        self.a = a = Ambiente([tarefa(12, titulo="Saldo")])
        a.cenario({EXEC % 12: [{"status": "bloqueada", "resumo": "sem decisao"}]})
        a.rodar_py()
        self.assertRegex(a.md(), TEMPLATE)
        r = a.rodar_launcher()  # spec 003 R-07: a pendência aberta não recusa mais a noite
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_pendencia_desistida_gerada_segue_o_template(self):
        self.a = a = Ambiente([tarefa(11)], tentativas_max=10, motivo_tetos="teste do template")
        a.cenario({EXEC % 11: [{"status": "continuar", "resumo": "nada"}]})
        a.rodar_py()
        self.assertRegex(a.md(), TEMPLATE)

    def test_pendencia_de_erro_de_git_gerada_segue_o_template(self):
        self.a = a = Ambiente([tarefa(11)])
        a.git("checkout", "-q", "-b", "noite/11-tarefa-11")
        a.rodar_py()
        self.assertRegex(a.md(), TEMPLATE)

    def test_pendencia_de_publicar_gerada_segue_o_template(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"push_branch": True, "abrir_pr": True})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})],
                   "/pr-reviewer noite/11-tarefa-11": [{"texto": "revisado"}],
                   "/modo-noite publicar #11": [{"status": "bloqueada", "resumo": "qual base?"}]})
        a.rodar_py()
        self.assertRegex(a.md(), TEMPLATE)


class TestInibidorTampa(Base):
    def _noite(self, **env):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_py(**env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return a, r

    def test_inibidor_inclui_handle_lid_switch(self):
        a, _ = self._noite()
        regs = a.registros("systemd-inhibit")
        self.assertEqual(len(regs), 1)
        self.assertEqual(regs[0]["argv"][:3], ["--what=sleep:idle:handle-lid-switch",
                                                "--why=Claude modo noite", "sleep"])

    def test_inibidor_cai_para_sleep_idle_com_aviso(self):
        a, r = self._noite(FAKE_INHIBIT_FALHA_LID="1")
        regs = a.registros("systemd-inhibit")
        self.assertEqual([x["argv"][0] for x in regs],
                         ["--what=sleep:idle:handle-lid-switch", "--what=sleep:idle"])
        self.assertIn("tampa", r.stdout + r.stderr)

    def test_inibidor_falha_total_segue_com_aviso(self):
        a, r = self._noite(FAKE_INHIBIT_FALHA_TUDO="1")
        self.assertEqual(len(a.registros("systemd-inhibit")), 2)
        self.assertEqual(a.tar(11)["status"], "feita")
        self.assertIn("aviso", r.stdout + r.stderr)


class TestBateria(Base):
    def _sysfs(self, a, online):
        raiz = os.path.join(a.tmp, "sys")
        for nome, tipo, on in (("BAT0", "Battery", None), ("AC", "Mains", online)):
            d = os.path.join(raiz, "class", "power_supply", nome)
            os.makedirs(d)
            open(os.path.join(d, "type"), "w").write(tipo + "\n")
            if on is not None:
                open(os.path.join(d, "online"), "w").write(on + "\n")
        return raiz

    def test_na_bateria_avisa_mas_nao_recusa(self):
        self.a = a = Ambiente()
        r = a.rodar_launcher(NOITE_SYSFS=self._sysfs(a, "0"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("noite na bateria: ligue o carregador", r.stderr)
        self.assertEqual(len(a.registros("systemd-run")), 1)

    def test_na_tomada_nao_avisa(self):
        self.a = a = Ambiente()
        r = a.rodar_launcher(NOITE_SYSFS=self._sysfs(a, "1"))
        self.assertEqual(r.returncode, 0)
        self.assertNotIn("bateria", r.stderr)


class TestR9Limpeza(Base):
    def test_R9_nao_sobra_processo_da_sessao(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"}, bg=True, bg_nova_sessao=True)]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        pids = [int(x) for x in open(os.path.join(a.estado, "bgpids")).read().split()]
        self.assertEqual(len(pids), 2)
        time.sleep(0.3)
        for pid in pids:
            self.assertTrue(morto(pid), pid)
        self.addCleanup(lambda: [os.kill(p, 9) for p in pids if not morto(p)])


class TestR11Branch(Base):
    def test_R11_branch_da_fila_fora_de_noite_e_ignorada(self):
        self.a = a = Ambiente([tarefa(11, branch="staging")], autorizacoes={"push_branch": True})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertEqual(a.tar(11)["branch"], "noite/11-tarefa-11")
        self.assertNotIn("s.txt", a.git("--git-dir", a.origin, "ls-tree", "-r", "--name-only", "staging"))


class TestExtras(Base):
    def test_add_dir_e_claude_args_extra_em_todas_as_sessoes(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"push_branch": True, "abrir_pr": True},
                              claude_args_extra=["--autocompact", "100000"])
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})], "*": [{"texto": "ok"}]})
        a.rodar_py()
        ss = a.sessoes()
        self.assertEqual(len(ss), 3)
        repo = os.path.realpath(a.repo)
        for s in ss:
            argv = s["argv"]
            self.assertIn(repo + "/docs", [argv[i + 1] for i, x in enumerate(argv) if x == "--add-dir"])
            self.assertIn(repo + "/.noite", [argv[i + 1] for i, x in enumerate(argv) if x == "--add-dir"])
            self.assertEqual(argv[argv.index("--autocompact") + 1], "100000")

    def test_inhibit_roda_como_filho_do_noite_py(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        regs = a.registros("systemd-inhibit")
        self.assertEqual(len(regs), 1)
        self.assertEqual(regs[0]["argv"][:3], ["--what=sleep:idle:handle-lid-switch",
                                                "--why=Claude modo noite", "sleep"])

    def test_lock_corrompido_sem_pid_e_tratado_como_velho(self):
        self.a = a = Ambiente()
        os.makedirs(os.path.join(a.repo, ".noite"))
        json.dump({"unidade": "claude-noite-proj"}, open(os.path.join(a.repo, ".noite", "lock"), "w"))
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
