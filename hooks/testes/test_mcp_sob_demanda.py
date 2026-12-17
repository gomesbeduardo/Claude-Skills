import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "mcp-sob-demanda.sh"
LISTA = Path(__file__).resolve().parent.parent / "dados" / "mcp-sob-demanda.json"
HOME = os.path.expanduser("~")


class McpSobDemandaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.filhos = []

    def tearDown(self):
        for f in self.filhos:
            f.kill()
            f.wait()
        self.tmp.cleanup()

    def run_hook(self, prompt, cwd=f"{HOME}/TCC", session="s1", lista=LISTA):
        env = dict(
            os.environ,
            MCP_SOB_DEMANDA_LISTA=str(lista),
            MCP_SOB_DEMANDA_CACHE=self.tmp.name,
            MCP_SOB_DEMANDA_CLAUDE_PID=str(os.getpid()),
        )
        p = subprocess.run(
            ["bash", str(HOOK)],
            input=json.dumps({"session_id": session, "cwd": cwd, "prompt": prompt}),
            capture_output=True, text=True, timeout=20, env=env,
        )
        return p.returncode, p.stdout

    def contexto(self, out):
        return json.loads(out)["hookSpecificOutput"]["additionalContext"]

    def test_prompt_sem_gatilho_fora_de_projeto_nao_injeta(self):
        code, out = self.run_hook("resume o capítulo 2")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_palavra_no_prompt_injeta_pergunta_e_comandos(self):
        code, out = self.run_hook("confere a tela de login com screenshot")
        self.assertEqual(code, 0)
        ctx = self.contexto(out)
        self.assertIn("Quer usar o Playwright nesta sessão?", ctx)
        self.assertIn("/plugin enable playwright@claude-plugins-official", ctx)
        self.assertIn("/reload-plugins", ctx)

    def test_projeto_injeta_sem_palavra(self):
        for cwd in (f"{HOME}/dev/asten/super-app", f"{HOME}/dev/asten/super-app/apps/web"):
            with self.subTest(cwd=cwd):
                code, out = self.run_hook("faz o commit", cwd=cwd, session=cwd)
                self.assertEqual(code, 0)
                self.assertIn("Quer usar o Playwright nesta sessão?", self.contexto(out))

    def test_so_injeta_uma_vez_por_sessao(self):
        self.assertNotEqual(self.run_hook("abre o navegador")[1], "")
        self.assertEqual(self.run_hook("abre o navegador de novo")[1], "")

    def test_plugin_ja_rodando_na_sessao_nao_injeta(self):
        self.filhos.append(subprocess.Popen(
            ["bash", "-c", 'exec -a "npm exec @playwright/mcp@latest" sleep 30']))
        code, out = self.run_hook("confere a tela de login com screenshot")
        self.assertEqual(code, 0)
        self.assertEqual(out, "")

    def test_lista_invalida_ou_ausente_nao_injeta(self):
        ruim = Path(self.tmp.name) / "ruim.json"
        ruim.write_text("{nao e json")
        for lista in (ruim, Path(self.tmp.name) / "nao-existe.json"):
            with self.subTest(lista=lista.name):
                code, out = self.run_hook("screenshot", lista=lista)
                self.assertEqual(code, 0)
                self.assertEqual(out, "")


if __name__ == "__main__":
    unittest.main()
