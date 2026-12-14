import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "sem-upstream.sh"


class SemUpstreamTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name) / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        subprocess.run(
            ["git", "-C", str(self.repo), "remote", "add", "upstream",
             "https://github.com/NexVar/NexNotch.git"],
            check=True,
        )

    def run_hook(self, command, env=None):
        p = subprocess.run(
            ["bash", str(HOOK)],
            input=json.dumps({"tool_input": {"command": command}, "cwd": str(self.repo)}),
            capture_output=True, text=True, timeout=20, env=env,
        )
        self.assertEqual(p.returncode, 0)
        return p.stdout

    def assert_deny(self, command):
        out = self.run_hook(command)
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_push_para_remoto_bloqueado_nega(self):
        self.assert_deny("git push upstream main")

    def test_push_com_caminho_do_git_nega(self):
        self.assert_deny("/usr/bin/git push upstream main")

    def test_comando_sem_git_nem_gh_sai_sem_rodar_git(self):
        fake = Path(self._tmp.name) / "fakebin"
        fake.mkdir()
        marcador = Path(self._tmp.name) / "git-rodou"
        script = fake / "git"
        script.write_text(f"#!/bin/sh\ntouch '{marcador}'\n")
        script.chmod(0o755)
        env = dict(os.environ, PATH=f"{fake}:{os.environ['PATH']}")
        self.assertEqual(self.run_hook("ls -la", env=env), "")
        self.assertFalse(marcador.exists())

    def test_git_status_inofensivo_permite(self):
        self.assertEqual(self.run_hook("git status"), "")


if __name__ == "__main__":
    unittest.main()
