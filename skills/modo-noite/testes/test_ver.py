import hashlib
import json
import os
import subprocess
import time
import unittest

from ambiente import Ambiente, tarefa, LAUNCHER, SKILL
from test_noite import Base

VER = os.path.join(SKILL, "ver.py")
MD = ("# Noite de 18/11/2026\n<!-- noite-id: 20261118-2302 -->\n\nInício 23:02, fim 06:41. "
      "Parou por: fila concluída.\n\n## Resumo\n| #11 | feita |\n\n## Pendências\n\n"
      "## Detalhe por tarefa\nDETALHE-SECRETO\n")


def ev(**kw):
    return json.dumps(kw, ensure_ascii=False) + "\n"


def init(sid="sess-abc"):
    return ev(type="system", subtype="init", session_id=sid)


def tool(nome, **inp):
    return ev(type="assistant", message={"content": [{"type": "tool_use", "name": nome, "input": inp}]})


def texto(t):
    return ev(type="assistant", message={"content": [{"type": "text", "text": t}]})


def resultado(status="pronto", sid="sess-abc", denials=()):
    return ev(type="result", subtype="success", is_error=False, session_id=sid,
              result="feito\nNOITE_STATUS: %s\nNOITE_RESUMO: ok" % status, total_cost_usd=0.01,
              num_turns=7, permission_denials=[{"tool_name": "Bash", "tool_input": {"command": d}} for d in denials])


class BaseVer(Base):
    def novo(self):
        self.a = a = Ambiente([tarefa(11)])
        os.makedirs(os.path.join(a.repo, ".noite", "logs"))
        return a

    def log(self, a, nome, conteudo, mtime=None):
        p = os.path.join(a.repo, ".noite", "logs", nome)
        with open(p, "a") as f:
            f.write(conteudo)
        if mtime:
            os.utime(p, (mtime, mtime))
        return p

    def ver(self, a, **extra):
        env = a.env(NOITE_VER_POLL="0.05", NOITE_VER_OCIOSO="0.4", **extra)
        return subprocess.run(["python3", "-I", VER, a.repo], env=env, capture_output=True, text=True, timeout=60)

    def popen(self, a):
        env = a.env(NOITE_VER_POLL="0.05", NOITE_VER_OCIOSO="0.6")
        return subprocess.Popen(["python3", "-I", VER, a.repo], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)

    def lock(self, a):
        p = os.path.join(a.repo, ".noite", "lock")
        open(p, "w").write("{}")
        return p


class TestVer(BaseVer):
    def test_ver_formata_eventos_e_mostra_resumo_no_fim(self):
        a = self.novo()
        a.escrever_md(MD)
        self.log(a, "11-1.jsonl", init() + tool("Bash", command="pnpm test") + texto("rodando os testes") +
                 ev(type="system", subtype="compact_boundary") +
                 resultado(denials=["rm -rf /"]))
        r = self.ver(a)
        self.assertEqual(r.returncode, 0, r.stderr)
        s = r.stdout
        for esperado in ("executar #11", "sess-abc", "▸ Bash pnpm test", "· rodando os testes",
                         "⟳ compactação", "✗ recusado", "rm -rf /", "■ fim: success", "NOITE_STATUS pronto",
                         "$0.01", "7 turnos", "claude --resume sess-abc", "Parou por: fila concluída"):
            self.assertIn(esperado, s)
        self.assertRegex(s, r"(?m)^\d\d:\d\d ")
        self.assertNotIn("DETALHE-SECRETO", s)

    def test_ver_resume_nomes_de_sessao_e_trunca(self):
        a = self.novo()
        self.log(a, "revisao-11.jsonl", init() + tool("Read", file_path="/x/" + "a" * 300) +
                 texto("t" * 500) + tool("Task", description="d1") + tool("Agent", prompt="p1"))
        r = self.ver(a)
        s = r.stdout
        self.assertIn("revisao #11", s)
        self.assertIn("▸ Read /x/aaa", s)
        self.assertNotIn("a" * 150, s)
        self.assertNotIn("t" * 250, s)
        self.assertIn("▸ Task d1", s)
        self.assertIn("▸ Agent p1", s)
        a2 = self.novo() if False else None

    def test_ver_publicar_e_ignora_verificar(self):
        a = self.novo()
        self.log(a, "publicar-11.jsonl", init() + texto("abrindo pr"), mtime=time.time() - 50)
        self.log(a, "verificar-11-1.jsonl", init() + texto("NAO-DEVE-APARECER"))
        s = self.ver(a).stdout
        self.assertIn("publicar #11", s)
        self.assertNotIn("NAO-DEVE-APARECER", s)

    def test_ver_ao_abrir_mostra_so_as_ultimas_15_linhas(self):
        a = self.novo()
        self.log(a, "11-1.jsonl", init() + "".join(tool("Bash", command="cmd%02d" % i) for i in range(40)))
        s = self.ver(a).stdout
        self.assertIn("cmd39", s)
        self.assertIn("cmd25", s)
        self.assertNotIn("cmd24", s)
        self.assertNotIn("cmd00", s)

    def test_ver_sem_noite_avisa_e_sai(self):
        a = self.novo()
        r = self.ver(a)
        self.assertEqual(r.returncode, 0)
        self.assertIn("Nenhuma noite", r.stdout)

    def test_ver_troca_para_o_log_mais_novo_com_separador(self):
        a = self.novo()
        a.escrever_md(MD)
        lock = self.lock(a)
        self.log(a, "11-1.jsonl", init("s1") + texto("primeira sessao"), mtime=time.time() - 100)
        p = self.popen(a)
        time.sleep(0.6)
        self.log(a, "11-2.jsonl", init("s2") + texto("segunda sessao"), mtime=time.time())
        time.sleep(0.6)
        os.remove(lock)
        out, err = p.communicate(timeout=30)
        self.assertEqual(p.returncode, 0, err)
        self.assertLess(out.index("primeira sessao"), out.index("segunda sessao"))
        self.assertIn("s2", out)
        self.assertIn("Parou por", out)

    def test_ver_segue_ao_vivo_e_trata_linha_parcial(self):
        a = self.novo()
        a.escrever_md(MD)
        lock = self.lock(a)
        linha = texto("linha inteira depois")
        self.log(a, "11-1.jsonl", init() + linha[:20])
        p = self.popen(a)
        time.sleep(0.6)
        self.log(a, "11-1.jsonl", linha[20:])
        time.sleep(0.6)
        os.remove(lock)
        out, err = p.communicate(timeout=30)
        self.assertEqual(out.count("linha inteira depois"), 1, out + err)

    def test_ver_so_le_nunca_escreve(self):
        a = self.novo()
        a.escrever_md(MD)
        self.log(a, "11-1.jsonl", init() + texto("x") + resultado())

        def hash_dir():
            h = []
            for raiz, _, fs in sorted(os.walk(os.path.join(a.repo, ".noite"))):
                for f in sorted(fs):
                    p = os.path.join(raiz, f)
                    h.append((p, os.stat(p).st_mtime_ns, hashlib.sha1(open(p, "rb").read()).hexdigest()))
            return h, hashlib.sha1(open(a.md_path, "rb").read()).hexdigest(), a.worktrees()

        antes = hash_dir()
        self.ver(a)
        self.assertEqual(antes, hash_dir())


class TestLauncherVer(BaseVer):
    def test_launcher_abre_aba_do_gnome_terminal_com_display(self):
        self.a = a = Ambiente([tarefa(11)])
        r = a.rodar_launcher(DISPLAY=":0", WAYLAND_DISPLAY="")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        regs = a.registros("gnome-terminal")
        self.assertEqual(len(regs), 1)
        self.assertEqual(regs[0]["argv"], ["--tab", "--title", "noite proj", "--", LAUNCHER, "ver",
                                           os.path.realpath(a.repo)])

    def test_launcher_sem_display_imprime_a_dica(self):
        self.a = a = Ambiente([tarefa(11)])
        r = a.rodar_launcher(DISPLAY="", WAYLAND_DISPLAY="")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.registros("gnome-terminal"), [])
        self.assertIn("abra o acompanhamento com: noite ver " + os.path.realpath(a.repo), r.stdout)

    def test_launcher_nao_falha_se_a_aba_nao_abre(self):
        self.a = a = Ambiente([tarefa(11)])
        r = a.rodar_launcher(DISPLAY=":0", FAKE_GNOME_FALHA="1")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("noite ver", r.stdout + r.stderr)

    def test_noite_ver_nao_faz_preflight_nem_systemd(self):
        self.a = a = Ambiente([tarefa(11)])
        # pendencia em aberto bloquearia o preflight; o ver precisa funcionar mesmo assim
        a.escrever_md("## Pendências\n### P1 · #11 · X\nPergunta: y\nResposta:\n")
        os.makedirs(os.path.join(a.repo, ".noite"))
        r = subprocess.run(["bash", LAUNCHER, "ver", a.repo], env=a.env(NOITE_VER_POLL="0.05", NOITE_VER_OCIOSO="0.3"),
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Nenhuma noite", r.stdout)
        self.assertEqual(a.registros("systemd-run"), [])
        self.assertEqual(a.registros("systemctl"), [])
        self.assertFalse(os.path.exists(os.path.join(a.repo, ".noite", "lock")))


if __name__ == "__main__":
    unittest.main()
