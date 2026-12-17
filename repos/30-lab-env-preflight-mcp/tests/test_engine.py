import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lab_env_preflight_mcp.engine import load_env_contract, preflight_lab_env  # noqa: E402


class TestLabEnvPreflight(unittest.TestCase):
    def test_load_json_contract(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"python_min": "3.10", "commands": ["python3"]}, f)
            path = f.name
        try:
            data = load_env_contract(path)
            self.assertEqual(data["python_min"], "3.10")
        finally:
            Path(path).unlink(missing_ok=True)

    def test_load_minimal_yaml(self) -> None:
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as f:
            f.write("python_min: 3.10\ncommands:\n  - python3\n")
            path = f.name
        try:
            data = load_env_contract(path)
            self.assertEqual(data["commands"], ["python3"])
        finally:
            Path(path).unlink(missing_ok=True)

    def test_preflight_python_ok(self) -> None:
        res = preflight_lab_env(contract={"python_min": "3.10", "commands": ["python3"]})
        kinds = {c["check"] for c in res["checks"]}
        self.assertIn("python_version", kinds)

    def test_preflight_missing_contract_raises(self) -> None:
        with self.assertRaises(ValueError):
            preflight_lab_env()

    def test_missing_path_raises(self) -> None:
        with self.assertRaises(ValueError):
            load_env_contract("/no/such/contract.yaml")


if __name__ == "__main__":
    unittest.main()