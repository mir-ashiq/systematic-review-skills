# Copyright 2026 Ooi Pin Jun
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Check how V2 commands report file and contract errors."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SHARED = Path(__file__).resolve().parents[1]


class V2CliErrorTests(unittest.TestCase):
    def test_input_errors(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            missing = folder / "missing.json"
            invalid_json = folder / "invalid.json"
            invalid_json.write_text("{", encoding="utf-8")
            non_utf8 = folder / "non-utf8.json"
            non_utf8.write_bytes(b"\xff")
            contract_violation = folder / "invalid-contract.json"
            contract_violation.write_text("[]", encoding="utf-8")
            output = folder / "output.json"

            run = folder / "run.json"
            run.write_text("[]", encoding="utf-8")
            efficiency = folder / "efficiency.json"
            efficiency.write_text("{}", encoding="utf-8")

            for case, path in (
                ("missing file", missing),
                ("invalid JSON", invalid_json),
                ("non-UTF-8", non_utf8),
                ("directory", folder),
                ("contract violation", contract_violation),
            ):
                commands = (
                    ("v2_runtime.py", 1, ["validate-config", str(path)]),
                    ("v2_screening.py", 1, [str(path), "--output", str(output)]),
                    ("v2_corrections.py", 1, ["register", str(path), str(output)]),
                    ("v2_benchmark.py", 2, [
                        "--gold", str(path), "--v1-run", str(run), "--v2-run", str(run),
                        "--v1-efficiency", str(efficiency), "--v2-efficiency", str(efficiency),
                    ]),
                )
                for script, exit_code, args in commands:
                    with self.subTest(script=script, case=case):
                        result = subprocess.run(
                            [sys.executable, str(SHARED / script), *args],
                            capture_output=True, text=True, check=False,
                        )
                        self.assertNotIn("Traceback", result.stderr)
                        self.assertEqual(result.returncode, exit_code, result.stderr)
                        error = json.loads(result.stderr)["error"]
                        self.assertIsInstance(error, str)
                        self.assertTrue(error)


if __name__ == "__main__":
    unittest.main()
