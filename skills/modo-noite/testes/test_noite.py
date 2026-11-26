import json
import os
import time
import unittest

from ambiente import Ambiente, md_com, tarefa, NOITE_PY, SUFIXO_OPUS

EXEC = "/modo-noite executar #%d"


def ok(extra=None, **kw):
    d = {"status": "pronto", "resumo": "ok"}
    d.update(kw)
    return d


class Base(unittest.TestCase):
    @staticmethod
    def tmp_da_noite(a):
        """.noite/noites/<noite_id> da noite que acabou de rodar (o id está no cabeçalho do noite.md)."""
        import re
        return os.path.join(a.repo, ".noite", "noites", re.search(r"noite-id:\s*(\S+)", a.md()).group(1))

    def tearDown(self):
        if getattr(self, "a", None):
            self.a.limpar()


class TestLauncher(Base):
    def test_C10_pendencia_aberta_nao_recusa_mais_a_noite(self):
        # spec 003 R-07 (antes o lançador recusava com código 2): a noite abre e só a tarefa da pendência espera
        self.a = a = Ambiente([tarefa(11), tarefa(12, titulo="Saldo")])
        a.escrever_md(md_com([(1, 12, "Saldo inicial", ""), (2, 11, "Outra", "para cima")]))
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.registros("systemd-run")), 1)

    def test_C9_lock_com_pid_vivo_recusa(self):
        self.a = a = Ambiente()
        os.makedirs(os.path.join(a.repo, ".noite"))
        lock = {"pid": os.getpid(), "unidade": "claude-noite-proj", "noite_id": "20261118-2302",
                "inicio": "2026-11-18T23:02:00"}
        json.dump(lock, open(os.path.join(a.repo, ".noite", "lock"), "w"))
        r = a.rodar_launcher()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("20261118-2302", r.stdout + r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])

    def test_C9_lock_com_unidade_ativa_recusa_mesmo_sem_pid(self):
        self.a = a = Ambiente()
        os.makedirs(os.path.join(a.repo, ".noite"))
        json.dump({"pid": 999999, "unidade": "claude-noite-proj", "noite_id": "N1", "inicio": "x"},
                  open(os.path.join(a.repo, ".noite", "lock"), "w"))
        r = a.rodar_launcher(FAKE_UNIT_ACTIVE="active")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(a.registros("systemd-run"), [])

    def test_C9_lock_velho_segue(self):
        self.a = a = Ambiente()
        os.makedirs(os.path.join(a.repo, ".noite"))
        json.dump({"pid": 999999, "unidade": "claude-noite-proj", "noite_id": "N1", "inicio": "x"},
                  open(os.path.join(a.repo, ".noite", "lock"), "w"))
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.registros("systemd-run")), 1)

    def test_systemd_run_argv_e_exclude(self):
        self.a = a = Ambiente(teto_noite_horas=9)
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("claude-noite-proj", r.stdout)
        self.assertIn("journalctl --user -u claude-noite-proj -f", r.stdout)
        argv = a.registros("systemd-run")[0]["argv"]
        self.assertEqual(argv[0], "--user")
        self.assertEqual(argv[argv.index("--unit") + 1], "claude-noite-proj")
        for p in ("Restart=on-failure", "RestartSec=60", "StartLimitBurst=3",
                  "RuntimeMaxSec=%d" % (9 * 3600 + 1800), "WorkingDirectory=" + os.path.realpath(a.repo)):
            self.assertIn(p, argv)
            self.assertEqual(argv[argv.index(p) - 1], "-p")
        self.assertIn("--setenv=PATH=" + a.env()["PATH"], argv)
        self.assertIn("--setenv=HOME=" + a.home, argv)
        self.assertNotIn("systemd-inhibit", argv)
        i = argv.index("python3")
        self.assertEqual(argv[i:i + 3], ["python3", "-I", NOITE_PY])
        self.assertEqual(os.path.realpath(argv[i + 3]), os.path.realpath(a.repo))
        excl = open(os.path.join(a.repo, ".git", "info", "exclude")).read()
        for linha in ("docs/noite.md", "docs/noite-fila.json", ".noite/"):
            self.assertEqual(excl.splitlines().count(linha), 1)
        a.rodar_launcher()
        excl = open(os.path.join(a.repo, ".git", "info", "exclude")).read()
        self.assertEqual(excl.splitlines().count("docs/noite.md"), 1)

    def test_fila_invalida_recusa(self):
        self.a = a = Ambiente([tarefa(11)])
        f = a.fila()
        del f["tarefas"][0]["verificar"]
        a.salvar_fila(f)
        r = a.rodar_launcher()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("verificar", r.stdout + r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])

    def test_claude_antigo_recusa(self):
        self.a = a = Ambiente()
        r = a.rodar_launcher(FAKE_CLAUDE_VERSION="2.1.300 (Claude Code)")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("2.1.319", r.stdout + r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])


class TestOrquestrador(Base):
    def test_C3_pronto_com_verificar_falhando_nao_fica_feita(self):
        self.a = a = Ambiente([tarefa(11, verificar="echo quebrou; exit 1")], tentativas_max=2)
        a.cenario({EXEC % 11: [ok(toca={"a.txt": "1"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = a.tar(11)
        self.assertNotEqual(t["status"], "feita")
        self.assertEqual(t["tentativas"], 2)
        self.assertEqual(t["status"], "desistida")
        self.assertEqual(len(a.sessoes(EXEC % 11)), 2)
        log = open(os.path.join(self.tmp_da_noite(a), "logs", "verificar-11-1.log")).read()  # spec 003 R-11
        self.assertIn("quebrou", log)

    def test_pronto_com_verificar_ok_fica_feita(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"a.txt": "1"})]})
        a.rodar_py()
        self.assertEqual(a.tar(11)["status"], "feita")
        self.assertEqual(a.tar(11)["branch"], "noite/11-tarefa-11")

    def test_C2_bloqueada_vira_pendencia_e_segue_para_a_proxima(self):
        self.a = a = Ambiente([tarefa(12, titulo="Saldo"), tarefa(13)])
        pend = ("### P1 · #12 · Saldo\nPergunta: cima ou baixo?\nExemplo: 1,5\n"
                "Recomendação: cima\nParado: tudo\nResposta:\n")
        a.cenario({EXEC % 12: [{"status": "bloqueada", "resumo": "precisa decidir", "pendencia": pend}],
                   EXEC % 13: [ok(toca={"b.txt": "1"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(12)["status"], "bloqueada")
        self.assertEqual(a.tar(13)["status"], "feita")
        md = a.md()
        self.assertEqual(md.count("### P1 · #12"), 1)
        self.assertEqual([s["prompt"] for s in a.sessoes()], [EXEC % 12, EXEC % 13])

    def test_C2_bloqueada_sem_pendencia_escrita_ganha_pendencia_generica(self):
        self.a = a = Ambiente([tarefa(12, titulo="Saldo")])
        a.cenario({EXEC % 12: [{"status": "bloqueada", "resumo": "sem decisao"}]})
        a.rodar_py()
        md = a.md()
        self.assertIn("· #12 ·", md)
        self.assertRegex(md, r"(?m)^\*\*Resposta:\*\*\s*$")

    def test_C4_continuar_abre_segunda_sessao_da_mesma_tarefa(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [
            {"status": "continuar", "resumo": "meio", "toca": {"$NOITE_HANDOFF": "handoff"}},
            ok(toca={"b.txt": "2"})]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes(EXEC % 11)), 2)
        self.assertEqual(a.tar(11)["status"], "feita")
        self.assertTrue(os.path.exists(os.path.join(a.repo, ".noite", "handoff-11.md")) or
                        os.path.exists(os.path.join(a.repo, ".noite", "handoff-11.md")))
        self.assertEqual(a.tar(11)["tentativas"], 0)

    def test_C5_resposta_vira_pendente_com_resposta_e_pendencia_some(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada", titulo="Saldo")])
        a.escrever_md(md_com([(1, 12, "Saldo", "para cima")]))
        a.cenario({EXEC % 12: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = a.tar(12)
        self.assertEqual(t["status"], "feita")
        self.assertIn("para cima", json.dumps(t["respostas"], ensure_ascii=False))
        md = a.md()
        self.assertNotIn("20261117-2300", md)
        self.assertNotIn("para cima", md)
        self.assertNotIn("### P1", md)

    def test_C5_tirar_da_fila_remove_a_tarefa(self):
        self.a = a = Ambiente([tarefa(12, status="bloqueada"), tarefa(13)])
        a.escrever_md(md_com([(1, 12, "Saldo", "Tirar da fila.")]))
        a.cenario({EXEC % 13: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertIsNone(a.tar(12))
        self.assertEqual(a.tar(13)["status"], "feita")
        self.assertEqual(a.sessoes(EXEC % 12), [])

    def test_C5_tentar_de_novo_zera_tentativas_da_desistida(self):
        self.a = a = Ambiente([tarefa(12, status="desistida", tentativas=3)])
        a.escrever_md(md_com([(1, 12, "Saldo", "tentar de novo")]))
        a.cenario({EXEC % 12: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertEqual(a.tar(12)["status"], "feita")
        self.assertEqual(a.tar(12)["tentativas"], 0)

    def test_backstop_noite_py_nao_recusa_mais_com_pendencia_aberta(self):
        # spec 003 R-07 (antes recusava com código 2): a pendência só trava a tarefa dela
        self.a = a = Ambiente([tarefa(12, status="bloqueada")])
        a.escrever_md(md_com([(1, 12, "Saldo", "")]))
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.sessoes(), [])
        self.assertEqual(a.tar(12)["status"], "bloqueada")
        self.assertIn("### P1 · #12 · Saldo", a.md())

    def test_restart_da_mesma_noite_mantem_o_noite_md(self):
        self.a = a = Ambiente([tarefa(11)], noite_atual="20261118-2302")
        a.escrever_md(md_com([(1, 12, "Pendencia desta noite", "")], noite_id="20261118-2302"))
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        md = a.md()
        self.assertIn("noite-id: 20261118-2302", md)
        self.assertIn("Pendencia desta noite", md)
        self.assertEqual(a.tar(11)["status"], "feita")
        self.assertIsNone(a.fila()["noite_atual"])

    def test_C6_limite_semanal_para_a_noite_com_motivo(self):
        self.a = a = Ambiente([tarefa(11), tarefa(12)])
        a.cenario({EXEC % 11: [{"is_error": True, "subtype": "error_during_execution",
                                "result": "You've hit your weekly limit. Resets in 3 days"}]})
        a.rodar_py()
        self.assertEqual(a.sessoes(EXEC % 12), [])
        self.assertRegex(a.md(), r"Parou por: [^\n]*semanal")
        self.assertEqual(a.tar(12)["status"], "pendente")

    def test_C6_rate_limit_rejeitado_com_reset_alem_de_6h(self):
        for resets in (time.time() + 7 * 3600, (time.time() + 7 * 3600) * 1000):
            a = Ambiente([tarefa(11), tarefa(12)])
            self.a = a
            a.cenario({EXEC % 11: [{"status": "continuar", "rate_limit":
                                    {"status": "rejected", "resetsAt": resets}}]})
            a.rodar_py()
            self.assertEqual(a.sessoes(EXEC % 12), [], resets)
            self.assertRegex(a.md(), r"Parou por: [^\n]*semanal")
            a.limpar()
        self.a = None

    def test_C6_limite_de_5h_nao_para_a_noite(self):
        self.a = a = Ambiente([tarefa(11), tarefa(12)])
        a.cenario({"*": [ok(toca={"s.txt": "1"}, rate_limit={"status": "rejected",
                                                              "resetsAt": time.time() + 3 * 3600})]})
        a.rodar_py()
        self.assertEqual(a.tar(12)["status"], "feita")

    def test_denials_20_param_a_noite(self):
        self.a = a = Ambiente([tarefa(11), tarefa(12)])
        a.cenario({EXEC % 11: [ok(denials=20)]})
        a.rodar_py()
        self.assertEqual(a.sessoes(EXEC % 12), [])
        self.assertRegex(a.md(), r"Parou por: [^\n]*recusas")

    def test_C8_abrir_pr_false_nao_abre_pr_nem_chama_gh(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"push_branch": True, "abrir_pr": False})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes()), 1)
        self.assertEqual([r for r in a.registros("gh") if r["argv"][:2] != ["issue", "list"]], [])
        self.assertIn("noite/11-tarefa-11", a.git("branch", "-a", "--list", "origin/*", cwd=a.origin) if False
                      else a.git("--git-dir", a.origin, "branch"))

    def test_sem_push_nada_vai_para_o_origin(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertNotIn("noite/", a.git("--git-dir", a.origin, "branch"))

    def test_C8_abrir_pr_true_roda_revisor_e_publicar_e_guarda_o_pr(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"push_branch": True, "abrir_pr": True})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})],
                   "/pr-reviewer noite/11-tarefa-11" + SUFIXO_OPUS: [{"texto": "revisado"}],
                   "/modo-noite publicar #11": [{"texto": "aberto", "pr": 31}]})
        a.rodar_py()
        prompts = [s["prompt"] for s in a.sessoes()]
        self.assertEqual(prompts, [EXEC % 11, "/pr-reviewer noite/11-tarefa-11" + SUFIXO_OPUS,
                                   "/modo-noite publicar #11"])
        self.assertEqual(a.tar(11)["pr"], 31)
        for r in a.registros("gh"):
            self.assertNotIn("merge", r["argv"])
        self.assertEqual(a.sessoes(EXEC % 11)[0]["env"]["NOITE_SESSAO"], "executar")
        self.assertEqual(a.sessoes("/pr-reviewer noite/11-tarefa-11" + SUFIXO_OPUS)[0]["env"]["NOITE_SESSAO"], "revisao")
        self.assertEqual(a.sessoes("/modo-noite publicar #11")[0]["env"]["NOITE_SESSAO"], "publicar")
        pub = a.sessoes("/modo-noite publicar #11")[0]
        self.assertEqual(os.path.realpath(pub["cwd"]), os.path.realpath(a.wt))
        self.assertEqual(pub["env"]["CLAUDE_NOITE"], "1")

    def test_argv_e_env_da_sessao(self):
        self.a = a = Ambiente([tarefa(11, titulo="Cadastro de contas — ação")], teto_sessao_min=45, teto_turnos=77)
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        s = a.sessoes(EXEC % 11)[0]
        argv = s["argv"]
        self.assertEqual(os.path.realpath(s["cwd"]), os.path.realpath(a.wt))
        self.assertEqual(a.tar(11)["branch"], "noite/11-cadastro-de-contas-acao")
        self.assertEqual(argv[argv.index("-n") + 1], "noite-11")
        self.assertEqual(argv[argv.index("--permission-mode") + 1], "auto")
        self.assertEqual(argv[argv.index("--permission-prompts") + 1], "none")
        self.assertTrue(argv[argv.index("--settings") + 1].endswith("/settings.json"))  # spec 004 R-05: o da noite
        self.assertNotIn("--advisor", argv)  # spec 004 R-02
        self.assertEqual(argv[argv.index("--output-format") + 1], "stream-json")
        self.assertIn("--verbose", argv)
        self.assertEqual(argv[argv.index("--max-turns") + 1], "77")
        self.assertIn("--session-id", argv)
        self.assertFalse(s["stdin_tty"])
        e = s["env"]
        self.assertEqual(e["CLAUDE_NOITE"], "1")
        self.assertEqual(os.path.realpath(e["NOITE_REPO"]), os.path.realpath(a.repo))
        self.assertTrue(e["NOITE_DIR"].endswith("/.noite"))
        self.assertTrue(e["NOITE_MD"].endswith("docs/noite.md"))
        self.assertTrue(e["NOITE_FILA"].endswith("docs/noite-fila.json"))
        self.assertEqual(e["NOITE_ISSUE"], "11")
        self.assertEqual(os.path.realpath(e["NOITE_WORKTREE"]), os.path.realpath(a.wt))
        self.assertTrue(e["NOITE_HANDOFF"].endswith(".noite/handoff-11.md"))
        self.assertEqual(e["CLAUDE_CODE_RETRY_WATCHDOG"], "1")
        self.assertEqual(e["CLAUDE_CODE_RETRY_WATCHDOG_MAX_USAGE_LIMIT_WAIT_MS"], "21600000")
        self.assertEqual(e["BASH_DEFAULT_TIMEOUT_MS"], "1800000")
        self.assertEqual(e["CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS"], "1800000")
        self.assertTrue(os.path.exists(os.path.join(self.tmp_da_noite(a), "logs", "11-1.jsonl")))  # spec 003 R-11

    def test_sem_advisor_quando_advisor_fable_falso(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"advisor_fable": False})
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertNotIn("--advisor", a.sessoes()[0]["argv"])

    def test_wip_commit_antes_de_trocar_de_branch(self):
        self.a = a = Ambiente([tarefa(11), tarefa(12)])
        a.cenario({EXEC % 11: [ok(toca={"nao_commitado.txt": "x"})], EXEC % 12: [ok(toca={"o.txt": "y"})]})
        a.rodar_py()
        log = a.git("log", "--format=%s", "noite/11-tarefa-11")
        self.assertIn("wip(noite): sessão 1 da #11", log)
        self.assertIn("nao_commitado.txt", a.git("ls-tree", "-r", "--name-only", "noite/11-tarefa-11"))
        # spec 003 (R-04): a #12 não depende da #11, então sai de origin/staging e não herda o wip da #11
        self.assertNotIn("nao_commitado.txt", a.git("ls-tree", "-r", "--name-only", "noite/12-tarefa-12"))
        self.assertEqual(a.git("status", "--porcelain", cwd=a.wt), "")

    def test_dependencia_feita_na_noite_sai_da_branch_dela(self):
        self.a = a = Ambiente([tarefa(11), tarefa(12, depende_de=[11])])
        a.cenario({EXEC % 11: [ok(toca={"base.txt": "1"}, commit=True)], EXEC % 12: [ok(toca={"o.txt": "y"})]})
        a.rodar_py()
        self.assertEqual(a.tar(12)["status"], "feita")
        self.assertIn("base.txt", a.git("ls-tree", "-r", "--name-only", "noite/12-tarefa-12"))

    def test_circuit_breaker_tres_sessoes_sem_mudar_arquivo(self):
        self.a = a = Ambiente([tarefa(11), tarefa(12)], tentativas_max=10, motivo_tetos="teste do breaker")
        a.cenario({EXEC % 11: [{"status": "continuar", "resumo": "nada"}], EXEC % 12: [ok(toca={"o.txt": "y"})]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes(EXEC % 11)), 3)
        self.assertEqual(a.tar(11)["status"], "desistida")
        self.assertEqual(a.tar(12)["status"], "feita")
        md = a.md()
        self.assertIn("· #11 ·", md)
        self.assertIn("tentar de novo", md)
        self.assertIn("tirar da fila", md)

    def test_circuit_breaker_mesmo_erro_cinco_vezes(self):
        self.a = a = Ambiente([tarefa(11)], tentativas_max=10, teto_sessoes_tarefa=10, motivo_tetos="teste do breaker")
        a.cenario({EXEC % 11: [{"is_error": True, "subtype": "error_during_execution",
                                "result": "boom", "unico": True}]})
        a.rodar_py()
        self.assertEqual(len(a.sessoes(EXEC % 11)), 5)
        self.assertEqual(a.tar(11)["status"], "desistida")
        self.assertIn("· #11 ·", a.md())

    def test_sessao_sem_status_conta_tentativa_ate_desistir(self):
        self.a = a = Ambiente([tarefa(11)], tentativas_max=2)
        a.cenario({EXEC % 11: [{"texto": "terminei sem bloco", "unico": True}]})
        a.rodar_py()
        self.assertEqual(a.tar(11)["tentativas"], 2)
        self.assertEqual(a.tar(11)["status"], "desistida")

    def test_C7_fim_da_noite_limpa_lock_notifica_e_escreve_topo(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(os.path.join(a.repo, ".noite", "lock")))
        self.assertEqual(len(a.registros("notify-send")), 1)
        md = a.md()
        self.assertRegex(md, r"(?m)^# Noite de \d\d/\d\d/\d{4}$")
        self.assertRegex(md, r"<!-- noite-id: \d{8}-\d{4} -->")
        self.assertRegex(md, r"Início \d\d:\d\d, fim \d\d:\d\d\. Parou por: fila concluída")
        self.assertIn("| Issue | Status | Branch | PR | Base do PR | Prova |", md)
        self.assertRegex(md, r"\| #11 \| feita \| noite/11-tarefa-11 \|")
        self.assertIsNone(a.fila()["noite_atual"])

    def test_C7_lock_existe_durante_a_noite_e_some_em_excecao(self):
        self.a = a = Ambiente([tarefa(11)])
        # origin inexistente: o git fetch falha, o script quebra e ainda assim remove o lock
        a.git("remote", "set-url", "origin", os.path.join(a.tmp, "nao-existe.git"))
        r = a.rodar_py()
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(os.path.join(a.repo, ".noite", "lock")))

    def test_nunca_edita_fila_fora_dos_campos_do_script_e_salva_atomico(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"s.txt": "1"})]})
        a.rodar_py()
        self.assertEqual([f for f in os.listdir(os.path.join(a.repo, "docs")) if ".tmp" in f], [])


if __name__ == "__main__":
    unittest.main()
