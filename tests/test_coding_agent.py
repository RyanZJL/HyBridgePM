import unittest
from unittest.mock import patch, MagicMock, mock_open
from pathlib import Path
import subprocess
import json

from hybridge_pm.coding_agent import (
    coding_agent, 
    coding_agent_test, 
    check_test_success, 
    coding_agent_query
)

class TestCodingAgent(unittest.TestCase):

    def setUp(self):
        valid_atom_json = json.dumps([
            {
                "PA_id": "Process Atom 1",
                "name": "[Ensure] Test Action",
                "content": {"action": "test action", "applicability": "test app"}
            }
        ])
        
        valid_schema_json = json.dumps({
            "column_names_types": {"case_id": "str"},
            "unique_activities": ["Test"]
        })

        self.mock_state = {
            "schema_text": valid_schema_json,
            "process_atom_text": valid_atom_json,
            "output_artifacts": "/fake/artifacts",
            "output_results": "/fake/results",
            "test_event_log": "dummy_test.xes",
            "unhappy_path_event_log": "dummy_unhappy.xes",
            "is_successful": False,
            "attempts": 0
        }

    # test coding_agent
    @patch.object(Path, 'write_text')
    @patch('hybridge_pm.coding_agent.ChatPromptTemplate.from_messages')
    def test_coding_agent_extracts_code_block(self, mock_from_messages, mock_write_text):

        # mock chain
        mock_chain = MagicMock()

        mock_response = MagicMock()
        mock_response.content = "```python\nprint('Hello World')\n```"
        mock_chain.invoke.return_value = mock_response

        # mock template
        mock_template = MagicMock()
        mock_template.__or__.return_value = mock_chain
        mock_from_messages.return_value = mock_template

        updated_state = coding_agent(self.mock_state)
        mock_write_text.assert_called_once()

    # mock the code test part
    @patch('hybridge_pm.coding_agent.subprocess.run')
    def test_coding_agent_test_success(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0, stderr="")
        updated_state = coding_agent_test(self.mock_state)
        self.assertTrue(updated_state["is_successful"])

    # test case of error
    @patch('hybridge_pm.coding_agent.subprocess.run')
    def test_coding_agent_test_fail(self, mock_run):
        mock_run.side_effect = subprocess.CalledProcessError(
            returncode=1, cmd="python ...", stderr="SyntaxError: invalid syntax"
        )
        updated_state = coding_agent_test(self.mock_state)
        self.assertFalse(updated_state["is_successful"])

    # test condition paths
    def test_check_test_success(self):
        self.assertEqual(check_test_success({"is_successful": True, "attempts": 1}), "success")
        self.assertEqual(check_test_success({"is_successful": False, "attempts": 1}), "fail")
        self.assertEqual(check_test_success({"is_successful": False, "attempts": 3}), "end")

    # test coding_agent_query
    @patch('hybridge_pm.coding_agent.subprocess.Popen')
    @patch('hybridge_pm.coding_agent.subprocess.run')
    @patch('builtins.open', new_callable=mock_open, read_data=json.dumps([
        {
            "PA_id": "Process Atom 1", 
            "No. Compliant Cases": 10,
            "No. Non-Compliant Cases": 2,
            "Compliance Rate (%)": 83.33
        }
    ]))
    def test_coding_agent_query(self, mock_file_open, mock_run, mock_popen):
        # 1. mock subprocess.run success
        mock_run.return_value = MagicMock(returncode=0)

        # 2. mock subprocess.Popen
        mock_process = MagicMock()
        mock_process.returncode = 0
        mock_process.stdout = ["Evaluating Process Atom 1...\n", "Done.\n"]
        mock_popen.return_value = mock_process

        updated_state = coding_agent_query(self.mock_state)

        # 3. test the results
        self.assertIn("dec_statistics_text", updated_state)
        self.assertEqual(updated_state["process_atom_text"], "")
        self.assertEqual(updated_state["schema_text"], "")
        self.assertEqual(updated_state["test_event_log"], "")
        self.assertEqual(updated_state["unhappy_path_event_log"], "")

if __name__ == '__main__':
    unittest.main()