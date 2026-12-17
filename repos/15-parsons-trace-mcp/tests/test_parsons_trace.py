import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from parsons_trace_mcp.engine import build_parsons_problem, generate_trace_table

class TestParsonsTrace(unittest.TestCase):
    def test_parsons_and_trace(self) -> None:
        code = "def sum_n(n):\n    total = 0\n    for i in range(n):\n        total += i\n    return total\n"
        pp = build_parsons_problem(code, seed=7, distractors=["total = 1"])
        self.assertEqual(pp["line_count"], 5)
        self.assertEqual(pp["distractor_count"], 1)
        tr = generate_trace_table(code, "sum_n", (4,))
        self.assertEqual(tr["return_value"], "6")
        self.assertGreaterEqual(tr["step_count"], 5)


    def test_deterministic_shuffle_seed(self) -> None:
        code = "def f():\n    return 1\n"
        a = build_parsons_problem(code, seed=1)
        b = build_parsons_problem(code, seed=1)
        self.assertEqual(a, b)

    def test_empty_code(self) -> None:
        pp = build_parsons_problem("", seed=0)
        self.assertEqual(pp["line_count"], 0)

    def test_trace_unknown_function(self) -> None:
        with self.assertRaises(Exception):
            generate_trace_table("def g():\n    return 1\n", "missing", ())

    def test_trace_max_steps(self) -> None:
        code = "def loop(n):\n    s=0\n    for i in range(n):\n        s+=i\n    return s\n"
        tr = generate_trace_table(code, "loop", (20,), max_steps=5)
        self.assertLessEqual(tr["step_count"], 5)

if __name__ == "__main__":
    unittest.main()
