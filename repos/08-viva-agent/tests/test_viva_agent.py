from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from viva_agent.cli import main as cli_main
from viva_agent.engine import evaluate_defense_answer, generate_viva_script


class TestVivaAgent(unittest.TestCase):
    def test_generate_script_from_code(self) -> None:
        code = (
            "def fetch_user(uid, cache, lock):\n"
            "    try:\n"
            "        if uid in cache:\n"
            "            return cache[uid]\n"
            "        with lock:\n"
            "            return sql_lookup(uid)\n"
            "    except KeyError:\n"
            "        return None\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "sub.py"
            p.write_text(code, encoding="utf-8")
            res = generate_viva_script(p, duration_minutes=5, max_questions=4)
            self.assertGreaterEqual(res["question_count"], 2)
            cats = {q["category"] for q in res["questions"]}
            self.assertIn("control_flow_complexity", cats)
            self.assertEqual(cli_main(["script", str(p)]), 0)

    def test_illusion_of_competence_and_deep_reasoning(self) -> None:
        shallow = evaluate_defense_answer("It is scalable, robust, and basically just works seamlessly.", self_confidence=5)
        self.assertTrue(shallow["illusion_of_competence_flag"])
        self.assertEqual(shallow["understanding_tier"], "shallow_or_buzzword")

        deep = evaluate_defense_answer(
            "Removing the lock causes a race condition because two threads read stale cache state; "
            "for example, concurrent writes overwrite each other, otherwise we prevent that trade-off via atomic updates.",
            self_confidence=4,
        )
        self.assertFalse(deep["illusion_of_competence_flag"])
        self.assertEqual(deep["understanding_tier"], "deep_causal")


if __name__ == "__main__":
    unittest.main()
