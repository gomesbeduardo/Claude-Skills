import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "pr-revisao.py"
FINAL = "Desenvolvido com apoio do Claude Code."
TRAILER = "Co-Authored-By: Claude <noreply@anthropic.com>"
CORPO = (
    "## Contexto\nx\n\n## O que mudou\nx\n\n## Como testar\nx\n\n## Riscos\nx\n\n"
    "## Revisão\n- PR reviewer (Opus): **aprovado**\n\n"
)


def roda(cmd, cwd):
    entrada = json.dumps({"tool_name": "Bash", "tool_input": {"command": cmd}, "cwd": cwd})
    p = subprocess.run([sys.executable, "-I", str(HOOK)], input=entrada,
                       capture_output=True, text=True, timeout=30)
    return p.returncode, p.stdout


class PrRevisaoAtribuicaoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.cwd = cls._tmp.name
        subprocess.run(["git", "init", "-q", cls.cwd], check=True)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def decide(self, cmd):
        code, out = roda(cmd, self.cwd)
        self.assertEqual(code, 0)
        return json.loads(out)["hookSpecificOutput"] if out.strip() else None

    def assert_allow(self, cmd):
        self.assertIsNone(self.decide(cmd))

    def assert_deny(self, cmd, trecho=None):
        d = self.decide(cmd)
        self.assertIsNotNone(d, "esperava deny, veio allow")
        self.assertEqual(d["permissionDecision"], "deny")
        if trecho:
            self.assertIn(trecho, d["permissionDecisionReason"])

    def pr(self, corpo):
        return f"gh pr create --title 'feat: x' --body '{corpo}'"

    # PR/MR
    def test_01_corpo_valido(self):
        self.assert_allow(self.pr(CORPO + FINAL))

    def test_02_corpo_com_claude_session(self):
        self.assert_deny(self.pr(CORPO + "Claude-Session: https://claude.ai/code/session_01ABC\n" + FINAL),
                         "Claude-Session")

    def test_03_corpo_generated_with(self):
        self.assert_deny(self.pr(CORPO + "🤖 Generated with [Claude Code](https://claude.com/claude-code)"),
                         "Generated with")

    def test_04_corpo_sem_linha_final(self):
        self.assert_deny(self.pr(CORPO.rstrip()), FINAL)

    # git commit
    def test_05_commit_com_trailer(self):
        self.assert_allow(f'git commit -m "fix: x" -m "{TRAILER}"')

    def test_06_commit_heredoc_trailer_com_versao(self):
        cmd = ("git commit -F - <<'EOF'\nfix: x\n\n"
               "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nEOF")
        self.assert_deny(cmd, "Co-Authored-By")

    def test_07_commit_com_claude_session(self):
        self.assert_deny(f'git commit -m "fix: x" -m "{TRAILER}" '
                         '-m "Claude-Session: https://claude.ai/code/session_01ABC"', "Claude-Session")

    def test_08_commit_sem_trailer(self):
        self.assert_deny('git commit -m "fix: x"', "Co-Authored-By")

    def test_09_commit_amend_no_edit(self):
        self.assert_allow("git commit --amend --no-edit")

    def test_10_commit_coautor_humano(self):
        self.assert_allow(f'git commit -m "fix: x" -m "Co-Authored-By: Ana <ana@example.com>" -m "{TRAILER}"')

    def test_11_commit_cat_heredoc(self):
        cmd = f"git commit -m \"$(cat <<'EOF'\nfix: x\n\n{TRAILER}\nEOF\n)\""
        self.assert_allow(cmd)


if __name__ == "__main__":
    unittest.main()
