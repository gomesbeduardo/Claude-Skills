"""Spec 003, fatia B: R-07, R-08, R-09 e R-11 (criterios C8, C9, C10, C11 e C14)."""
import json
import os
import re
import subprocess
import sys
import time
import unittest

from ambiente import Ambiente, NOITE_PY, SKILL, md_com, tarefa
from test_003_a import AUT, PUBLICAR, carregar_noite, rev
from test_noite import Base, EXEC, ok
from test_trem import branch_de, criar_branch
from test_ver import BaseVer, init, resultado, texto

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "fila-23-11.json")
DIA = 86400


def pendencias(md):
    sys.path.insert(0, SKILL)
    try:
        return carregar_noite().parse_pendencias(md)
    finally:
        sys.path.remove(SKILL)


def secao_para_voce(md):
    m = re.search(r"^## Para você\n(.*?)(?=^## )", md, re.S | re.M)
    return m.group(1) if m else None


class TestR07(Base):
    def _amb(self):
        a = Ambiente([tarefa(37, titulo="Adiantar parcelas"), tarefa(23, depende_de=[37]), tarefa(24)])
        a.escrever_md(md_com([(50, 37, "Adiantar parcelas", "")], noite_id="20261124-2300"))
        a.cenario({EXEC % 24: [ok(toca={"f24.txt": "x"})]})
        return a

    def test_003_c8_pendencia_trava_so_a_tarefa(self):
        self.a = a = self._amb()
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(len(a.registros("systemd-run")), 1)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([s["prompt"] for s in a.sessoes()], [EXEC % 24])
        self.assertEqual(a.tar(24)["status"], "feita")
        self.assertEqual(a.tar(37)["status"], "pendente")
        self.assertEqual(a.tar(23)["status"], "pendente")
        md = a.md()
        self.assertIn("#37 parada pela P50", md)
        self.assertIn("#23 parada pela P50", md)
        p50 = [p for p in pendencias(md) if p["n"] == 50]
        self.assertEqual([(p["issue"], p["resposta"]) for p in p50], [(37, "")])

    def test_003_c8_pendencia_nova_nao_reusa_o_numero_da_herdada(self):
        self.a = a = self._amb()
        a.cenario({EXEC % 24: [{"status": "bloqueada", "resumo": "travou", "toca": {"f24.txt": "x"}}]})
        self.assertEqual(a.rodar_py().returncode, 0)
        ns = sorted((p["n"], p["issue"]) for p in pendencias(a.md()))
        self.assertEqual(ns, [(50, 37), (51, 24)])

    def test_003_c8_resposta_da_herdada_libera_a_tarefa_na_noite_seguinte(self):
        self.a = a = self._amb()
        self.assertEqual(a.rodar_py().returncode, 0)
        md = a.md().replace("Resposta:\n", "Resposta: 2 casas\n", 1)
        a.escrever_md(md)
        a.cenario({EXEC % 37: [ok(toca={"f37.txt": "x"})], EXEC % 23: [ok(toca={"f23.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(37)["status"], "feita")
        self.assertEqual(a.tar(23)["status"], "feita")
        self.assertEqual(a.tar(37)["respostas"][0]["resposta"], "2 casas")


class TestR07Formato(Base):
    def test_003_c9_formato_ilegivel_recusa_a_noite_inteira(self):
        self.a = a = Ambiente([tarefa(37), tarefa(24)])
        a.escrever_md(md_com([(50, 37, "Adiantar parcelas", "")]).replace("### P50 · #37", "### P50 - #37"))
        antes = a.fotografia()
        r = a.rodar_launcher()
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("linha", r.stdout + r.stderr)
        self.assertEqual(antes, a.fotografia())
        self.assertEqual(a.registros("systemd-run"), [])
        r = a.rodar_py()
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(a.sessoes(), [])
        self.assertEqual(antes, a.fotografia())


class TestR08(Base):
    def test_003_c10_para_voce_no_topo_com_as_tres_listas(self):
        self.a = a = Ambiente([tarefa(22), tarefa(30), tarefa(37, titulo="Adiantar parcelas")], autorizacoes=AUT)
        a.escrever_md(md_com([(64, 37, "Adiantar parcelas", "")], noite_id="20261124-2300"))
        a.cenario({EXEC % 22: [ok(toca={"f22.txt": "x"})], rev(22): [{"texto": "revisado"}],
                   PUBLICAR % 22: [{"texto": "aberto", "pr": 50}],
                   EXEC % 30: [{"status": "bloqueada", "resumo": "travou", "toca": {"f30.txt": "x"}}]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        md = a.md()
        self.assertLess(md.index("## Para você"), md.index("## Resumo"))
        self.assertLess(md.index("## Resumo"), md.index("## Pendências"))
        self.assertEqual(md.splitlines()[0][:7], "# Noite")
        sec = secao_para_voce(md)
        self.assertIsNotNone(sec, md[:600])
        self.assertNotIn("Resposta", sec)
        itens = [l for l in sec.splitlines() if l.startswith("- ")]
        self.assertEqual(len([l for l in itens if "PR #50" in l and "#22" in l]), 1, sec)
        self.assertEqual(len([l for l in itens if l.startswith("- P65 · #30")]), 1, sec)
        self.assertEqual(len([l for l in itens if "#37 parada pela P64" in l]), 1, sec)
        # o parser de pendencias segue lendo so os blocos de pendencia
        self.assertEqual(sorted((p["n"], p["issue"]) for p in pendencias(md)), [(64, 37), (65, 30)])

    def test_003_c10_teto_de_sessoes_entra_nas_paradas(self):
        self.a = a = Ambiente([tarefa(25)], teto_noite_horas=0.003)
        a.cenario({EXEC % 25: [{"status": "continuar", "unico": True}]})
        a.rodar_py()
        sec = secao_para_voce(a.md())
        self.assertIn("- #25 parou no teto de 4 sessões nesta noite", sec)

    def test_003_c10_listas_vazias(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"f11.txt": "x"})]})
        a.rodar_py()
        sec = secao_para_voce(a.md())
        self.assertEqual(sec.count("- nenhum"), 3, sec)


def fila_23_11():
    d = json.load(open(FIXTURE))
    tarefas = d["tarefas"]
    por_issue = {t["issue"]: t for t in tarefas}
    for t in tarefas:
        t.update({"spec": "docs/specs/x.md", "verificar": "true", "respostas": []})
    for g in d["respostas_gerais"]:
        for n in g["tarefas"]:
            por_issue[n]["respostas"].append(
                {"pendencia": g["pendencia"], "pergunta": g["pergunta"], "resposta": g["resposta"]})
    extra = dict(d["base_fila"])
    for k in ("projeto", "repo"):
        extra.pop(k)
    extra.update({"noite_atual": None, "motivo_tetos": "fixture da fila real de 23/11", "teto_noite_horas": 0})
    aut = dict(d["autorizacoes"], merge_automatico=False)
    return tarefas, aut, extra, d


class TestR09(Base):
    def _amb(self):
        tarefas, aut, extra, d = fila_23_11()
        a = Ambiente(tarefas, autorizacoes=aut, **extra)
        # as tarefas feitas e mergeadas tem a branch dentro de origin/staging
        for t in tarefas:
            if t.get("mergeado"):
                criar_branch(a, t["branch"], arquivo="m%d.txt" % t["issue"])
                a.git("merge", "-q", "--no-ff", "-m", "merge " + t["branch"], t["branch"])
        a.git("push", "-q", "origin", "staging")
        return a, d

    def test_003_c11_fila_de_23_11_fica_enxuta(self):
        a, d = self._amb()
        self.a = a
        antes = os.path.getsize(a.fila_path)
        self.assertGreater(antes, 60 * 1024)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        fila = a.fila()
        # achado 4 da revisão: resposta com P<n> (pendência de noite) não sobe para `contexto`; fica nas tarefas
        noturnas = [g for g in d["respostas_gerais"] if re.fullmatch(r"P\d+", g["pendencia"])]
        gerais = [g for g in d["respostas_gerais"] if g not in noturnas]
        self.assertEqual(len(d["respostas_gerais"]), 17)
        self.assertEqual(len(noturnas), 1)
        esperado = {(g["pergunta"], g["resposta"]) for g in gerais}
        self.assertEqual({(c["pergunta"], c["resposta"]) for c in fila["contexto"]}, esperado)
        self.assertEqual(len(fila["contexto"]), 16)
        for t in fila["tarefas"]:
            fica = [{"pendencia": g["pendencia"], "pergunta": g["pergunta"], "resposta": g["resposta"]}
                    for g in noturnas if t["issue"] in g["tarefas"]]
            self.assertEqual(t["respostas"], fica, "tarefa #%d" % t["issue"])
        mergeadas = {t["issue"] for t in d["tarefas"] if t.get("mergeado")}
        self.assertEqual(len(mergeadas), 14)
        self.assertEqual({t["issue"] for t in fila["tarefas"]}, {t["issue"] for t in d["tarefas"]} - mergeadas)
        arq = json.load(open(os.path.join(a.repo, ".noite", "fila-arquivo.json")))
        self.assertEqual({t["issue"] for t in arq}, mergeadas)
        self.assertLess(os.path.getsize(a.fila_path), 60 * 1024)

    def test_003_c11_resposta_igual_so_em_uma_tarefa_fica_na_tarefa(self):
        resp = {"pendencia": "preparar", "pergunta": "q?", "resposta": "r"}
        outra = {"pendencia": "P2", "pergunta": "q2?", "resposta": "r2"}
        self.a = a = Ambiente([tarefa(11, respostas=[dict(resp), dict(outra)]), tarefa(12, respostas=[dict(resp)]),
                               tarefa(13)], teto_noite_horas=0)
        a.rodar_py()
        f = a.fila()
        self.assertEqual(f["contexto"], [resp])
        self.assertEqual(a.tar(11)["respostas"], [outra])
        self.assertEqual(a.tar(12)["respostas"], [])

    def test_003_c11_dependencia_arquivada_nao_quebra_validacao_nem_proxima(self):
        self.a = a = Ambiente([tarefa(30, depende_de=[11])])
        os.makedirs(os.path.join(a.repo, ".noite"))
        json.dump([tarefa(11, status="feita", branch=branch_de(11))],
                  open(os.path.join(a.repo, ".noite", "fila-arquivo.json"), "w"))
        issues = os.path.join(a.tmp, "issues.json")
        json.dump([{"number": 30, "state": "OPEN", "body": ""}], open(issues, "w"))
        a.cenario({EXEC % 30: [ok(toca={"f30.txt": "x"})]})
        r = a.rodar_launcher(FAKE_GH_ISSUES=issues)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = a.rodar_py(FAKE_GH_ISSUES=issues)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(a.tar(30)["status"], "feita")
        self.assertEqual(len(a.sessoes(EXEC % 30)), 1)

    def test_003_c11_validador_aceita_contexto(self):
        n = carregar_noite()
        f = {"projeto": "p", "base": "staging", "tarefas": [tarefa(11)],
             "contexto": [{"pergunta": "q", "resposta": "r"}]}
        self.assertEqual(n.validar_fila(f), [])
        f["contexto"] = [{"pergunta": "q"}]
        self.assertTrue(any("contexto" in e for e in n.validar_fila(f)))
        f["contexto"] = "texto"
        self.assertTrue(any("contexto" in e for e in n.validar_fila(f)))


PROTEGIDOS_ARQ = ["google-oauth.json", "outro.json", ".env", ".env.local", "noite-inicio.json",
                  "fila-arquivo.json", "anotacao.txt", "noite-fila.json.bak", "handoff-25.md.nota"]
PROTEGIDOS_DIR = ["pnpm-store", "cache", "xdg-cache"]


def envelhecer(caminho, dias, agora=None):
    t = (agora or time.time()) - dias * DIA
    os.utime(caminho, (t, t), follow_symlinks=False)


class TestR11(Base):
    def _noite(self, a):
        raiz = os.path.join(a.repo, ".noite")
        os.makedirs(raiz, exist_ok=True)
        for i in range(5):  # 0 = mais velha
            d = os.path.join(raiz, "noites", "2026110%d-2300" % (i + 1))
            os.makedirs(os.path.join(d, "logs"))
            open(os.path.join(d, "logs", "x.jsonl"), "w").write("x")
            envelhecer(d, 40 - i * 5)
        for nome in PROTEGIDOS_ARQ + ["handoff-11.md", "handoff-25.md", "handoff-99.md",
                                      "noite-20261101-0000.md", "noite-20261120-0000.md",
                                      "noite-fila-antes-velha.json", "noite-fila-antes-recente.json"]:
            p = os.path.join(raiz, nome)
            open(p, "w").write("x")
            envelhecer(p, 100)
        for nome in PROTEGIDOS_DIR:
            p = os.path.join(raiz, nome)
            os.makedirs(os.path.join(p, "sub"))
            open(os.path.join(p, "sub", "arq"), "w").write("x")
            envelhecer(p, 100)
        envelhecer(os.path.join(raiz, "noite-20261120-0000.md"), 5)
        envelhecer(os.path.join(raiz, "noite-20261101-0000.md"), 25)
        envelhecer(os.path.join(raiz, "noite-fila-antes-velha.json"), 20)
        envelhecer(os.path.join(raiz, "noite-fila-antes-recente.json"), 2)
        return raiz

    def _confere(self, raiz, noites_apagadas):
        presentes = set(os.listdir(raiz))
        for nome in PROTEGIDOS_ARQ + PROTEGIDOS_DIR + ["handoff-25.md", "noite-20261120-0000.md",
                                                        "noite-fila-antes-recente.json"]:
            self.assertIn(nome, presentes, "apagou o que nao podia: " + nome)
        for nome in ("handoff-11.md", "handoff-99.md", "noite-20261101-0000.md", "noite-fila-antes-velha.json"):
            self.assertNotIn(nome, presentes, "deveria ter apagado: " + nome)
        for nome in PROTEGIDOS_DIR:
            self.assertTrue(os.path.exists(os.path.join(raiz, nome, "sub", "arq")))
        antigas = sorted(os.listdir(os.path.join(raiz, "noites")))
        self.assertTrue(set(noites_apagadas).isdisjoint(antigas), antigas)

    def test_003_c14_limpeza_no_comeco_da_noite(self):
        self.a = a = Ambiente([tarefa(11, status="feita"), tarefa(25)], teto_noite_horas=0)
        raiz = self._noite(a)
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self._confere(raiz, ["20261101-2300", "20261102-2300"])
        noites = sorted(os.listdir(os.path.join(raiz, "noites")))
        self.assertEqual(noites[:3], ["20261103-2300", "20261104-2300", "20261105-2300"])
        self.assertEqual(len(noites), 4, noites)  # as 3 mais novas e a desta noite

    def test_003_c14_agora_injetavel_e_lista_fechada(self):
        self.a = a = Ambiente([tarefa(11, status="feita"), tarefa(25)])
        raiz = os.path.join(a.repo, ".noite")
        os.makedirs(raiz)
        agora = time.time() + 400 * DIA
        for nome in PROTEGIDOS_ARQ + ["lock", "noite-20261101-0000.md", "noite-fila-antes-x.json", "handoff-11.md",
                                      "handoff-25.md"]:
            open(os.path.join(raiz, nome), "w").write("x")
        for nome in PROTEGIDOS_DIR:
            os.makedirs(os.path.join(raiz, nome))
        n = carregar_noite().Noite(a.repo)
        n.noite_id = "20261201-2300"
        n.limpar_noite(agora)
        presentes = set(os.listdir(raiz))
        self.assertEqual(presentes, set(PROTEGIDOS_ARQ + PROTEGIDOS_DIR + ["lock", "handoff-25.md"]))

    def test_003_r11_sessao_recebe_noite_tmp_e_logs_vao_para_la(self):
        self.a = a = Ambiente([tarefa(11)])
        a.cenario({EXEC % 11: [ok(toca={"f11.txt": "x"})]})
        r = a.rodar_py()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        noite_id = re.search(r"noite-id:\s*(\S+)", a.md()).group(1)
        env = a.sessoes(EXEC % 11)[0]["env"]
        tmp = os.path.join(os.path.realpath(a.repo), ".noite", "noites", noite_id)
        self.assertEqual(env["NOITE_TMP"], tmp)
        self.assertEqual(env["NOITE_DIR"], os.path.join(os.path.realpath(a.repo), ".noite"))
        self.assertTrue(os.path.exists(os.path.join(tmp, "logs", "11-1.jsonl")))
        self.assertFalse(os.path.exists(os.path.join(a.repo, ".noite", "logs")))


class TestVerNovoLugar(BaseVer):
    def test_003_r11_ver_acha_o_log_em_noites(self):
        a = self.novo()
        os.rmdir(os.path.join(a.repo, ".noite", "logs"))
        d = os.path.join(a.repo, ".noite", "noites", "20261125-2300", "logs")
        os.makedirs(d)
        with open(os.path.join(d, "11-1.jsonl"), "w") as f:
            f.write(init() + texto("no lugar novo") + resultado())
        r = self.ver(a)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("no lugar novo", r.stdout)
        self.assertIn("executar #11", r.stdout)

    def test_003_r11_ver_ainda_le_o_lugar_antigo(self):
        a = self.novo()
        self.log(a, "11-1.jsonl", init() + texto("no lugar antigo") + resultado())
        self.assertIn("no lugar antigo", self.ver(a).stdout)


if __name__ == "__main__":
    unittest.main()
