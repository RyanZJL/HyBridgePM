import unittest
import time
from hybridge_pm.mas import app


class TestMAS(unittest.TestCase):
    def test_whole_workflow(self):
        mock_state = {
            "prompt": """
            # Standard Operating Procedure (SOP): Corporate Procurement & Invoice Processing Policy
            Organization: Global Enterprise Procurement Division
            Scope: Purchase Order Handling - 3-way matching, invoice before goods receipt.

            1. Purpose and Applicability
            This procedure governs standard purchasing operations, procurement order creation, goods receipt inspection, invoice registration, and payment clearance across all company subsidiaries and purchasing documents.

            2. Handling
            If invoice needs to be recorded (Record Invoice Receipt) before the goods are received (Record Goods Receipt), make sure GR-Based IV (case:GR-Based Inv. Verif.) set as false, and good receipt (case:Goods Receipt) set as true, so that the invoice can be successfully recoded into the system.

            However, before the invoice is cleared (Clear Invoice), its payment block needs to be removed (Remove Payment Block). The block can be removed automatically by the system (in which you see batch_00 in the system) or by the colleagues (user_).

            The invoices can only be cleared, when the total goods' value (Cumulative net worth (EUR)) match the value at creation of the item(Create Purchase Order Item) as well as the total recorded invoices' value. Be careful there's only one purchase order per case, while it's possible to have more invoices and the same number of the goods receipts for this purchase order occasionally.
            """, 
            "ai_answer": ""
        }
        # Send request to the MAS app and get the result
        result = app.invoke(mock_state)
        # Check if the result is a dictionary
        self.assertIsInstance(result, dict)
        # Check if agents have processed the input
        final_answer = result["ai_answer"]
        self.assertIn("Extract Agent processed", final_answer)
        self.assertIn("Coding Agent processed", final_answer)
        self.assertIn("Insight Agent processed", final_answer)  

        # Sleep 15 seconds before the next try
        time.sleep(15)  
        
if __name__ == "__main__":
    unittest.main(verbosity=2)
