import os

import unittest
from unittest.mock import patch, MagicMock
import pandas as pd

from hybridge_pm.imperative_conformance_engine import guess_column, read_event_log, imperative_check

class TestImperativeConformanceEngine(unittest.TestCase):

    # Testing the column finder
    def test_guess_column(self):
        columns = [' Case_ID ', 'ActivityName', 'timestamp ']
        aliases = ['case_id', 'case'] # Looking for case_id

        # Test success
        result = guess_column(columns, aliases)
        self.assertEqual(result, ' Case_ID ', "Case ID is not founded! Maybe the list of aliases is not sufficient.")

        # Test not success
        result_none = guess_column(columns, ['magic_column'])
        self.assertIsNone(result_none, "Case ID is not founded! Maybe the list of aliases is not sufficient.")

    def test_read_event_log_file_not_found(self):
        # Test event log loading error 
        with self.assertRaises(FileNotFoundError):
            read_event_log("not_existing_file.xes")

    @patch('os.path.exists')
    def test_read_event_log_unsupported_format(self, mock_exists):
        # test with upsupported ext
        mock_exists.return_value = True # mock it exists
        with self.assertRaises(ValueError) as context:
            read_event_log("my_music.mp3")
        self.assertIn(".mp3 format is not supported", str(context.exception))

    # mock these functions
    @patch('hybridge_pm.imperative_conformance_engine.pm4py.read_bpmn')
    @patch('hybridge_pm.imperative_conformance_engine.pm4py.convert_to_petri_net')
    @patch('hybridge_pm.imperative_conformance_engine.read_event_log')
    @patch('hybridge_pm.imperative_conformance_engine.pm4py.conformance_diagnostics_alignments')
    @patch('hybridge_pm.imperative_conformance_engine.pm4py.write_xes')
    @patch('builtins.open', new_callable=unittest.mock.mock_open)
    def test_imperative_check_success(self, mock_open, mock_write_xes, mock_alignments, mock_read_log, mock_petri, mock_read_bpmn):
        # mock Petri net result
        mock_petri.return_value = ("fake_net", "fake_im", "fake_fm")

        # mock 1 happy case and 1 unhappy case as result of imperative check
        mock_alignments.return_value = [
            {'fitness': 1.0}, 
            {'fitness': 0.8}
        ]

        # mock 2 cases in the event log
        mock_read_log.return_value = ["case_1", "case_2"]

        # moke state
        mock_state = {
            "bpmn": "dummy.bpmn",
            "event_log": "dummy.xes",
            "csv_case_col": None,
            "csv_activity_col": None,
            "csv_timestamp_col": None,
            "output_artifacts": r"\fake\dir"
        }

        updated_state = imperative_check(mock_state)

        # test if unhappy-path log is saved in state
        self.assertIn("unhappy_path_event_log", updated_state)
        self.assertTrue(updated_state["unhappy_path_event_log"].endswith("non_happy_path_event_log.xes"))

        # test if the statistics is generated.
        self.assertIn("imp_statistics_text", updated_state)
        self.assertIn("0.8", updated_state["imp_statistics_text"], "0.8 Fitness is not founded.")

if __name__ == '__main__':
    unittest.main()