import json
import os
import subprocess
import tempfile
import unittest

PADRAO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "padrao.py")
PROJ = "-home-x-proj"
PW = "mcp__plugin_playwright_playwright__"


def uso(nome):
    bloco = {"type": "tool_use", "name": nome, "input": {}}
    return {"message": {"content": [bloco]}}


def escreve(caminho, linhas):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w") as f:
        for linha in linhas:
            f.write(json.dumps(linha) + "\n")


def lista_arquivos(raiz):
    return sorted(os.path.join(d, n) for d, _, ns in os.walk(raiz) for n in ns)


def instala(base, plugin, nome, mcp):
    """Cria um plugin instalado em base e devolve o caminho do installed_plugins.json."""
    pasta = os.path.join(base, "plugins", plugin.split("@")[0])
    os.makedirs(os.path.join(pasta, ".claude-plugin"), exist_ok=True)
    with open(os.path.join(pasta, ".claude-plugin", "plugin.json"), "w") as f:
        json.dump({"name": nome}, f)
    with open(os.path.join(pasta, ".mcp.json"), "w") as f:
        json.dump({"mcpServers": {"srv": mcp}}, f)
    caminho = os.path.join(base, "installed-" + plugin.split("@")[0] + ".json")
    with open(caminho, "w") as f:
        json.dump({"version": 2, "plugins": {plugin: [{"installPath": pasta}]}}, f)
    return caminho


STDIO = {"command": "npx", "args": ["x"]}


class PadraoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raiz = os.path.join(self.tmp.name, "projects")
        self.pasta = os.path.join(self.raiz, PROJ)

    def roda(self, *args):
        cmd = ["python3", "-I", PADRAO, "--raiz", self.raiz, *args]
        r = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def sessao(self, nome, linhas):
        escreve(os.path.join(self.pasta, nome + ".jsonl"), linhas)

    def test_agrupa_por_servidor_projeto_e_quem_chamou(self):
        self.sessao("s1", [uso(PW + "browser_navigate"), uso(PW + "browser_click")])
        self.sessao("s2", [{"message": {"content": "oi"}}])
        out = self.roda()
        self.assertIn("plugin_playwright_playwright: 1/2 sessões (50%)", out)
        self.assertNotIn("browser_click", out)
        self.assertIn(PROJ + ": 1/2 sessões", out)
        self.assertIn("main=2", out)

    def test_subagente_mostra_o_tipo(self):
        self.sessao("s1", [uso(PW + "browser_navigate")])
        sub = os.path.join(self.pasta, "s1", "subagents", "agent-a")
        escreve(sub + ".jsonl", [uso("mcp__claude-in-chrome__navigate")])
        with open(sub + ".meta.json", "w") as f:
            json.dump({"agentType": "explorer"}, f)
        out = self.roda()
        bloco = out.split("claude-in-chrome:")[1]
        self.assertIn("explorer=1", bloco)

    def test_sugere_adicionar_projeto(self):
        for n in ("s1", "s2"):
            self.sessao(n, [uso(PW + "browser_navigate")])
        self.sessao("s3", [{"message": {"content": "oi"}}])
        lista = os.path.join(self.tmp.name, "lista.json")
        with open(lista, "w") as f:
            json.dump([{"plugin": "playwright@official", "nome": "Playwright", "projetos": []}], f)
        out = self.roda("--lista", lista)
        self.assertIn("Sugestão: adicionar " + PROJ + " em projetos do Playwright", out)

    def test_sugere_desligar_plugin_nunca_usado(self):
        self.sessao("s1", [uso(PW + "browser_navigate")])
        cfg = os.path.join(self.tmp.name, "settings.json")
        with open(cfg, "w") as f:
            json.dump({"enabledPlugins": {"morto@official": True}}, f)
        inst = instala(self.tmp.name, "morto@official", "morto", STDIO)
        out = self.roda("--settings", cfg, "--instalados", inst)
        self.assertIn("Sugestão: desligar morto@official", out)

    def test_desligar_so_considera_plugin_com_mcp(self):
        self.sessao("s1", [uso(PW + "browser_navigate")])
        base = os.path.join(self.tmp.name, "plugins")
        sem, com = os.path.join(base, "semmcp"), os.path.join(base, "commcp")
        os.makedirs(sem)
        os.makedirs(com)
        with open(os.path.join(com, ".mcp.json"), "w") as f:
            json.dump({"mcpServers": {"srv": STDIO}}, f)
        instalados = os.path.join(self.tmp.name, "installed.json")
        with open(instalados, "w") as f:
            json.dump({"version": 2, "plugins": {"semmcp@x": [{"installPath": sem}], "commcp@x": [{"installPath": com}]}}, f)
        cfg = os.path.join(self.tmp.name, "settings.json")
        with open(cfg, "w") as f:
            json.dump({"enabledPlugins": {"semmcp@x": True, "commcp@x": True}}, f)
        out = self.roda("--settings", cfg, "--instalados", instalados)
        self.assertIn("Sugestão: desligar commcp@x", out)
        self.assertNotIn("semmcp@x", out)

    def test_nao_sugere_adicionar_projeto_ja_na_lista(self):
        for n in ("s1", "s2"):
            self.sessao(n, [uso(PW + "browser_navigate")])
        lista = os.path.join(self.tmp.name, "lista.json")
        with open(lista, "w") as f:
            json.dump([{"plugin": "playwright@official", "nome": "Playwright", "projetos": ["/home/x/proj"]}], f)
        out = self.roda("--lista", lista)
        self.assertNotIn("Sugestão: adicionar", out)

    def test_prefixo_usa_o_nome_do_manifesto(self):
        self.sessao("s1", [uso("mcp__plugin_curto_srv__tool")])
        cfg = os.path.join(self.tmp.name, "settings.json")
        with open(cfg, "w") as f:
            json.dump({"enabledPlugins": {"outro-id@x": True}}, f)
        inst = instala(self.tmp.name, "outro-id@x", "curto", STDIO)
        out = self.roda("--settings", cfg, "--instalados", inst)
        self.assertNotIn("desligar", out)

    def test_agente_de_workflow_conta_como_subagente_da_sessao(self):
        self.sessao("s1", [uso(PW + "browser_navigate")])
        sub = os.path.join(self.pasta, "s1", "subagents", "workflows", "wf_x", "agent-a.jsonl")
        escreve(sub, [uso(PW + "browser_click")])
        out = self.roda()
        self.assertIn("Sessões na janela: 1", out)
        self.assertIn("plugin_playwright_playwright: 1/1 sessões", out)
        self.assertIn("subagente=1", out)

    def test_nao_sugere_desligar_plugin_http_nem_ausente_dos_instalados(self):
        self.sessao("s1", [uso(PW + "browser_navigate")])
        cfg = os.path.join(self.tmp.name, "settings.json")
        with open(cfg, "w") as f:
            json.dump({"enabledPlugins": {"web@x": True, "fantasma@builtin": True}}, f)
        inst = instala(self.tmp.name, "web@x", "web", {"type": "http", "url": "https://x"})
        out = self.roda("--settings", cfg, "--instalados", inst)
        self.assertNotIn("desligar", out)

    def test_nao_cria_arquivos(self):
        self.sessao("s1", [uso(PW + "browser_navigate")])
        antes = lista_arquivos(self.tmp.name)
        self.roda()
        self.assertEqual(lista_arquivos(self.tmp.name), antes)


if __name__ == "__main__":
    unittest.main()
