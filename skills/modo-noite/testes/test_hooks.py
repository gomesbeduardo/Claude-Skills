"""Testes dos hooks da noite (compactacao, retoma, saida) e dos dois hooks globais ajustados."""
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path("/home/gomes/.claude/skills/modo-noite")
HOOKS = SKILL / "hooks"
GLOBAL = Path("/home/gomes/.claude/hooks")

# sha256 da saída do dia, capturada ANTES da edição (baseline vermelho/verde).
# DIA_TDA_DEV e DIA_TDA_DEV_BIG atualizados em 26/11 (spec 003, C15): o dono mudou o texto do hook
# global time-de-agentes.sh depois de 18/11 (commit 99521d7, entre outros).
# Os quatro atualizados em 04/12: teto de 350 para 300 mil e handoff no arquivo de estado do
# projeto, sem a skill claude-mem:handoff (hooks/testes/test_handoff.py).
DIA_TDA_DEV = "0d770e1f7d63a8e02500311d40859084b83b63ea430c342b4950f4ae218dab1d"
DIA_TDA_DEV_BIG = "2573e663a4c4b976f8c2a577c7641ad3a3c92698fd00a656bb7773e08fad57be"
DIA_TDA_NAODEV_BIG = "cbdcb5e576d2b92bb1085da8924497e8115b3e1ef2d4e530b31e115df8db903a"
DIA_AUTO_HANDOFF = "2c6c56ede0781251eec9649b32623ce7d5b2905bd8e70c55b724b175ccedf111"


def rodar_py(nome, entrada, env_extra=None, noite=True):
    env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/")}
    if noite:
        env["CLAUDE_NOITE"] = "1"
    env.update(env_extra or {})
    return subprocess.run(
        ["python3", "-I", str(HOOKS / nome)],
        input=entrada if isinstance(entrada, str) else json.dumps(entrada),
        capture_output=True, text=True, env=env, timeout=20,
    )


def rodar_sh(nome, entrada, env_extra=None):
    env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/")}
    env.update(env_extra or {})
    return subprocess.run(
        ["sh", str(GLOBAL / nome)],
        input=json.dumps(entrada), capture_output=True, text=True, env=env, timeout=20,
    )


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.noite = self.tmp / ".noite"
        self.noite.mkdir()
        self.handoff = self.noite / "handoff-11.md"
        self.env = {
            "NOITE_DIR": str(self.noite),
            "NOITE_HANDOFF": str(self.handoff),
            "NOITE_MD": str(self.tmp / "noite.md"),
            "NOITE_ISSUE": "11",
        }


class TestCompactacao(Base):
    def contador(self, sid="s1"):
        p = self.noite / "compactacoes" / sid
        return int(p.read_text()) if p.exists() else None

    def test_C4_contador_0_1_2_e_terceira_bloqueada(self):
        ent = {"session_id": "s1", "hook_event_name": "PreCompact", "trigger": "auto"}
        r1 = rodar_py("compactacao.py", ent, self.env)
        self.assertEqual((r1.returncode, self.contador()), (0, 1))
        self.assertEqual(r1.stdout, "")  # stdout de PreCompact vira instrução do resumo
        r2 = rodar_py("compactacao.py", ent, self.env)
        self.assertEqual((r2.returncode, self.contador()), (0, 2))
        r3 = rodar_py("compactacao.py", ent, self.env)
        self.assertEqual(r3.returncode, 2)
        self.assertIn("3ª compactação bloqueada", r3.stderr)
        self.assertIn(str(self.handoff), r3.stderr)
        self.assertIn("NOITE_STATUS: continuar", r3.stderr)
        self.assertEqual(self.contador(), 2)

    def test_sessoes_independentes(self):
        rodar_py("compactacao.py", {"session_id": "a"}, self.env)
        rodar_py("compactacao.py", {"session_id": "a"}, self.env)
        r = rodar_py("compactacao.py", {"session_id": "b"}, self.env)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.contador("b"), 1)

    def test_inerte_sem_claude_noite(self):
        r = rodar_py("compactacao.py", {"session_id": "s1"}, self.env, noite=False)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        self.assertIsNone(self.contador())

    def test_sessao_revisao_inerte_mesmo_na_terceira(self):
        env = dict(self.env, NOITE_SESSAO="revisao")
        for _ in range(4):
            r = rodar_py("compactacao.py", {"session_id": "s1"}, env)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        self.assertIsNone(self.contador())

    def test_outras_sessoes_mantem_contagem(self):
        for v in ("executar", "publicar"):
            r = rodar_py("compactacao.py", {"session_id": "k" + v}, dict(self.env, NOITE_SESSAO=v))
            self.assertEqual(r.returncode, 0)
            self.assertEqual(self.contador("k" + v), 1)

    def test_inerte_sem_noite_dir(self):
        r = rodar_py("compactacao.py", {"session_id": "s1"}, {})
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_entrada_invalida_nao_quebra(self):
        for ent in ("", "isso nao e json", "[]", '{"session_id": 5}'):
            r = rodar_py("compactacao.py", ent, self.env)
            self.assertEqual(r.returncode, 0, ent)

    def test_contador_corrompido_vira_zero(self):
        d = self.noite / "compactacoes"
        d.mkdir()
        (d / "s1").write_text("lixo")
        r = rodar_py("compactacao.py", {"session_id": "s1"}, self.env)
        self.assertEqual((r.returncode, self.contador()), (0, 1))


class TestRetoma(Base):
    ENT = {"session_id": "s1", "hook_event_name": "SessionStart", "source": "compact"}

    def ctx(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        h = out["hookSpecificOutput"]
        self.assertEqual(h["hookEventName"], "SessionStart")
        return h["additionalContext"]

    def test_texto_base_sem_segunda_compactacao(self):
        c = self.ctx(rodar_py("retoma.py", self.ENT, self.env))
        for trecho in ("NIGHT MODE", "nobody is watching", "#11", "modo-noite",
                       "executar", self.env["NOITE_HANDOFF"], self.env["NOITE_MD"],
                       "logs/", "tail -20", "NOITE_STATUS"):
            self.assertIn(trecho, c)
        self.assertNotIn("2nd compaction", c)

    def test_primeira_compactacao_sem_instrucao_de_handoff(self):
        d = self.noite / "compactacoes"
        d.mkdir()
        (d / "s1").write_text("1")
        c = self.ctx(rodar_py("retoma.py", self.ENT, self.env))
        self.assertNotIn("2nd compaction", c)

    def test_segunda_compactacao_acrescenta_instrucao(self):
        d = self.noite / "compactacoes"
        d.mkdir()
        (d / "s1").write_text("2")
        c = self.ctx(rodar_py("retoma.py", self.ENT, self.env))
        self.assertIn("This is the 2nd compaction: stop new work now", c)
        self.assertIn(f"write the handoff to {self.handoff}", c)
        self.assertIn("NOITE_STATUS: continuar", c)

    def test_sessao_revisao_inerte_mesmo_com_contador_2(self):
        d = self.noite / "compactacoes"
        d.mkdir()
        (d / "s1").write_text("2")
        r = rodar_py("retoma.py", self.ENT, dict(self.env, NOITE_SESSAO="revisao"))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_outras_sessoes_mantem_texto(self):
        for v in ("executar", "publicar"):
            c = self.ctx(rodar_py("retoma.py", self.ENT, dict(self.env, NOITE_SESSAO=v)))
            self.assertIn("NIGHT MODE", c)

    def test_inerte_sem_claude_noite(self):
        r = rodar_py("retoma.py", self.ENT, self.env, noite=False)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_inerte_sem_noite_dir(self):
        r = rodar_py("retoma.py", self.ENT, {})
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_entrada_invalida_nao_quebra(self):
        r = rodar_py("retoma.py", "lixo", self.env)
        self.assertEqual(r.returncode, 0)


class TestSaida(Base):
    def ent(self, msg, sid="s1"):
        return {"session_id": sid, "hook_event_name": "Stop", "last_assistant_message": msg}

    def saidas(self, sid="s1"):
        p = self.noite / "saidas" / sid
        return int(p.read_text()) if p.exists() else 0

    def test_sem_status_bloqueia_ate_3_vezes_depois_libera(self):
        for i in range(1, 4):
            r = rodar_py("saida.py", self.ent("terminei"), self.env)
            self.assertEqual(r.returncode, 0)
            out = json.loads(r.stdout)
            self.assertEqual(out["decision"], "block")
            self.assertIn("NOITE_STATUS:", out["reason"])
            self.assertIn("pronto | continuar | bloqueada", out["reason"])
            self.assertEqual(self.saidas(), i)
        r = rodar_py("saida.py", self.ent("terminei"), self.env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_pronto_libera(self):
        msg = "feito\nNOITE_STATUS: pronto\nNOITE_RESUMO: ok"
        r = rodar_py("saida.py", self.ent(msg), self.env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_bloqueada_libera(self):
        r = rodar_py("saida.py", self.ent("x\nNOITE_STATUS: bloqueada"), self.env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_continuar_sem_handoff_bloqueia(self):
        r = rodar_py("saida.py", self.ent("x\nNOITE_STATUS: continuar"), self.env)
        out = json.loads(r.stdout)
        self.assertEqual(out["decision"], "block")
        self.assertIn(str(self.handoff), out["reason"])

    def test_continuar_com_handoff_vazio_bloqueia_ate_3_vezes_depois_libera(self):
        self.handoff.write_text("  \n")
        for i in range(1, 4):
            r = rodar_py("saida.py", self.ent("x\nNOITE_STATUS: continuar"), self.env)
            self.assertEqual(json.loads(r.stdout)["decision"], "block")
            self.assertEqual(self.saidas(), i)
        r = rodar_py("saida.py", self.ent("x\nNOITE_STATUS: continuar"), self.env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_contador_compartilhado_entre_as_duas_causas(self):
        rodar_py("saida.py", self.ent("sem status"), self.env)
        rodar_py("saida.py", self.ent("sem status"), self.env)
        r = rodar_py("saida.py", self.ent("x\nNOITE_STATUS: continuar"), self.env)
        self.assertEqual(json.loads(r.stdout)["decision"], "block")
        self.assertEqual(self.saidas(), 3)
        r = rodar_py("saida.py", self.ent("x\nNOITE_STATUS: continuar"), self.env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_continuar_com_handoff_libera(self):
        self.handoff.write_text("estado: ...")
        r = rodar_py("saida.py", self.ent("x\nNOITE_STATUS: continuar"), self.env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_status_fora_do_formato_nao_vale(self):
        for msg in ("NOITE_STATUS: talvez", "  NOITE_STATUS: pronto", "texto NOITE_STATUS: pronto"):
            r = rodar_py("saida.py", self.ent(msg, sid="z" + str(abs(hash(msg)))), self.env)
            self.assertEqual(json.loads(r.stdout)["decision"], "block", msg)

    def test_inerte_sem_claude_noite(self):
        r = rodar_py("saida.py", self.ent("terminei"), self.env, noite=False)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_sessao_revisao_inerte(self):
        r = rodar_py("saida.py", self.ent("revisão sem status"), dict(self.env, NOITE_SESSAO="revisao"))
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertEqual(self.saidas(), 0)

    def test_outras_sessoes_mantem_comportamento(self):
        for v in ("executar", "publicar", "outra"):
            r = rodar_py("saida.py", self.ent("sem status", sid="q" + v),
                         dict(self.env, NOITE_SESSAO=v))
            self.assertEqual(json.loads(r.stdout)["decision"], "block", v)

    def test_inerte_sem_noite_dir(self):
        r = rodar_py("saida.py", self.ent("terminei"), {})
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_entrada_invalida_nao_quebra(self):
        for ent in ("", "lixo", "[]", '{"last_assistant_message": null}'):
            r = rodar_py("saida.py", ent, self.env)
            self.assertEqual(r.returncode, 0, ent)


class TestSettings(unittest.TestCase):
    def test_json_valido_e_esquema(self):
        cfg = json.loads((SKILL / "noite-settings.json").read_text())
        self.assertIs(cfg["permissions"]["denyInsteadOfPrompting"], True)
        h = cfg["hooks"]
        esperado = {"PreToolUse": ("leitura.py", "Read"),  # spec 003 R-10
                    "PreCompact": ("compactacao.py", None),
                    "SessionStart": ("retoma.py", "compact"),
                    "Stop": ("saida.py", None)}
        self.assertEqual(set(h), set(esperado))
        for evento, (arq, matcher) in esperado.items():
            grupos = h[evento]
            self.assertEqual(len(grupos), 1)
            self.assertEqual(grupos[0].get("matcher"), matcher)
            hk = grupos[0]["hooks"][0]
            self.assertEqual(hk["type"], "command")
            self.assertEqual(hk["command"], f"python3 -I {HOOKS}/{arq}")
            self.assertEqual(hk["timeout"], 10)
            self.assertTrue((HOOKS / arq).is_file())


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


class TestHooksGlobais(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.tr = self.tmp / "tr.jsonl"
        self.tr.write_text(json.dumps({"type": "assistant", "message": {"usage": {
            "input_tokens": 100, "cache_creation_input_tokens": 200,
            "cache_read_input_tokens": 400000}}}) + "\n")
        self.n = 0

    def cache(self):
        self.n += 1
        return {"XDG_CACHE_HOME": str(self.tmp / f"c{self.n}")}

    # --- dia: saída idêntica à de antes da edição ---
    def test_dia_time_de_agentes_inalterado(self):
        r = rodar_sh("time-de-agentes.sh", {"prompt": "implementar a feature", "session_id": "s1"}, self.cache())
        self.assertEqual(sha(r.stdout), DIA_TDA_DEV)
        r = rodar_sh("time-de-agentes.sh", {"prompt": "implementar a feature", "session_id": "s1",
                                            "transcript_path": str(self.tr)}, self.cache())
        self.assertEqual(sha(r.stdout), DIA_TDA_DEV_BIG)
        r = rodar_sh("time-de-agentes.sh", {"prompt": "oi", "session_id": "s1",
                                            "transcript_path": str(self.tr)}, self.cache())
        self.assertEqual(sha(r.stdout), DIA_TDA_NAODEV_BIG)

    def test_dia_auto_handoff_inalterado(self):
        r = rodar_sh("auto-handoff.sh", {"session_id": "s1", "transcript_path": str(self.tr)}, self.cache())
        self.assertEqual(sha(r.stdout), DIA_AUTO_HANDOFF)

    def test_claude_noite_diferente_de_1_e_dia(self):
        env = dict(self.cache(), CLAUDE_NOITE="0")
        r = rodar_sh("time-de-agentes.sh", {"prompt": "implementar a feature", "session_id": "s1"}, env)
        self.assertEqual(sha(r.stdout), DIA_TDA_DEV)

    # --- noite ---
    def test_noite_auto_handoff_silencioso(self):
        env = dict(self.cache(), CLAUDE_NOITE="1")
        r = rodar_sh("auto-handoff.sh", {"session_id": "s1", "transcript_path": str(self.tr)}, env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))
        self.assertFalse((Path(env["XDG_CACHE_HOME"]) / "claude-lembrete" / "handoff-s1").exists())

    def test_noite_time_de_agentes_sem_350k_e_com_lembrete_noturno(self):
        env = dict(self.cache(), CLAUDE_NOITE="1", NOITE_MD="/x/docs/noite.md")
        r = rodar_sh("time-de-agentes.sh", {"prompt": "implementar a feature", "session_id": "s1",
                                            "transcript_path": str(self.tr)}, env)
        out = json.loads(r.stdout)
        c = out["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        self.assertNotIn("systemMessage", out)
        self.assertNotIn("350k", c)
        self.assertNotIn("/clear", c)
        self.assertIn("NIGHT MODE (skill modo-noite): nobody is watching", c)
        self.assertIn("AskUserQuestion", c)
        self.assertIn("/x/docs/noite.md", c)
        self.assertIn("NOITE_STATUS", c)
        self.assertNotIn("Dev request", c)

    def test_noite_lembrete_em_todo_prompt_mesmo_sem_cara_de_dev(self):
        env = dict(self.cache(), CLAUDE_NOITE="1")
        for prompt in ("oi", "/modo-noite executar #11"):
            r = rodar_sh("time-de-agentes.sh", {"prompt": prompt, "session_id": "s1",
                                                "transcript_path": str(self.tr)}, env)
            out = json.loads(r.stdout)
            c = out["hookSpecificOutput"]["additionalContext"]
            self.assertIn("NIGHT MODE (skill modo-noite)", c)
            self.assertNotIn("350k", c)
            self.assertNotIn("systemMessage", out)


if __name__ == "__main__":
    unittest.main()
