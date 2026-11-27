import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "explorer-haiku.py"


def run(stdin_text):
    p = subprocess.run(
        [sys.executable, "-I", str(HOOK)],
        input=stdin_text, capture_output=True, text=True, timeout=20,
    )
    return p.returncode, p.stdout


def payload(prompt, subagent="explorer-haiku", tool="Agent"):
    return json.dumps({
        "tool_name": tool,
        "tool_input": {"subagent_type": subagent, "prompt": prompt},
    })


class ExplorerHaikuTest(unittest.TestCase):
    def assert_allow(self, stdin_text):
        code, out = run(stdin_text)
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def assert_deny(self, stdin_text, trecho):
        code, out = run(stdin_text)
        self.assertEqual(code, 0)
        data = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(data["hookEventName"], "PreToolUse")
        self.assertEqual(data["permissionDecision"], "deny")
        self.assertIn(trecho, data["permissionDecisionReason"])

    def test_allow_backtick(self):
        self.assert_allow(payload("Onde fica a função `filtrarPorMes` e quem a chama? Repo: /home/x/proj"))

    def test_allow_auth_inside_path(self):
        self.assert_allow(payload("Liste os arquivos **/*.test.ts que importam src/auth.js"))

    def test_allow_quoted_text(self):
        self.assert_allow(payload('Em que linha aparece o texto "Total geral"?'))

    def test_allow_call_identifier(self):
        self.assert_allow(payload("Quem chama exigirPermissao()?"))

    def test_allow_task_variant(self):
        self.assert_allow(payload("Onde `useSession` é importado?", tool="Task"))

    def test_deny_no_target(self):
        self.assert_deny(payload("Procura onde fica a parte de pagamentos"), "não tem alvo concreto")

    def test_deny_understanding(self):
        self.assert_deny(payload("Como funciona o `filtrarPorMes` e por que ele usa UTC?"), "Isso é do explorer")

    def test_deny_business_rule(self):
        self.assert_deny(payload("Mapeie a regra de negócio de comissão em src/comissao/"), "Isso é do explorer")

    def test_deny_auth_outside_anchor(self):
        self.assert_deny(payload("Where is the auth middleware configured? check `app.ts`"), "Isso é do explorer")

    def test_deny_too_long(self):
        self.assert_deny(payload("Procure `foo` " + "a" * 2100), "longo demais")

    def test_pass_other_subagent(self):
        self.assert_allow(payload("Como funciona o fluxo de login?", subagent="explorer"))

    def test_pass_other_tool(self):
        self.assert_allow(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}))

    def test_pass_invalid_json(self):
        self.assert_allow("not json")

    def test_deny_no_target_e_ou(self):
        self.assert_deny(payload("Procura onde fica pagamentos e/ou cobrança"), "não tem alvo concreto")

    def test_deny_no_target_and_or(self):
        self.assert_deny(payload("Find the billing AND/OR invoice code"), "não tem alvo concreto")

    def test_allow_e_ou_between_anchors(self):
        self.assert_allow(payload("Onde fica `filtrarPorMes` e/ou `filtrarPorAno`?"))

    def test_cli_example_denies(self):
        self.assert_deny(payload("procura pagamentos"), "não tem alvo concreto")


if __name__ == "__main__":
    unittest.main()
