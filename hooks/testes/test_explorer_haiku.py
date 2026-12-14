import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "explorer-haiku.py"
DENY_MSG = "Pedido de explicação vai ao `explorer`"


def run(stdin_text):
    p = subprocess.run(
        [sys.executable, "-I", str(HOOK)],
        input=stdin_text, capture_output=True, text=True, timeout=20,
    )
    return p.returncode, p.stdout


def payload(prompt, subagent="Explore", tool="Agent"):
    return json.dumps({
        "tool_name": tool,
        "tool_input": {"subagent_type": subagent, "prompt": prompt},
    })


class ExploreWatchTest(unittest.TestCase):
    def assert_allow(self, stdin_text):
        code, out = run(stdin_text)
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def assert_deny(self, stdin_text):
        code, out = run(stdin_text)
        self.assertEqual(code, 0)
        data = json.loads(out)["hookSpecificOutput"]
        self.assertEqual(data["hookEventName"], "PreToolUse")
        self.assertEqual(data["permissionDecision"], "deny")
        self.assertIn(DENY_MSG, data["permissionDecisionReason"])

    def test_allow_where_is(self):
        self.assert_allow(payload("Onde fica a função `calcSla`?"))

    def test_allow_file_list(self):
        self.assert_allow(payload("Lista todos os arquivos que importam react-query no repo"))

    def test_deny_como_funciona(self):
        self.assert_deny(payload("Como funciona o upload da planilha?"))

    def test_deny_explain_flow(self):
        self.assert_deny(payload("Explain the auth flow between api and web"))

    def test_allow_author_workflow(self):
        self.assert_allow(payload("Find files that reference the author field in workflow configs"))

    def test_deny_regra_de_calculo(self):
        self.assert_deny(payload("Qual a regra de cálculo do SLA?"))

    def test_allow_explorer(self):
        self.assert_allow(payload("Como funciona o upload?", subagent="explorer"))

    def test_allow_old_explorer_haiku(self):
        self.assert_allow(payload("Como funciona o upload?", subagent="explorer-haiku"))

    def test_deny_why(self):
        self.assert_deny(payload("Why does the build fail on CI?"))

    def test_allow_identifier_in_backticks(self):
        self.assert_allow(payload("Acha quem chama `validaRegraFiscal` em src/"))

    def test_allow_flowchart(self):
        self.assert_allow(payload("Onde fica o flowchart do onboarding?"))

    def test_allow_rule_file_name(self):
        self.assert_allow(payload("Onde fica `regras.ts`? E o arquivo regra-sla.md?"))

    def test_deny_por_que_and_explique(self):
        self.assert_deny(payload("Por quê o job roda duas vezes?"))
        self.assert_deny(payload("Explique o módulo de cobrança"))

    def test_deny_task_variant(self):
        self.assert_deny(payload("How does the cache work?", tool="Task"))

    def test_pass_other_tool(self):
        self.assert_allow(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}))

    def test_pass_invalid_json(self):
        self.assert_allow("not json")


if __name__ == "__main__":
    unittest.main()
