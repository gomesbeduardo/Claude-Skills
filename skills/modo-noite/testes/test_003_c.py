"""Spec 003, fatia C: R-10 (criterios C12 e C13)."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from ambiente import Ambiente, tarefa
from test_noite import Base, EXEC, ok

SKILL = Path("/home/gomes/.claude/skills/modo-noite")
HOOK = SKILL / "hooks" / "leitura.py"
MSG = "à noite, a sessão principal delega leitura grande a um subagente (explorer ou worker)"


class TestR10Argv(Base):
    def test_003_c12_argv_sem_mcp_e_saida_curta(self):
        self.a = a = Ambiente([tarefa(12)])
        a.cenario({EXEC % 12: [ok(toca={"f12.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        s = a.sessoes()[0]
        argv = s["argv"]
        self.assertIn("--strict-mcp-config", argv)
        arq = argv[argv.index("--mcp-config") + 1]
        self.assertEqual(json.load(open(arq)), {"mcpServers": {}})
        self.assertEqual(s["env"]["BASH_MAX_OUTPUT_LENGTH"], "12000")

    def test_003_c12_settings_tem_hook_de_leitura_e_mantem_o_resto(self):
        cfg = json.load(open(SKILL / "noite-settings.json"))
        pre = cfg["hooks"]["PreToolUse"]
        self.assertEqual(pre[0]["matcher"], "Read")
        self.assertIn("hooks/leitura.py", pre[0]["hooks"][0]["command"])
        for ev in ("PreCompact", "SessionStart", "Stop"):
            self.assertIn(ev, cfg["hooks"])
        self.assertEqual(len(cfg["permissions"]["allow"]), 2)


def rodar(entrada, env_extra=None):
    env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/"), "CLAUDE_NOITE": "1"}
    env.update(env_extra or {})
    return subprocess.run(["python3", "-I", str(HOOK)],
                          input=entrada if isinstance(entrada, str) else json.dumps(entrada),
                          capture_output=True, text=True, env=env, timeout=20)


def leitura(caminho, **extra):
    d = {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {"file_path": caminho}}
    d.update(extra)
    return d


def negou(r):
    if r.returncode == 2:
        return MSG in r.stderr
    if r.stdout.strip():
        j = json.loads(r.stdout)["hookSpecificOutput"]
        return j["permissionDecision"] == "deny" and MSG in j["permissionDecisionReason"]
    return False


class TestR10Hook(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.d = Path(self._t.name)

    def arq(self, nome, tam):
        p = self.d / nome
        p.write_bytes(b"x" * tam)
        return str(p)

    def test_003_c13_hook_leitura_imagem_sem_agent_id_nega(self):
        for ext in ("png", "jpg", "jpeg", "webp", "gif", "PNG"):
            r = rodar(leitura(self.arq("print." + ext, 10)))
            self.assertTrue(negou(r), (ext, r.stdout, r.stderr))

    def test_003_c13_hook_leitura_imagem_com_agent_id_passa(self):
        r = rodar(leitura(self.arq("print.png", 10), agent_id="a1", agent_type="explorer"))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_003_c13_hook_leitura_grande_sem_limit_nega(self):
        r = rodar(leitura(self.arq("grande.txt", 50 * 1024)))
        self.assertTrue(negou(r), (r.stdout, r.stderr))

    def test_003_revisao_achado3_hook_leitura_so_limit_passa_so_offset_nega(self):
        c = self.arq("grande.txt", 50 * 1024)
        d = leitura(c)
        d["tool_input"].update({"offset": 1})
        self.assertTrue(negou(rodar(d)), "so offset")
        d = leitura(c)
        d["tool_input"].update({"limit": 200})
        r = rodar(d)
        self.assertEqual((r.returncode, r.stdout), (0, ""), "so limit")

    def test_003_c13_hook_leitura_grande_com_offset_e_limit_passa(self):
        d = leitura(self.arq("grande.txt", 50 * 1024))
        d["tool_input"].update({"offset": 1, "limit": 200})
        r = rodar(d)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_003_c13_hook_leitura_grande_com_agent_id_passa(self):
        r = rodar(leitura(self.arq("grande.txt", 50 * 1024), agent_id="a1"))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_003_c13_hook_leitura_pequena_passa(self):
        r = rodar(leitura(self.arq("pequeno.txt", 1024)))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_003_c13_hook_leitura_fail_open(self):
        for entrada in ("nao e json", "{}", json.dumps({"tool_input": 5}),
                        json.dumps(leitura(str(self.d / "inexistente.txt")))):
            r = rodar(entrada)
            self.assertEqual((r.returncode, r.stdout), (0, ""), entrada)

    def test_003_c13_hook_leitura_inerte_na_revisao_e_fora_da_noite(self):
        c = self.arq("print.png", 10)
        r = rodar(leitura(c), {"NOITE_SESSAO": "revisao"})
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        r = subprocess.run(["python3", "-I", str(HOOK)], input=json.dumps(leitura(c)),
                           capture_output=True, text=True, env={"PATH": os.environ["PATH"]}, timeout=20)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
