import os
import subprocess

import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path
from langchain_core.messages import HumanMessage

from hybridge_pm.coding_agent import (
    coding_agent, 
    coding_agent_test, 
    check_test_success, 
    coding_agent_query
)

class TestCodingAgent(unittest.TestCase):
    def setUp(self):
        self.mock_state = {
            "schema_text": "dummy schema",
            "process_atom_text": "dummy atoms",
            "output_artifacts": r"\fake\artifacts",
            "output_results": r"\fake\results",
            "test_event_log": "dummy_test.xes",
            "unhappy_path_event_log": "dummy_unhappy.xes",
            "is_successful": False,
            "attempts": 0
        }

    @patch.object(Path, 'write_text')
    @patch('hybridge_pm.coding_agent.ChatPromptTemplate.from_messages')
    def test_coding_agent_extracts_code_block(self, mock_from_messages, mock_write_text):

        # mock chain
        mock_chain = MagicMock()
        
        mock_response = MagicMock()
        mock_response.content = "The fake code is generated:\n```python\nprint('Dummy code')\n```\n"
        mock_chain.invoke.return_value = mock_response

        # mock template
        mock_template = MagicMock()
        mock_template.__or__.return_value = mock_chain # when run prompt | llm

        mock_from_messages.return_value = mock_template

        updated_state = coding_agent(self.mock_state)

        mock_write_text.assert_called_once_with("print('Dummy code')", encoding="utf-8")

        self.assertEqual(updated_state["schema_text"], "dummy schema")

    # mock the code test part
    @patch('hybridge_pm.coding_agent.subprocess.run')
    def test_coding_agent_test_success(self, mock_run):
        # The execution is successful. 0 without error.
        mock_run.return_value = MagicMock(returncode=0)

        updated_state = coding_agent_test(self.mock_state)

        self.assertTrue(updated_state["is_successful"])
        self.assertEqual(updated_state["attempts"], 1, "Attempts shall be 1!")

    @patch('hybridge_pm.coding_agent.subprocess.run')
    def test_coding_agent_test_fail(self, mock_run):
        # Test if the execution error will be returned to the agent
        mock_run.side_effect = subprocess.CalledProcessError(
            returncode=1, 
            cmd="python ...", 
            stderr="SyntaxError: invalid syntax"
        )

        updated_state = coding_agent_test(self.mock_state)

        self.assertFalse(updated_state["is_successful"])
        self.assertEqual(updated_state["attempts"], 1)

        self.assertIn("coding_message", updated_state)
        message_content = updated_state["coding_message"][0].content
        self.assertIn("SyntaxError: invalid syntax", message_content, "The error message is not sent back to the agent!")

    def test_check_test_success(self):
        # Case of success
        state_success = {"is_successful": True, "attempts": 1}
        self.assertEqual(check_test_success(state_success), "success")
        
        # Case of false
        state_retry = {"is_successful": False, "attempts": 1}
        self.assertEqual(check_test_success(state_retry), "fail")

        # Case of false and run out of attempts
        state_end = {"is_successful": False, "attempts": 3}
        self.assertEqual(check_test_success(state_end), "end")

    @patch('builtins.open', new_callable=unittest.mock.mock_open, read_data='{"result": "compliant"}')
    @patch('hybridge_pm.coding_agent.subprocess.run')
    def test_coding_agent_query(self, mock_run, mock_open):
        # mock successful execution
        mock_run.return_value = MagicMock(returncode=0)

        updated_state = coding_agent_query(self.mock_state)

        self.assertEqual(updated_state["dec_statistics_text"], '{"result": "compliant"}')

if __name__ == '__main__':
    unittest.main()