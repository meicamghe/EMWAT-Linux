from pathlib import Path
import unittest


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


class ReverseEngineeringWorkflowTriggerContractTests(unittest.TestCase):
    def test_deep_analysis_workflows_are_scoped_to_analysis_inputs_and_tools(self):
        workflow_paths = (
            ".github/workflows/emwat-parallel-reverse-engineering.yml",
            ".github/workflows/emwat-parallel-deep-followup.yml",
        )
        for relative_path in workflow_paths:
            with self.subTest(workflow=relative_path):
                content = (REPOSITORY_ROOT / relative_path).read_text(encoding="utf-8")
                push_trigger = content.split("  workflow_dispatch:", maxsplit=1)[0]
                self.assertIn("'analysis-input/**'", push_trigger)
                self.assertNotIn("'python/**'", push_trigger)
                self.assertNotIn("'native/**'", push_trigger)
                self.assertIn("  workflow_dispatch:", content)

                upload_count = content.count("uses: actions/upload-artifact@v4")
                retention_count = content.count("retention-days: 30")
                self.assertEqual(
                    retention_count,
                    upload_count,
                    "every deep-analysis artifact must have explicit 30-day retention",
                )


if __name__ == "__main__":
    unittest.main()
