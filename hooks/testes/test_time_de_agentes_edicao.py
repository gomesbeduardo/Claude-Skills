import json
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "time-de-agentes-edicao.sh"
BASE_COMMIT = "22afe94"
SUB = {"agent_id": "a1", "agent_type": "worker"}


def run(script, payload):
    p = subprocess.run(
        ["bash", str(script)], input=json.dumps(payload),
        capture_output=True, text=True, timeout=20,
    )
    return p.returncode, p.stdout


def edit(path, tool="Edit", **extra):
    return {"tool_name": tool, "tool_input": {"file_path": str(path)}, **extra}


class TimeDeAgentesEdicaoTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo = self.tmp / "repo"
        (self.repo / ".git").mkdir(parents=True)

    def config(self, data, root=None):
        d = (root or self.repo) / ".claude"
        d.mkdir(parents=True, exist_ok=True)
        (d / "time-de-agentes.json").write_text(json.dumps(data))

    def assert_allow(self, payload):
        code, out = run(HOOK, payload)
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def assert_deny(self, payload, trecho):
        code, out = run(HOOK, payload)
        self.assertEqual(code, 0)
        data = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(data["permissionDecision"], "deny")
        self.assertIn(trecho, data["permissionDecisionReason"])

    def sub_deny(self, rel):
        self.assert_deny(edit(self.repo / rel, **SUB), "Área sensível: subagente não edita")

    def sub_allow(self, rel):
        self.assert_allow(edit(self.repo / rel, **SUB))

    def test_subagent_env_denied(self):
        self.sub_deny(".env.local")

    def test_subagent_lockfile_manifest_ci_denied(self):
        for rel in ("pnpm-lock.yaml", "package.json", ".github/workflows/ci.yml", ".gitlab-ci.yml"):
            with self.subTest(rel=rel):
                self.sub_deny(rel)

    def test_subagent_auth_and_migrations_denied(self):
        for rel in ("src/auth/session.ts", "db/migrations/001.sql"):
            with self.subTest(rel=rel):
                self.sub_deny(rel)

    def test_subagent_prose_and_lookalikes_allowed(self):
        for rel in ("docs/specs/012-auth.md", "src/author.ts", "src/workflow.ts"):
            with self.subTest(rel=rel):
                self.sub_allow(rel)

    def test_subagent_sensivel_glob_from_config(self):
        self.config({"opusCodaDireto": ["api/*"], "sensivel": ["src/billing/*"]})
        self.sub_deny("src/billing/calc.ts")

    def test_subagent_without_sensivel_allowed(self):
        self.config({"opusCodaDireto": ["api/*"]})
        self.sub_allow("src/billing/calc.ts")

    def test_security_reviewer_cannot_write(self):
        payload = edit(self.repo / "notes.md", tool="Write", agent_id="a2", agent_type="revisor-seguranca")
        self.assert_deny(payload, "O revisor-seguranca só lê: relate o achado, quem corrige é o worker.")

    def test_main_session_same_as_base(self):
        base = subprocess.run(
            ["git", "show", f"{BASE_COMMIT}:hooks/time-de-agentes-edicao.sh"],
            capture_output=True, text=True, timeout=20,
            cwd=HOOK.parent, check=True,
        ).stdout
        base_script = self.tmp / "base.sh"
        base_script.write_text(base)
        payload = edit(self.repo / ".env")
        self.assertEqual(run(HOOK, payload), run(base_script, payload))

    def test_worktree_git_file_stops_walk_up(self):
        outer = self.tmp / "outer"

        def layout(git_as_file):
            (outer / ".git").mkdir(parents=True, exist_ok=True)
            self.config({"opusCodaDireto": ["api/*"]}, root=outer)
            wt = outer / "wt"
            wt.mkdir(exist_ok=True)
            git = wt / ".git"
            if git.is_dir():
                git.rmdir()
            if git.is_file():
                git.unlink()
            if git_as_file:
                git.write_text("gitdir: /nonexistent\n")
            else:
                git.mkdir()
            return run(HOOK, edit(wt / "web" / "x.ts"))

        com_arquivo = layout(True)
        com_diretorio = layout(False)
        self.assertEqual(com_arquivo, com_diretorio)
        self.assertNotIn("opusCodaDireto", com_arquivo[1])

    def test_subagent_project_dir_named_like_auth_or_migrations(self):
        for nome in ("oauth-app", "migrations-tool"):
            root = self.tmp / nome
            (root / ".git").mkdir(parents=True)
            with self.subTest(nome=nome):
                self.assert_allow(edit(root / "src" / "x.ts", **SUB))
        self.assert_deny(edit(self.tmp / "oauth-app" / "src" / "auth" / "x.ts", **SUB),
                         "Área sensível: subagente não edita")

    def test_subagent_authorization_like_names_denied(self):
        for rel in ("src/authorization/policy.ts", "src/authorize.ts"):
            with self.subTest(rel=rel):
                self.sub_deny(rel)

    def test_subagent_author_words_allowed(self):
        for rel in ("src/authors/list.ts", "AUTHORS", "src/authored_by.ts"):
            with self.subTest(rel=rel):
                self.sub_allow(rel)

    def test_subagent_sensivel_path_is_normalized(self):
        self.config({"opusCodaDireto": [], "sensivel": ["src/billing/*"]})
        (self.repo / "src" / "billing").mkdir(parents=True)
        (self.repo / "link").symlink_to(self.repo / "src" / "billing")
        for raw in ("src/x/../billing/a.ts", "src//billing/a.ts", "src/./billing/a.ts", "link/a.ts"):
            with self.subTest(raw=raw):
                self.assert_deny(edit(f"{self.repo}/{raw}", **SUB), "Área sensível: subagente não edita")

    def test_subagent_auth_dotdot_denied(self):
        self.sub_deny("src/x/../auth/a.ts")

    def test_subagent_env_prefix_and_more_lockfiles_denied(self):
        for rel in (".envrc", ".env-production", ".env_local", "npm-shrinkwrap.json", "deno.lock"):
            with self.subTest(rel=rel):
                self.sub_deny(rel)

    def test_subagent_author_casings(self):
        for rel in ("src/AuthorCard.tsx", "src/authorList.ts"):
            with self.subTest(rel=rel):
                self.sub_allow(rel)
        for rel in ("src/AuthorizationService.ts", "src/AUTHORIZATION.py"):
            with self.subTest(rel=rel):
                self.sub_deny(rel)

    def test_subagent_relative_path_uses_cwd_and_returns_fast(self):
        t0 = time.monotonic()
        self.assert_deny({"tool_name": "Edit", "tool_input": {"file_path": "src/auth/a.ts"},
                          "cwd": str(self.repo), **SUB}, "Área sensível: subagente não edita")
        self.assertLess(time.monotonic() - t0, 2)
        # $TMPDIR (/tmp/claude-1000) não está dentro de repo git; o diretório abaixo não tem .git até "/".
        nogit = self.tmp / "nogit"
        nogit.mkdir()
        t0 = time.monotonic()
        run(HOOK, {"tool_name": "Edit", "tool_input": {"file_path": "src/x.ts"}, "cwd": str(nogit), **SUB})
        self.assertLess(time.monotonic() - t0, 2)


if __name__ == "__main__":
    unittest.main()
