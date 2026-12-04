"""Testes do aviso de handoff (auto-handoff.sh e time-de-agentes.sh), 04/12/2026.

A compactação automática do Claude Code dispara perto de 368 mil tokens. Com o teto em 350 mil
o handoff era cortado no meio; o teto passou a 300 mil. O aviso volta depois da compactação e
não manda mais usar a skill claude-mem:handoff (plugin desligado).
"""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

GLOBAL = Path("/home/gomes/.claude/hooks")


def transcript(path, ctx):
    linha = {"type": "assistant", "message": {"usage": {
        "input_tokens": 2, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": ctx - 1002}}}
    path.write_text(json.dumps(linha) + "\n")


def rodar(nome, entrada, cache):
    env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/"), "XDG_CACHE_HOME": str(cache)}
    return subprocess.run(["sh", str(GLOBAL / nome)], input=json.dumps(entrada),
                          capture_output=True, text=True, env=env, timeout=20)


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.tr = self.tmp / "s.jsonl"
        self.cache = self.tmp / "cache"
        self.marca = self.cache / "claude-lembrete" / "handoff-s1"

    def handoff(self, ctx):
        transcript(self.tr, ctx)
        return rodar("auto-handoff.sh", {"session_id": "s1", "transcript_path": str(self.tr)}, self.cache)


class TestAutoHandoff(Base):
    def test_avisa_acima_de_300_mil(self):
        r = self.handoff(310_000)
        c = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("310k", c)
        self.assertIn("300k ceiling", c)
        self.assertTrue(self.marca.exists())

    def test_quieto_abaixo_de_300_mil(self):
        r = self.handoff(290_000)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_nao_manda_usar_skill_desligada(self):
        c = json.loads(self.handoff(310_000).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("claude-mem", c)
        self.assertIn("ESTADO-SESSAO.md", c)
        self.assertIn("auto-compaction", c)

    def test_avisa_uma_vez_enquanto_acima(self):
        self.handoff(310_000)
        r = self.handoff(330_000)
        self.assertEqual(r.stdout, "")

    def test_volta_a_avisar_depois_da_compactacao(self):
        self.handoff(310_000)
        r = self.handoff(120_000)  # depois da compactação
        self.assertEqual(r.stdout, "")
        self.assertFalse(self.marca.exists())
        r = self.handoff(305_000)
        self.assertIn("305k", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])


class TestTimeDeAgentes(Base):
    def test_aviso_em_300_mil(self):
        transcript(self.tr, 310_000)
        r = rodar("time-de-agentes.sh", {"prompt": "oi", "session_id": "s1",
                                         "transcript_path": str(self.tr)}, self.cache)
        out = json.loads(r.stdout)
        self.assertIn("310k > 300k ceiling", out["hookSpecificOutput"]["additionalContext"])
        self.assertIn("teto 300 mil", out["systemMessage"])

    def test_sem_aviso_em_290_mil(self):
        transcript(self.tr, 290_000)
        r = rodar("time-de-agentes.sh", {"prompt": "oi", "session_id": "s1",
                                         "transcript_path": str(self.tr)}, self.cache)
        self.assertEqual(r.stdout, "")


if __name__ == "__main__":
    unittest.main()
