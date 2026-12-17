import json
import os
import shutil
import subprocess
import tempfile
import time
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

    def settings(self, ligado):
        f = Path(self.tmp.name) / f"settings-{ligado}.json"
        f.write_text(json.dumps({"enabledPlugins": {"playwright@claude-plugins-official": ligado}}))
        return f

    def run_hook(self, prompt, cwd=f"{HOME}/TCC", session="s1", lista=LISTA, settings=None):
        env = dict(
            os.environ,
            MCP_SOB_DEMANDA_SETTINGS=str(settings or self.settings(False)),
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

    def test_mensagem_de_agente_ou_sessao_nao_gasta_o_disparo(self):
        msg = ('Another Claude session sent a message:\n<agent-message from="x">\n'
               'report about Playwright screenshot')
        self.assertEqual(self.run_hook(msg), (0, ""))
        code, out = self.run_hook("confere a tela com screenshot")
        self.assertEqual(code, 0)
        self.assertIn("Quer usar o Playwright nesta sessão?", self.contexto(out))

    def test_palavra_so_casa_inteira(self):
        self.assertEqual(self.run_hook("o commit a3e2e9f quebrou"), (0, ""))
        code, out = self.run_hook("roda o e2e", session="s2")
        self.assertIn("Quer usar o Playwright nesta sessão?", self.contexto(out))

    def test_plugin_ligado_nas_settings_nao_injeta(self):
        code, out = self.run_hook("confere a tela com screenshot", settings=self.settings(True))
        self.assertEqual((code, out), (0, ""))

    def roda_sem_pid(self, script):
        """Roda o hook sem MCP_SOB_DEMANDA_CLAUDE_PID, dentro de `script` (shell); devolve a saída."""
        tmp = Path(self.tmp.name)
        (tmp / "in.json").write_text(json.dumps(
            {"session_id": "s1", "cwd": f"{HOME}/TCC", "prompt": "confere a tela com screenshot"}))
        env = {k: v for k, v in os.environ.items() if k != "MCP_SOB_DEMANDA_CLAUDE_PID"}
        env.update(MCP_SOB_DEMANDA_LISTA=str(LISTA), MCP_SOB_DEMANDA_CACHE=str(tmp / "cache"))
        subprocess.run(["bash", "-c", script.format(hook=HOOK, ent=tmp / "in.json", out=tmp / "out",
                                                    fake=tmp / "claude", done=tmp / "done")],
                       env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        for _ in range(100):
            if (tmp / "done").exists():
                break
            time.sleep(0.1)
        return (tmp / "out").read_text()

    def test_sobe_ate_o_claude_e_ignora_processo_de_fora_da_sessao(self):
        shutil.copy(shutil.which("bash"), Path(self.tmp.name) / "claude")
        # irmão do hook sob um processo com comm "claude": a sessão já tem Playwright
        out = self.roda_sem_pid(
            '{fake} -c \'exec -a "npm exec @playwright/mcp@latest" sleep 30 & sp=$!; sleep 0.3; '
            'bash -c "bash {hook} <{ent} >{out}"; kill $sp; touch {done}\'')
        self.assertEqual(out, "")

    def test_sem_ancestral_claude_usa_o_pai_e_nao_a_maquina_inteira(self):
        # Playwright de outra sessão, fora da árvore do hook
        self.filhos.append(subprocess.Popen(
            ["bash", "-c", 'exec -a "npm exec @playwright/mcp@latest" sleep 30']))
        # o subshell em segundo plano é órfão: acima dele não há processo claude
        out = self.roda_sem_pid('( bash {hook} <{ent} >{out}; touch {done} ) &')
        self.assertIn("Quer usar o Playwright nesta sessão?", self.contexto(out))


if __name__ == "__main__":
    unittest.main()
