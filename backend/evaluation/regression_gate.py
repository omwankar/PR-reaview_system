"""Golden-set regression gate for CI (M9)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from agents.aggregator import aggregate
from models.findings import Finding, ReviewDecision


def load_golden(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def score_case(case: dict) -> float:
    findings = [Finding.model_validate(f) for f in case["findings"]]
    review = aggregate(
        review_id=case["review_id"],
        repo=case.get("repo", "acme/demo"),
        pr_number=case.get("pr_number", 1),
        buckets=[findings],
    )
    expected = ReviewDecision(case["expected_decision"])
    decision_ok = 1.0 if review.decision == expected else 0.0
    conf_err = abs(review.overall_confidence - float(case["expected_confidence"]))
    conf_score = max(0.0, 1.0 - conf_err)
    return 0.7 * decision_ok + 0.3 * conf_score


def run_gate(fixture_dir: Path, *, min_score: float = 0.85) -> int:
    cases_path = fixture_dir / "cases.json"
    cases = load_golden(cases_path)
    scores = [score_case(c) for c in cases]
    avg = sum(scores) / len(scores) if scores else 0.0
    print(f"regression_gate avg_score={avg:.3f} min={min_score} n={len(scores)}")
    if avg < min_score:
        print("FAIL: score dropped below threshold", file=sys.stderr)
        return 1
    print("PASS")
    return 0


def main() -> None:
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("--fixture", required=True)
    p.add_argument("--min-score", type=float, default=0.85)
    args = p.parse_args()
    raise SystemExit(run_gate(Path(args.fixture), min_score=args.min_score))


if __name__ == "__main__":
    main()
