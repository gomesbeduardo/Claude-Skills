#!/usr/bin/env python3
"""Mede o gasto de tokens do time de agentes num período, a partir dos registros do Claude Code
(~/.claude/projects/*/*.jsonl e */subagents/*.jsonl), e compara com a linha de base.

Uso:
  medir.py                          # últimos 7 dias completos, compara com base.json
  medir.py --desde 2026-10-13 --ate 2026-10-20
  medir.py --projeto dash-excel     # só projetos cujo nome de pasta contém o texto
  medir.py --salvar-base            # grava o resultado como nova linha de base
  medir.py --saida relatorio.md     # grava o relatório em arquivo (além de imprimir)

Peso "equivalente de entrada" (para comparar, não é preço): entrada 1, escrita de cache 1,25,
leitura de cache 0,1, saída 5. O advisor (Fable) não aparece nos registros: conta só as chamadas.
"""
import argparse, collections, datetime as dt, glob, json, os, statistics, sys

RAIZ = os.path.expanduser("~/.claude/projects")
AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(AQUI, "base.json")
TETO = 300_000
TETO_BASE = 350_000  # teto vigente quando base.json foi medida
# Agente renomeado (29/10): os registros antigos contam sob o nome novo.
NOME_NOVO = {"reviewer-opus": "code-reviewer", "mapper": "explorer"}  # mapper (18/12): segue na linha de base do explorer


def peso(t):
    return t["in"] + 1.25 * t["cw"] + 0.1 * t["cr"] + 5 * t["out"]


def ler(caminho, desde, ate):
    """Devolve (usos por id de mensagem, blocos tool_use) dentro do período."""
    usos, ferramentas = {}, []
    with open(caminho, errors="ignore") as f:
        for linha in f:
            try:
                d = json.loads(linha)
            except ValueError:
                continue
            ts = d.get("timestamp") or ""
            if not (desde <= ts[:10] < ate):
                continue
            m = d.get("message")
            if not isinstance(m, dict):
                continue
            if d.get("type") == "assistant" and m.get("usage"):
                usos[m.get("id") or d.get("uuid")] = m["usage"]
            c = m.get("content")
            if isinstance(c, list):
                ferramentas += [b for b in c if isinstance(b, dict) and b.get("type") in ("tool_use", "server_tool_use")]
    return list(usos.values()), ferramentas


def soma(usos):
    t = collections.Counter()
    for u in usos:
        t["in"] += u.get("input_tokens", 0)
        t["cw"] += u.get("cache_creation_input_tokens", 0)
        t["cr"] += u.get("cache_read_input_tokens", 0)
        t["out"] += u.get("output_tokens", 0)
        t["calls"] += 1
    return t


def ctx(u):
    return u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)


def pct(xs, p):
    return sorted(xs)[min(len(xs) - 1, int(len(xs) * p))] if xs else 0


def medir(desde, ate, projeto):
    pastas = [p for p in glob.glob(RAIZ + "/*") if os.path.isdir(p) and (not projeto or projeto in os.path.basename(p))]
    grupos = collections.defaultdict(collections.Counter)
    n_agentes = collections.Counter()
    ctx_principal, chamadas_ferr = [], collections.Counter()
    workers = []
    for pasta in pastas:
        for arq in glob.glob(pasta + "/*.jsonl"):
            usos, ferr = ler(arq, desde, ate)
            grupos["sessão principal"] += soma(usos)
            ctx_principal += [ctx(u) for u in usos]
            for b in ferr:
                nome = b.get("name")
                if nome == "Agent":
                    tipo = str((b.get("input") or {}).get("subagent_type", "general-purpose"))
                    chamadas_ferr["Agent:" + NOME_NOVO.get(tipo, tipo)] += 1
                elif nome in ("SendMessage", "advisor"):
                    chamadas_ferr[nome] += 1
        for meta in glob.glob(pasta + "/*/subagents/*.meta.json"):
            arq = meta[: -len(".meta.json")] + ".jsonl"
            if not os.path.exists(arq):
                continue
            tipo = json.load(open(meta)).get("agentType", "?")
            tipo = NOME_NOVO.get(tipo, tipo)
            usos, ferr = ler(arq, desde, ate)
            if not usos:
                continue
            grupos[tipo] += soma(usos)
            n_agentes[tipo] += 1
            if tipo == "worker":
                leu_prd = any(
                    "PRD-" in str((b.get("input") or {}).get("file_path", "")) or "plan-" in str((b.get("input") or {}).get("file_path", ""))
                    or "PRD-" in str((b.get("input") or {}).get("command", "")) or "plan-" in str((b.get("input") or {}).get("command", ""))
                    for b in ferr)
                cs = [ctx(u) for u in usos]
                workers.append({"chamadas": len(usos), "ctx_ini": cs[0], "ctx_max": max(cs), "leu_prd": leu_prd})
    total = sum(peso(t) for t in grupos.values()) or 1
    r = {
        "periodo": [desde, ate], "projeto": projeto or "todos",
        "total_M": round(total / 1e6, 1),
        "grupos": {k: {"n": n_agentes.get(k, 0), "chamadas": t["calls"], "M": round(peso(t) / 1e6, 2), "pct": round(100 * peso(t) / total, 1)}
                   for k, t in sorted(grupos.items(), key=lambda kv: -peso(kv[1]))},
        "principal": {
            "chamadas": len(ctx_principal),
            "ctx_medio_k": round(statistics.mean(ctx_principal) / 1e3) if ctx_principal else 0,
            "ctx_p90_k": round(pct(ctx_principal, 0.9) / 1e3),
            "ctx_max_k": round(max(ctx_principal, default=0) / 1e3),
            "pct_acima_teto": round(100 * sum(c > TETO for c in ctx_principal) / len(ctx_principal), 1) if ctx_principal else 0,
        },
        "chamadas": dict(chamadas_ferr.most_common()),
        "workers": {
            "n": len(workers),
            "chamadas_mediana": statistics.median([w["chamadas"] for w in workers]) if workers else 0,
            "chamadas_p90": pct([w["chamadas"] for w in workers], 0.9),
            "chamadas_max": max([w["chamadas"] for w in workers], default=0),
            "acima_40": sum(w["chamadas"] > 40 for w in workers),
            "ctx_final_p90_k": round(pct([w["ctx_max"] for w in workers], 0.9) / 1e3),
            "leram_prd_plano": sum(w["leu_prd"] for w in workers),
        },
    }
    return r


def relatorio(r, base):
    def cmp(v, b):
        if b in (None, 0):
            return f"{v}"
        d = 100 * (v - b) / b
        return f"{v} (base {b}, {d:+.0f}%)"

    B = base or {}
    bp, bw, bc = B.get("principal", {}), B.get("workers", {}), B.get("chamadas", {})
    L = [f"# Medição de tokens — {r['periodo'][0]} a {r['periodo'][1]} (exclusive), projeto: {r['projeto']}", ""]
    if base:
        L.append(f"Linha de base: {B['periodo'][0]} a {B['periodo'][1]}, projeto {B['projeto']}. Peso em milhões de tokens equivalentes de entrada.")
    L += ["", f"**Total:** {cmp(r['total_M'], B.get('total_M'))} M", "", "## Sessão principal (o maior gasto)", "",
          f"- Chamadas: {cmp(r['principal']['chamadas'], bp.get('chamadas'))}",
          f"- Contexto médio por chamada: {cmp(r['principal']['ctx_medio_k'], bp.get('ctx_medio_k'))} mil (meta: bem abaixo da base)",
          f"- Contexto p90 / máximo: {r['principal']['ctx_p90_k']} / {r['principal']['ctx_max_k']} mil",
          f"- Chamadas acima do teto de 300 mil: {cmp(r['principal']['pct_acima_teto'], bp.get('pct_acima_teto'))}% (base medida com teto de {TETO_BASE // 1000} mil; meta: perto de 0)",
          "", "## Cortes de 19/10", "",
          f"- `advisor` (Fable) chamado: {cmp(r['chamadas'].get('advisor', 0), bc.get('advisor'))} vezes (meta: uma por entrega, antes do primeiro worker; zero no spec-writer e no code-reviewer)",
          f"- `SendMessage`: {cmp(r['chamadas'].get('SendMessage', 0), bc.get('SendMessage'))} (meta: só dúvida de subagente e pedido de parada)",
          f"- Workers: {cmp(r['workers']['n'], bw.get('n'))}; chamadas mediana/p90/máx {r['workers']['chamadas_mediana']}/{r['workers']['chamadas_p90']}/{r['workers']['chamadas_max']}; acima de 40: {cmp(r['workers']['acima_40'], bw.get('acima_40'))}",
          f"- Workers que leram PRD ou plano: {cmp(r['workers']['leram_prd_plano'], bw.get('leram_prd_plano'))} (meta: 0)",
          f"- Contexto final do worker, p90: {cmp(r['workers']['ctx_final_p90_k'], bw.get('ctx_final_p90_k'))} mil",
          "", "## Por agente", "", "| Quem | Agentes | Chamadas | Peso (M) | % | Base % |", "|---|---|---|---|---|---|"]
    bg = B.get("grupos", {})
    for k, g in r["grupos"].items():
        L.append(f"| {k} | {g['n'] or ''} | {g['chamadas']} | {g['M']} | {g['pct']} | {bg.get(k, {}).get('pct', '')} |")
    L += ["", "## Chamadas de agente na sessão principal", ""]
    L += [f"- {k}: {cmp(v, bc.get(k))}" for k, v in r["chamadas"].items()]
    return "\n".join(L) + "\n"


def main():
    hoje = dt.date.today()
    ap = argparse.ArgumentParser()
    ap.add_argument("--desde", default=str(hoje - dt.timedelta(days=7)))
    ap.add_argument("--ate", default=str(hoje))
    ap.add_argument("--projeto", default="")
    ap.add_argument("--salvar-base", action="store_true")
    ap.add_argument("--saida")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = medir(a.desde, a.ate, a.projeto)
    if a.salvar_base:
        json.dump(r, open(BASE, "w"), ensure_ascii=False, indent=1)
    base = json.load(open(BASE)) if os.path.exists(BASE) and not a.salvar_base else None
    texto = json.dumps(r, ensure_ascii=False, indent=1) if a.json else relatorio(r, base)
    if a.saida:
        os.makedirs(os.path.dirname(os.path.abspath(a.saida)), exist_ok=True)
        open(a.saida, "w").write(texto)
    sys.stdout.write(texto)


if __name__ == "__main__":
    main()
