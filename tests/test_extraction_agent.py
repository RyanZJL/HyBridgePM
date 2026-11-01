import os
import json

import unittest
from unittest.mock import patch, MagicMock

from hybridge_pm.extraction_agent import (
    load_sop, 
    extraction_agent, 
    ExtractionResult, 
    ProcessAtom, 
    ProcessAtomContent
)

# mock invoke
class FakeStructuredOutput:
    def invoke(self, *args, **kwargs):
        fake_content = ProcessAtomContent(
            constraint_focus="[Time]",
            applicability="Invoice process",
            action="[Time] Fake action",
            purpose="Fake purpose"
        )
        fake_atom_1 = ProcessAtom(
            pa_action_type="[Ensure]",
            name="[Ensure] Fast Payment",
            source_snippet="Fake snippet 1",
            content=fake_content
        )
        fake_atom_2 = ProcessAtom(
            pa_action_type="[Avoid]",
            name="[Avoid] Late Payment",
            source_snippet="Fake snippet 2",
            content=fake_content
        )
        return ExtractionResult(atoms=[fake_atom_1, fake_atom_2])

class TestExtractionAgent(unittest.TestCase):

    def setUp(self):
        self.mock_state = {
            "sop": "fake_sop.txt",
            "output_artifacts": r"\fake\dir"
        }

    def test_load_sop_invalid_extension(self):
        # test if invalid ext triggers error 
        with self.assertRaises(ValueError) as context:
            load_sop("secret_plan.mp3")
        self.assertIn("valid .pdf or .txt file", str(context.exception))

    # mock the function
    @patch('hybridge_pm.extraction_agent.TextLoader')
    def test_load_sop_txt(self, mock_text_loader):
        # Mock document object
        mock_instance = MagicMock()
        mock_doc = MagicMock()
        mock_doc.page_content = "This is a fake SOP content."
        mock_instance.load.return_value = [mock_doc]
        mock_text_loader.return_value = mock_instance

        result = load_sop("dummy.txt")
        self.assertEqual(result, "This is a fake SOP content.", "Loaded SOP text doesn't match.")

    # mock file open
    @patch('builtins.open', new_callable=unittest.mock.mock_open)
    # replace with the FakeStructuredOutput
    @patch('hybridge_pm.extraction_agent.structured_output', new=FakeStructuredOutput())
    @patch('hybridge_pm.extraction_agent.load_sop')
    def test_extraction_agent(self, mock_load_sop, mock_open):
        mock_load_sop.return_value = "Fake SOP Text"

        updated_state = extraction_agent(self.mock_state)

        self.assertIn("process_atom_text", updated_state)
        output_json = json.loads(updated_state["process_atom_text"])

        # Test given no. of process atom is correct
        self.assertEqual(len(output_json), 2)

        # Test content of the process atoms
        self.assertEqual(output_json[0]["PA_id"], "Process Atom 1", "The id of the first process atom is false.")
        self.assertEqual(output_json[1]["PA_id"], "Process Atom 2", "The id of the second process atom is false.")
        self.assertEqual(output_json[0]["name"], "[Ensure] Fast Payment")

if __name__ == '__main__':
    unittest.main()

        