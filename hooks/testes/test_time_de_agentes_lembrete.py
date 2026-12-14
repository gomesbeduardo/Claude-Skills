import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
HOOK = ROOT / "hooks" / "time-de-agentes.sh"
MEDIR = ROOT / "skills" / "medir-tokens" / "medir.py"

LINHA = ("Pedido de desenvolvimento: siga a skill `time-de-agentes` (carregue se não estiver "
         "no contexto) e, antes de abrir PR/MR, a `review-pr`.")
NOITE = ("NIGHT MODE (skill modo-noite): nobody is watching this session. Never use "
         "AskUserQuestion or wait for the user; write every decision you need as a pendência in "
         "docs/noite.md as the skill says, then continue with what does not depend on it. Code "
         "only through the worker subagent (TDD). Business rules are never presumed. End the "
         "session with the NOITE_STATUS block.")
AVISO_300K = ("SESSION CONTEXT 400k > 300k ceiling (skill time-de-agentes § Sessões): finish "
              "only the current step, write the handoff, and ask the user for /clear before "
              "starting anything new. ")
DEV = "implementa a feature de login"


def run(prompt, noite=False, transcript=None):
    with tempfile.TemporaryDirectory() as home:
        env = {"PATH": os.environ["PATH"], "HOME": home}
        if noite:
            env["CLAUDE_NOITE"] = "1"
        data = {"prompt": prompt, "session_id": "s1"}
        if transcript:
            data["transcript_path"] = transcript
        p = subprocess.run(["sh", str(HOOK)], input=json.dumps(data), capture_output=True,
                           text=True, env=env, timeout=20)
    return p.returncode, p.stdout


def contexto(out):
    return json.loads(out)["hookSpecificOutput"]["additionalContext"]


class LembreteTest(unittest.TestCase):
    def test_lembrete_dev_e_uma_linha_curta(self):
        code, out = run(DEV)
        self.assertEqual(code, 0)
        ctx = contexto(out)
        self.assertIn("time-de-agentes", ctx)
        self.assertEqual(ctx, LINHA)
        self.assertLessEqual(len(ctx.encode()), 300)

    def test_lembrete_dev_pedidos_seguintes_tambem(self):
        with tempfile.TemporaryDirectory() as home:
            env = {"PATH": os.environ["PATH"], "HOME": home}
            outs = [subprocess.run(["sh", str(HOOK)], input=json.dumps({"prompt": DEV, "session_id": "s2"}),
                                   capture_output=True, text=True, env=env).stdout for _ in range(3)]
        for o in outs:
            self.assertEqual(contexto(o), LINHA)

    def test_aviso_modo_noite_identico(self):
        _, out = run("qualquer coisa", noite=True)
        self.assertEqual(contexto(out), NOITE)

    def test_aviso_300k_identico(self):
        with tempfile.TemporaryDirectory() as d:
            t = Path(d) / "t.jsonl"
            t.write_text(json.dumps({"type": "assistant", "message": {"usage": {
                "input_tokens": 1, "cache_creation_input_tokens": 0,
                "cache_read_input_tokens": 399999}}}) + "\n")
            _, out = run(DEV, transcript=str(t))
        self.assertEqual(contexto(out), AVISO_300K + LINHA)
        self.assertIn("teto 300 mil", json.loads(out)["systemMessage"])

    def test_prompt_que_nao_e_dev_passa_sem_saida(self):
        code, out = run("bom dia, tudo bem?")
        self.assertEqual((code, out), (0, ""))


class MedirTest(unittest.TestCase):
    def test_teto_300k(self):
        # importar medir.py so define constantes e funcoes (main sob __main__)
        spec = importlib.util.spec_from_file_location("medir", MEDIR)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.TETO, 300_000)
        self.assertNotIn("350 mil", MEDIR.read_text())

    def test_relatorio_rotula_base_com_teto_350k(self):
        spec = importlib.util.spec_from_file_location("medir", MEDIR)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        r = {"periodo": ("a", "b"), "projeto": "p", "total_M": 1,
             "principal": {"chamadas": 1, "ctx_medio_k": 1, "ctx_p90_k": 1, "ctx_max_k": 1, "pct_acima_teto": 5},
             "chamadas": {},
             "workers": {"n": 0, "chamadas_mediana": 0, "chamadas_p90": 0, "chamadas_max": 0,
                         "acima_40": 0, "leram_prd_plano": 0, "ctx_final_p90_k": 0},
             "grupos": {}}
        base = {"periodo": ("a", "b"), "projeto": "p", "principal": {"pct_acima_teto": 10}}
        linha = [l for l in mod.relatorio(r, base).splitlines() if "acima do teto" in l][0]
        self.assertIn("base medida com teto de 350 mil", linha)


if __name__ == "__main__":
    unittest.main()
