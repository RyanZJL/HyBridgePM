import unittest

from tests import test_imperative_conformance_engine
from tests import test_schema_test_log_extractor
from tests import test_extraction_agent
from tests import test_coding_agent
from tests import test_insight_agent

def create_custom_test_suite():
    suite = unittest.TestSuite()
    loader = unittest.TestLoader()

    modules_to_test = [
        test_imperative_conformance_engine,
        test_schema_test_log_extractor,
        test_extraction_agent,
        test_coding_agent,
        test_insight_agent
    ]

    for module in modules_to_test:
        suite.addTests(loader.loadTestsFromModule(module))

    return suite

if __name__ == '__main__':
    print("Start HyBridgePM Unittest suite...")

    my_suite = create_custom_test_suite()

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(my_suite)

    if result.wasSuccessful():
        print("All the tests are successful!")
    else:
        print("Error happens during the test!")