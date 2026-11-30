import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import story_bench as sb  # noqa: E402


def test_story_bench_counts_repeats_and_empty_plan_sections():
    script = {"sections": [{"narration": "The attacker called. The attacker asked. The attacker left."}, {"narration": "A calm end."}]}
    plan = {"plan": {"characters": {"Ann": {}}, "sections": [{"beats": [{"character": "Ann"}, {"sentence": "x"}]}, {"beats": []}]}}
    m = sb.measure(script, plan)
    assert m["sections"] == 2 and m["role_repeats"] == 1 and m["empty_plan_sections"] == 1 and m["beats_without_character"] == 1 and m["characters"] == 1
