import json
import subprocess
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "recursos.sh"


def run(command):
    p = subprocess.run(
        ["bash", str(HOOK)],
        input=json.dumps({"tool_name": "Bash", "tool_input": {"command": command}}),
        capture_output=True, text=True, timeout=20,
    )
    return p.returncode, p.stdout


class RecursosTest(unittest.TestCase):
    def assert_allow(self, command):
        code, out = run(command)
        self.assertEqual(code, 0)
        self.assertNotIn("deny", out)

    def assert_deny(self, command):
        code, out = run(command)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_servidor_sem_timeout_nega(self):
        self.assert_deny("pnpm dev")

    def test_bash_c_com_servidor_nega(self):
        self.assert_deny("bash -c 'pnpm dev'")

    def test_sh_c_aspas_duplas_com_nohup_nega(self):
        self.assert_deny('sh -c "nohup python3 app.py"')

    def test_bash_c_com_timeout_permite(self):
        self.assert_allow("timeout 30m pnpm dev")
        self.assert_allow("bash -c 'timeout 30m pnpm dev'")

    def test_texto_entre_aspas_fora_de_bash_c_e_ignorado(self):
        self.assert_allow('git commit -m "rode pnpm dev depois"')

    def test_bash_c_inofensivo_permite(self):
        self.assert_allow("bash -c 'echo ok'")


if __name__ == "__main__":
    unittest.main()
