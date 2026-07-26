from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

project_root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "src"))

from extract_injetora_data import extract_injetora_data_pipe
from transform_data import data_transformations


class PipelineTest(unittest.TestCase):
    def test_extract_ignores_event_rows_and_normalizes_columns(self) -> None:
        with TemporaryDirectory() as tmpdir:
            csv_path = Path(tmpdir) / "amostra.csv"
            csv_path.write_bytes(
                (
                    "ciclo[t];Tempo Ciclo[s];ciclo[t];Sensor Pressao[bar];\n"
                    "AUTOSTART;\n"
                    "\x002; 12.6;2;26;\n"
                    "START;\n"
                    "\x003; 12.2;3;43;\n"
                ).encode("utf-8")
            )

            raw = extract_injetora_data_pipe([str(csv_path)])
            transformed = data_transformations(raw)

        self.assertEqual(len(transformed), 2)
        self.assertIn("cycle_number", transformed.columns)
        self.assertIn("cycle_number_machine", transformed.columns)
        self.assertEqual(transformed["cycle_number"].tolist(), [2, 3])
        self.assertEqual(transformed["source_file"].tolist(), ["amostra.csv", "amostra.csv"])


if __name__ == "__main__":
    unittest.main()
