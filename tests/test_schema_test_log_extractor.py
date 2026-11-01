import json

import unittest
from unittest.mock import patch, MagicMock
import pandas as pd

from hybridge_pm.schema_test_log_extractor import extract_schema_and_test_log

class TestSchemaTestLogExtractor(unittest.TestCase):

    def setUp(self):
        self.mock_state = {
            "unhappy_path_event_log": "fake_input.xes",
            "output_artifacts": r"\fake\dir"
        }

        # test for event log with 4 cases
        self.small_df = pd.DataFrame({
            "case:concept:name": ["Case1", "Case1", "Case2", "Case3"], # test if "total_cases" is 3
            "concept:name": ["Apply", "Review", "Apply", "Reject"], # test "total_events", "unique_activities"]
            "time:timestamp": pd.to_datetime(["2026-10-01", "2026-10-02", "2026-10-01", "2026-10-03"]),
            "org:resource": ["Ryan", "Jakob", "Ryan", "System"] # test "unique_resources"
        })

        # test for event log with 1005 cases
        cases = [f"Case{i}" for i in range(1005)]
        self.large_df = pd.DataFrame({
            "case:concept:name": cases,
            "concept:name": ["Apply"] * 1005,
            "time:timestamp": pd.to_datetime(["2026-10-01"] * 1005),
            "org:resource": ["Ryan"] * 1005
        })

    # mock the used functions
    @patch('hybridge_pm.schema_test_log_extractor.pm4py.write_xes')
    @patch('builtins.open', new_callable=unittest.mock.mock_open)
    @patch('hybridge_pm.schema_test_log_extractor.pm4py.convert_to_dataframe')
    @patch('hybridge_pm.schema_test_log_extractor.pm4py.read_xes')
    def test_extract_small_log(self, mock_read_xes, mock_to_df, mock_open, mock_write_xes):

        mock_to_df.return_value = self.small_df

        updated_state = extract_schema_and_test_log(self.mock_state)

        self.assertIn("schema_text", updated_state)
        schema_dict = json.loads(updated_state["schema_text"])

        self.assertEqual(schema_dict["total_cases"], 3, "The answer shall be 3.")
        self.assertEqual(schema_dict["total_events"], 4, "The answer shall be 4.")
        self.assertIn("Apply", schema_dict["unique_activities"], "Apply is not founded")
        self.assertIn("Jakob", schema_dict["unique_resources"], "Jakob is not founded")

        # Test for cases < 1000, the no. of cases shall remain the same
        # Test with the first parameter of pm4py.write_xes(sampled_df, output_xes_path)
        saved_df = mock_write_xes.call_args[0][0]
        self.assertEqual(len(saved_df), 4, "No. cases for writing XES is false!")
        self.assertTrue(updated_state["test_event_log"].endswith("test_event_log.xes")) # if it is saved as .xes 

    @patch('hybridge_pm.schema_test_log_extractor.pm4py.write_xes')
    @patch('builtins.open', new_callable=unittest.mock.mock_open)
    @patch('hybridge_pm.schema_test_log_extractor.pm4py.convert_to_dataframe')
    @patch('hybridge_pm.schema_test_log_extractor.pm4py.read_xes')
    def test_extract_large_log_with_sampling(self, mock_read_xes, mock_to_df, mock_open, mock_write_xes):
        # Test when it's over 1000 cases
        mock_to_df.return_value = self.large_df

        updated_state = extract_schema_and_test_log(self.mock_state)
        # Test with the first parameter of pm4py.write_xes(sampled_df, output_xes_path)
        saved_df = mock_write_xes.call_args[0][0]

        # Test if it's 1000 cases extracted
        sampled_case_count = saved_df['case:concept:name'].nunique()
        self.assertEqual(sampled_case_count, 1000, f"Extraction failed. It extracted {sampled_case_count} cases.")

if __name__ == '__main__':
    unittest.main()