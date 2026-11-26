"""Spec 004 R-08, C9: hook global noite-reservada.sh (PreToolUse Write|Edit|NotebookEdit)."""
import json
import os
import subprocess
import unittest
from pathlib import Path

HOOK = Path("/home/gomes/.claude/hooks/noite-reservada.sh")
SETTINGS = Path("/home/gomes/.claude/settings.json")
MSG = ("a pasta .noite/ é só do modo noite. Handoff de dia vai no ESTADO-SESSAO.md, rascunho no scratchpad "
       "da sessão e documento em docs/.")


def rodar(entrada, noite=False):
    env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/")}
    if noite:
        env["CLAUDE_NOITE"] = "1"
    return subprocess.run(["sh", str(HOOK)], input=entrada if isinstance(entrada, str) else json.dumps(entrada),
                          capture_output=True, text=True, env=env, timeout=20)


def payload(ferramenta, **ti):
    return {"hook_event_name": "PreToolUse", "tool_name": ferramenta, "tool_input": ti}


class TestC9(unittest.TestCase):
    def test_004_c9_nega_write_em_noite_sem_claude_noite(self):
        r = rodar(payload("Write", file_path="/x/.noite/a.md", content="oi"))
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn(MSG, r.stderr)

    def test_004_c9_nega_edit_e_notebook(self):
        self.assertEqual(rodar(payload("Edit", file_path="/x/.noite/handoff-1.md", old_string="a", new_string="b")).returncode, 2)
        r = rodar(payload("NotebookEdit", notebook_path="/x/.noite/n.ipynb", new_source="x"))
        self.assertEqual(r.returncode, 2)
        self.assertIn(MSG, r.stderr)

    def test_004_c9_passa_com_claude_noite(self):
        r = rodar(payload("Write", file_path="/x/.noite/a.md", content="oi"), noite=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, "")

    def test_004_c9_passa_fora_da_noite(self):
        for p in ("/x/docs/a.md", "/x/noite/a.md", "/x/.noitexyz/a.md", "/x/a.noite"):
            r = rodar(payload("Write", file_path=p, content="oi"))
            self.assertEqual(r.returncode, 0, p)

    def test_004_c9_passa_payload_ilegivel(self):
        for lixo in ("", "não é json", "{", json.dumps({"tool_input": 3}), json.dumps({})):
            self.assertEqual(rodar(lixo).returncode, 0, lixo)

    def test_004_c9_registrado_no_settings_global(self):
        cfg = json.load(open(SETTINGS))
        regs = [h for g in cfg["hooks"]["PreToolUse"] if g.get("matcher") == "Write|Edit|NotebookEdit"
                for h in g["hooks"]]
        self.assertTrue(any(h["command"].endswith("hooks/noite-reservada.sh") for h in regs), regs)
        self.assertIn("time-de-agentes-edicao.sh", json.dumps(cfg["hooks"]["PreToolUse"]))  # o resto segue


if __name__ == "__main__":
    unittest.main()
