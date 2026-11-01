import json
import os

import unittest
from unittest.mock import patch, MagicMock

from hybridge_pm.insight_agent import (
    insight_agent,
    create_pie_chart_base64,
    insight_agent_report
)

class TestInsightAgent(unittest.TestCase):

    def setUp(self):
        self.mock_imp_json = json.dumps([{
            "Total of Cases": 100,
            "No. of Happy-Path Cases": 80,
            "No. of Non-Happy-Path Cases": 20
        }])

        self.mock_dec_json = json.dumps([
            {
                "PA_id": "Process Atom 1",
                "name": "[Ensure] Valid Invoice",
                "content": {"action": "check invoice", "applicability": "invoice process", "purpose": "avoid fraud", "constraint_focus": "[Activity]"},
                "pa_action_type": "[Ensure]",
                "source_snippet": "invoice...valid",
                "Compliant Cases": 15,
                "Non-Compliant Cases": 5
            },
            {
                "Overall Result": "Check all at once",
                "Compliant Cases": 10,
                "Non-Compliant Cases": 10
            }
        ])
        
        self.mock_state = {
            "imp_statistics_text": self.mock_imp_json,
            "dec_statistics_text": self.mock_dec_json,
            "output_results": r"\fake\results"
        }

    @patch('hybridge_pm.insight_agent.ChatPromptTemplate.from_messages')
    def test_insight_agent(self, mock_from_messages):
        # mock insight_chain
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = "## Analysis & Report\n[INSERT_CHARTS_HERE]\n[INSERT_PROCESS_ATOMS_HERE]"

        # ignore the second pipe layer | StrOutputParser()
        mock_chain.__or__.return_value = mock_chain

        # mock template
        mock_template = MagicMock()
        # ignore the first pipe layer | llm
        mock_template.__or__.return_value = mock_chain

        mock_from_messages.return_value = mock_template

        updated_state = insight_agent(self.mock_state)

        self.assertIn("report_text", updated_state)
        self.assertIn("[INSERT_CHARTS_HERE]", updated_state["report_text"])

    @patch('hybridge_pm.insight_agent.plt.savefig')
    def test_create_pie_chart_base64(self, mock_savefig):
        # mock savefig for buffer
        def fake_savefig(buffer, *args, **kwargs):
            buffer.write(b"fake_image_data")

            mock_savefig.side_effect = fake_savefig

            result = create_pie_chart_base64(80, 20, "Happy", "Unhappy", "Test Chart")
            # "fake_image_data" is equal to "ZmFrZV9pbWFnZV9kYXRh" in b64
            self.assertEqual(result, "ZmFrZV9pbWFnZV9kYXRh")

    @patch('hybridge_pm.insight_agent.create_pie_chart_base64')
    @patch('hybridge_pm.insight_agent.export_to_pdf')
    def test_insight_agent_report(self, mock_export_pdf, mock_pie_chart):
        # Test replacement

        # mock report
        self.mock_state["report_text"] = "## Report\n[INSERT_CHARTS_HERE]\n[INSERT_PROCESS_ATOMS_HERE]"

        # mock pie chart
        mock_pie_chart.return_value = "fake_base64_string"

        updated_state = insight_agent_report(self.mock_state)

        # Check if replacement works
        # the first parameter of export_to_pdf(final_markdown, output_pdf_path)
        final_markdown = mock_export_pdf.call_args[0][0]

        self.assertNotIn("[INSERT_CHARTS_HERE]", final_markdown, "Charts replacement failed!")
        self.assertNotIn("[INSERT_PROCESS_ATOMS_HERE]", final_markdown, "Process Atom replacement failed.")
        self.assertIn("![Happy-Path Pie Chart]", final_markdown, "Pie charts is not inserted into Markdown.")
        self.assertIn("Process Atom 1: [Ensure] Valid Invoice", final_markdown, "Process Atom is not inserted into Markdown")

if __name__ == '__main__':
    unittest.main()