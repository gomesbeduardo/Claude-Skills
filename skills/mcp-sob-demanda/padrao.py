"""Mostra, a partir das transcrições locais, quais sessões, projetos e agentes
usaram cada servidor MCP nos últimos N dias, e sugere mudanças. Só imprime."""
import argparse
import collections
import glob
import json
import os
import re
import time

HOME = os.path.expanduser("~/.claude")
MIN_PCT_PROJETO = 20
MIN_SESSOES_PROJETO = 2
MAX_PCT_DESLIGAR = 2


def servidor(nome):
    """mcp__<srv>__<tool> -> <srv>; mcp__plugin_<p>_<srv>__<tool> -> plugin_<p>_<srv>."""
    return nome.split("__")[1]


def le_transcricao(caminho):
    """Devolve (contagem de chamadas por servidor, agentType ou None)."""
    chamadas = collections.Counter()
    tipo = None
    with open(caminho, errors="ignore") as f:
        for linha in f:
            if '"tool_use"' not in linha and '"agentType"' not in linha:
                continue
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            tipo = tipo or d.get("agentType")
            msg = d.get("message")
            conteudo = msg.get("content") if isinstance(msg, dict) else None
            if not isinstance(conteudo, list):
                continue
            for b in conteudo:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name", "").startswith("mcp__"):
                    chamadas[servidor(b["name"])] += 1
    return chamadas, tipo


def coleta(raiz, dias):
    """Devolve {(projeto, sessão): {servidor: {quem: chamadas}}} das transcrições recentes."""
    limite = time.time() - dias * 86400
    sessoes = {}
    for caminho in glob.glob(os.path.join(raiz, "*", "**", "*.jsonl"), recursive=True):
        if os.path.getmtime(caminho) < limite:
            continue
        partes = os.path.relpath(caminho, raiz).split(os.sep)
        sub = "subagents" in partes[:-1]
        sessao = partes[1] if sub else partes[-1][: -len(".jsonl")]
        chamadas, tipo = le_transcricao(caminho)
        tipo = carrega_json(caminho[: -len(".jsonl")] + ".meta.json", {}).get("agentType") or tipo
        uso = sessoes.setdefault((partes[0], sessao), collections.defaultdict(collections.Counter))
        quem = (tipo or "subagente") if sub else "main"
        for srv, n in chamadas.items():
            uso[srv][quem] += n
    return sessoes


def carrega_json(caminho, padrao):
    try:
        with open(caminho) as f:
            return json.load(f)
    except (OSError, ValueError):
        return padrao


def codifica_pasta(caminho):
    """Mesmo nome que o Claude Code dá à pasta do projeto em ~/.claude/projects."""
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.expanduser(caminho))


def tem_servidor_local(pasta):
    """True se o .mcp.json ou o mcpServers do manifesto tem servidor stdio (com `command`)."""
    declarados = carrega_json(os.path.join(pasta, ".mcp.json"), {})
    servidores = [declarados.get("mcpServers", declarados)]
    servidores.append(carrega_json(os.path.join(pasta, ".claude-plugin", "plugin.json"), {}).get("mcpServers"))
    return any(isinstance(c, dict) and "command" in c
               for s in servidores if isinstance(s, dict) for c in s.values())


def plugins_instalados(instalados):
    """{id: (nome do manifesto, tem servidor local)} dos plugins instalados.
    None se o arquivo falta ou não é válido (sem base para sugerir)."""
    dados = carrega_json(instalados, None)
    if not isinstance(dados, dict) or not isinstance(dados.get("plugins"), dict):
        return None
    achados = {}
    for plugin, instalacoes in dados["plugins"].items():
        for inst in instalacoes:
            pasta = inst.get("installPath", "")
            manifesto = carrega_json(os.path.join(pasta, ".claude-plugin", "plugin.json"), {})
            nome, local = achados.get(plugin, (None, False))
            achados[plugin] = (nome or manifesto.get("name"), local or tem_servidor_local(pasta))
    return achados


def prefixo_servidor(plugin, instalados):
    """O servidor do plugin se chama plugin_<nome do manifesto>_<srv>; sem manifesto, usa o id."""
    nome = (instalados or {}).get(plugin, (None, False))[0]
    return "plugin_" + (nome or plugin.split("@")[0]) + "_"


def relatorio(sessoes):
    total = len(sessoes)
    por_srv = collections.defaultdict(lambda: {"sessoes": 0, "projetos": collections.Counter(), "quem": collections.Counter()})
    sessoes_por_proj = collections.Counter(p for p, _ in sessoes)
    for (proj, _), uso in sessoes.items():
        for srv, quem in uso.items():
            r = por_srv[srv]
            r["sessoes"] += 1
            r["projetos"][proj] += 1
            r["quem"].update(quem)
    print(f"Sessões na janela: {total}")
    for srv, r in sorted(por_srv.items(), key=lambda x: -x[1]["sessoes"]):
        print(f"\n{srv}: {r['sessoes']}/{total} sessões ({100 * r['sessoes'] // total}%)")
        for proj, n in r["projetos"].most_common():
            print(f"  {proj}: {n}/{sessoes_por_proj[proj]} sessões")
        print("  chamadas: " + ", ".join(f"{q}={n}" for q, n in r["quem"].most_common()))
    return total, por_srv, sessoes_por_proj


def sugestoes(total, por_srv, sessoes_por_proj, lista, plugins, instalados):
    print("\nSugestões")
    for item in lista:
        listados = {codifica_pasta(p) for p in item.get("projetos", [])}
        prefixo = prefixo_servidor(item.get("plugin", ""), instalados)
        for srv, r in por_srv.items():
            if not srv.startswith(prefixo):
                continue
            for proj, n in r["projetos"].items():
                if (n >= MIN_SESSOES_PROJETO and 100 * n >= MIN_PCT_PROJETO * sessoes_por_proj[proj]
                        and proj not in listados):
                    print(f"  Sugestão: adicionar {proj} em projetos do {item.get('nome', item['plugin'])} ({n}/{sessoes_por_proj[proj]} sessões)")
    if instalados is None:
        return
    for plugin, ligado in plugins.items():
        if not instalados.get(plugin, (None, False))[1]:
            continue
        prefixo = prefixo_servidor(plugin, instalados)
        usadas = max([r["sessoes"] for s, r in por_srv.items() if s.startswith(prefixo)], default=0)
        if ligado and total and 100 * usadas < MAX_PCT_DESLIGAR * total:
            print(f"  Sugestão: desligar {plugin} ({usadas}/{total} sessões)")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dias", type=int, default=30)
    ap.add_argument("--raiz", default=os.path.join(HOME, "projects"))
    ap.add_argument("--lista", default=os.path.join(HOME, "hooks/dados/mcp-sob-demanda.json"))
    ap.add_argument("--settings", default=os.path.join(HOME, "settings.json"))
    ap.add_argument("--instalados", default=os.path.join(HOME, "plugins/installed_plugins.json"))
    a = ap.parse_args()
    sessoes = coleta(a.raiz, a.dias)
    if not sessoes:
        print("Nenhuma sessão na janela.")
        return
    total, por_srv, por_proj = relatorio(sessoes)
    lista = carrega_json(a.lista, [])
    plugins = carrega_json(a.settings, {}).get("enabledPlugins", {})
    sugestoes(total, por_srv, por_proj, lista, plugins, plugins_instalados(a.instalados))


if __name__ == "__main__":
    main()
