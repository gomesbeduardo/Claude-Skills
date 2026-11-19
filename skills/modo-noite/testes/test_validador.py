import json
import os
import sys
import unittest

from ambiente import Ambiente, tarefa, NOITE_PY

sys.path.insert(0, os.path.dirname(NOITE_PY))

EXEC = "/modo-noite executar #%d"
BLOQ = "## Contexto\nx\n\n## Bloqueada por\n\n%s\n\n## Critérios\n- a\n"


def issue(n, estado="OPEN", bloq=None):
    corpo = "Sem a seção.\n" if bloq is None else BLOQ % "\n".join(bloq)
    return {"number": n, "state": estado, "body": corpo}


class Base(unittest.TestCase):
    def tearDown(self):
        if getattr(self, "a", None):
            self.a.limpar()

    def issues(self, a, lista):
        path = os.path.join(a.tmp, "issues.json")
        json.dump(lista, open(path, "w"))
        return {"FAKE_GH_ISSUES": path}

    def launcher(self, a, lista=None, **extra):
        env = self.issues(a, lista) if lista is not None else {}
        env.update(extra)
        return a.rodar_launcher(**env)


class TestValidador(Base):
    def test_c8_ordem_dependencia_depois(self):
        self.a = a = Ambiente([tarefa(29, depende_de=[12]), tarefa(12)])
        antes = a.fotografia()
        r = self.launcher(a, [issue(29), issue(12)])
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("tarefa #29 está antes da #12, de quem depende", r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])
        self.assertEqual(a.sessoes(), [])
        self.assertEqual(antes, a.fotografia())

    def test_c9_aresta_fora_da_issue(self):
        self.a = a = Ambiente([tarefa(12), tarefa(13), tarefa(29, depende_de=[13, 12])])
        r = self.launcher(a, [issue(12), issue(13), issue(29, bloq=["- #12 (E1 fatia 02: x)"])])
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("tarefa #29: #13 não está em Bloqueada por da issue; "
                      "tire ou explique em motivo_dependencia", r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])

    def test_c9_motivo_dependencia_aceita(self):
        self.a = a = Ambiente([tarefa(12), tarefa(13),
                               tarefa(29, depende_de=[13, 12], motivo_dependencia="usa o schema da 13")])
        r = self.launcher(a, [issue(12), issue(13), issue(29, bloq=["- #12 (x)"])])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.registros("systemd-run")), 1)

    def test_c9_ignora_riscado_e_item_que_nao_e_issue(self):
        self.a = a = Ambiente([tarefa(12), tarefa(29, depende_de=[12])])
        bloq = ["- #12 (E1 fatia 02: x)", "- ~~spec 003-5 aprovada~~", "- ~~#99 velha~~",
                "- prancha P05 aprovada", "- ok do responsável para a regra"]
        r = self.launcher(a, [issue(12), issue(29, bloq=bloq)])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_c9_aresta_faltando_em_depende_de(self):
        self.a = a = Ambiente([tarefa(12), tarefa(29)])
        r = self.launcher(a, [issue(12), issue(29, bloq=["- #12 (x)"])])
        self.assertEqual(r.returncode, 4)
        self.assertIn("tarefa #29: #12 está em Bloqueada por da issue e falta em depende_de", r.stderr)

    def test_issue_sem_secao_pula_r02(self):
        self.a = a = Ambiente([tarefa(12), tarefa(13), tarefa(29, depende_de=[13, 12])])
        r = self.launcher(a, [issue(12), issue(13), issue(29)])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_c10_bloqueador_aberto_fora_da_fila(self):
        self.a = a = Ambiente([tarefa(11), tarefa(14, depende_de=[11])])
        r = self.launcher(a, [issue(11), issue(34), issue(14, bloq=["- #11 (x)", "- #34 (aprovação)"])])
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("tarefa #14: bloqueada pela #34, aberta e fora da fila", r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])
        self.assertEqual(a.sessoes(), [])

    def test_bloqueador_fechado_fora_da_fila_passa(self):
        self.a = a = Ambiente([tarefa(14)])
        r = self.launcher(a, [issue(34, "CLOSED"), issue(14, bloq=["- #34 (x)"])])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_dependencia_fora_da_fila_aberta_recusa(self):
        self.a = a = Ambiente([tarefa(14, depende_de=[34])])
        r = self.launcher(a, [issue(34), issue(14)])
        self.assertEqual(r.returncode, 4)
        self.assertIn("tarefa #14: depende da #34, aberta e fora da fila", r.stderr)

    def test_c11_dependencia_texto_livre(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={"dependencias": ["zod 4", "better-auth 1.7.x exato"]})
        r = self.launcher(a, [issue(11)])
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("dependencias: 'zod 4' sem versão exata (use nome@x.y.z)", r.stderr)
        self.assertIn("dependencias: 'better-auth 1.7.x exato' sem versão exata", r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])

    def test_c11_versao_exata_aceita(self):
        self.a = a = Ambiente([tarefa(11)], autorizacoes={
            "dependencias": ["@better-auth/passkey@1.7.21", "zod@4.1.12", "x@1.0.0-rc.1"]})
        r = self.launcher(a, [issue(11)])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_gh_falha_recusa_a_noite(self):
        self.a = a = Ambiente([tarefa(11)])
        r = self.launcher(a, None, FAKE_GH_FAIL="1")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("não consegui consultar as issues", r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])

    def test_gh_json_invalido_recusa_a_noite(self):
        self.a = a = Ambiente([tarefa(11)])
        r = self.launcher(a, None, FAKE_GH_RAW="isto nao e json")
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("sem JSON válido", r.stderr)
        self.assertEqual(a.registros("systemd-run"), [])

    def test_orquestrador_tambem_recusa_e_nao_abre_sessao(self):
        self.a = a = Ambiente([tarefa(29, depende_de=[12]), tarefa(12)])
        r = a.rodar_py()
        self.assertEqual(r.returncode, 4, r.stdout + r.stderr)
        self.assertIn("tarefa #29 está antes da #12, de quem depende", r.stderr)
        self.assertEqual(a.sessoes(), [])


class TestValidarCli(Base):
    def cli(self, a, **env):
        import subprocess
        return subprocess.run(["python3", "-I", NOITE_PY, "--validar", a.repo], cwd=a.repo,
                              env=a.env(**env), capture_output=True, text=True, timeout=60)

    def test_cli_fila_valida_sai_0(self):
        self.a = a = Ambiente([tarefa(11)])
        r = self.cli(a)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("fila válida", r.stdout)

    def test_cli_erros_um_por_linha_sai_1(self):
        self.a = a = Ambiente([tarefa(29, depende_de=[12]), tarefa(12)],
                              autorizacoes={"dependencias": ["zod 4"]})
        r = self.cli(a)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        linhas = r.stdout.strip().splitlines()
        self.assertEqual(len(linhas), 2, linhas)
        self.assertIn("tarefa #29 está antes da #12, de quem depende", r.stdout)
        self.assertIn("dependencias: 'zod 4' sem versão exata", r.stdout)
        self.assertNotIn("fila válida", r.stdout)


if __name__ == "__main__":
    unittest.main()
