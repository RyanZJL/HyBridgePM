import unittest
from unittest.mock import patch, mock_open
from hybridge_pm.extraction_agent import extract_agent

class TestExtractionAgent(unittest.TestCase):

    # Avoid calling the actual LLM during tests by mocking the structured_output method
    @patch("hybridge_pm.extraction_agent.structured_output")
    # Block file writing to avoid creating files during tests
    @patch("builtins.open", new_callable=mock_open)
    def test_extract_agent_happy_path(self, mock_file, mock_structured_output):
        # Mock the LLM's response to return a predefined ExtractionResult
        class MockExtractionResult:
            def model_dump(self):
                return {
                    "atoms": [
                        {
                            "pa_type": "ensure",
                            "name": "Ensure Invoice is Recorded",
                            "source_snippet": "Activity == Record Invoice",
                            "applicability": "When processing invoices",
                            "constraint_type": "activity",
                            "action": "Record Invoice",
                            "purpose": "To ensure all invoices are recorded in the system."
                        }
                    ]
                }
        mock_structured_output.invoke.return_value = MockExtractionResult()

        # Create a mock state with a sample SOP content
        mock_state = {
            "prompt": "This is a sample SOP content for testing.",
            "ai_answer": ""
        }

        result = extract_agent(mock_state)

        mock_structured_output.invoke.assert_called_once()  # Ensure the LLM was called

        # Check that the result contains the expected keys
        self.assertIn("ai_answer", result)

        # Check that the ai_answer contains the expected content
        final_json_string = result["ai_answer"]
        self.assertIn("When processing invoices", final_json_string)

    @patch("hybridge_pm.extraction_agent.structured_output")
    @patch("builtins.open", new_callable=mock_open)
    @patch("pathlib.Path.mkdir")  # Mock Path.mkdir to avoid creating directories
    def test_extract_agent_no_atoms(self, mock_mkdir, mock_file, mock_structured_output):

        # Mock the LLM's response to return an empty ExtractionResult
        class MockEmptyExtractionResult:
            def model_dump(self):
                return {
                    "atoms": []
                }

        mock_structured_output.invoke.return_value = MockEmptyExtractionResult()

        mock_state = {
            "prompt": "This is a sample SOP content that yields no atoms.",
            "ai_answer": ""
        }
        result = extract_agent(mock_state)

        # Ensure the LLM was called and the result contains the expected keys
        self.assertIn("ai_answer", result)

        self.assertIn("Extract Agent processed: []", result["ai_answer"])  # Expecting an empty list in the ai_answer

        print("Test for no atoms passed successfully.")

    @patch("hybridge_pm.extraction_agent.structured_output")
    @patch("builtins.open", new_callable=mock_open)
    @patch("pathlib.Path.mkdir")
    def test_extract_agent_file_io(self, mock_mkdir, mock_file, mock_structured_output):

        # Mock the LLM's response to proceed to file writing
        class MockNormalExtractionResult:
            def model_dump(self):
                return {
                    "atoms": [
                        {
                            "pa_type": "ensure",
                            "name": "Ensure Invoice is Recorded",
                            "source_snippet": "Activity == Record Invoice",
                            "applicability": "When processing invoices",
                            "constraint_type": "activity",
                            "action": "Record Invoice",
                            "purpose": "To ensure all invoices are recorded in the system."
                        }
                    ]
                }
        mock_structured_output.invoke.return_value = MockNormalExtractionResult()

        extract_agent({
            "prompt": "This is a sample SOP content for testing file I/O.",
            "ai_answer": ""
        })

        mock_mkdir.assert_called_once()  # Ensure the directory creation was attempted
        mock_file.assert_called_once()  # Ensure the file writing was attempted

        # Check that the file path used in the open call is as expected
        args, kwargs = mock_file.call_args
        file_path_used = str(args[0])  # Get the file path used in the open call

        expected_file_path = "data/output/artifacts/extracted_process_atoms.json"

        # Normalize the file path to ensure consistent comparison across different OS
        file_path_used_normalized = file_path_used.replace("\\", "/")

        self.assertTrue(file_path_used_normalized.endswith(expected_file_path), f"Expected file path to end with {expected_file_path}, but got {file_path_used_normalized}")

        print("Test for file I/O passed successfully.")

if __name__ == "__main__":
    unittest.main(verbosity=2)
