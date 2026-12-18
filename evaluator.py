"""Evaluate assistant answer snapshots against an annotated fixture set."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from statistics import mean
from tempfile import NamedTemporaryFile


def matches(text, phrase):
    literal = r"\s+".join(re.escape(part) for part in phrase.split())
    return re.search(rf"(?<!\w){literal}(?!\w)", text, re.IGNORECASE) is not None


def matched_requirements(text, requirements):
    return {
        label for label, phrases in requirements.items()
        if any(matches(text, phrase) for phrase in phrases)
    }


def score_fraction(hits, total, reason):
    return {"score": hits / total if total else None, "reason": reason}


def score_answer(answer, evidence, requirements):
    expected = set(requirements)
    answered = matched_requirements(answer, requirements)
    retrieved = matched_requirements(" ".join(evidence), requirements)
    supported = answered & retrieved

    def explain(missing):
        return ", ".join(sorted(missing)) or "none"

    return {
        "answer_coverage": score_fraction(len(answered), len(expected),
                                          f"Missing requirements: {explain(expected - answered)}"),
        "evidence_coverage": score_fraction(len(retrieved), len(expected),
                                            f"Missing from evidence: {explain(expected - retrieved)}"),
        "support_for_matched_requirements": score_fraction(
            len(supported), len(answered),
            f"Matched requirements without evidence: {explain(answered - retrieved)}"
            if answered else "No reference requirements matched in the answer."),
        "matched_requirements": sorted(answered),
    }


def validate(cases):
    if not isinstance(cases, list) or not cases:
        raise ValueError("Input must be a nonempty list of cases")
    ids = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("Each case must be an object")
        case_id = case.get("id")
        question = case.get("question")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in ids:
            raise ValueError("Each case needs a unique nonempty string id")
        ids.add(case_id)
        if not isinstance(question, str) or not question.strip():
            raise ValueError(f"{case_id}: question must be a nonempty string")
        evidence = case.get("evidence")
        if not isinstance(evidence, list) or not all(isinstance(e, str) for e in evidence):
            raise ValueError(f"{case_id}: evidence must be a list of strings")
        for field in ("requirements", "answers"):
            entries = case.get(field)
            if not isinstance(entries, dict) or not entries:
                raise ValueError(f"{case_id}: {field} must be a nonempty object")
            for key, values in entries.items():
                if not isinstance(values, list) or not values or not all(
                    isinstance(v, str) and v.strip() for v in values
                ):
                    raise ValueError(f"{case_id}: {field}.{key} must contain nonempty strings")


def evaluate(cases):
    validate(cases)
    results = []
    for case in cases:
        for system, answers in case["answers"].items():
            grades = [score_answer(a, case["evidence"], case["requirements"]) for a in answers]
            fingerprints = Counter(tuple(grade["matched_requirements"]) for grade in grades)
            agreement = max(fingerprints.values()) / len(answers) if len(answers) > 1 else None
            results.append({
                "id": case["id"], "question": case["question"], "system": system,
                "evidence": case["evidence"], "coverage_agreement": agreement,
                "runs": [{"answer": a, "grades": g} for a, g in zip(answers, grades)],
            })

    summary = []
    for system in sorted({r["system"] for r in results}):
        selected = [r for r in results if r["system"] == system]
        coverage_per_case = [
            mean(run["grades"]["answer_coverage"]["score"] for run in r["runs"])
            for r in selected
        ]
        summary.append({"system": system, "cases": len(selected),
                        "mean_case_answer_coverage": mean(coverage_per_case)})
    return {"schema_version": 1, "summary": summary, "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("--output", type=Path, default=Path("report.json"))
    args = parser.parse_args()
    try:
        if args.cases.resolve() == args.output.resolve():
            raise ValueError("Input and report must be different files")
        report = evaluate(json.loads(args.cases.read_text(encoding="utf-8")))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=args.output.parent,
                                prefix=".eval-", delete=False) as output:
            temp_path = Path(output.name)
            try:
                json.dump(report, output, indent=2, ensure_ascii=False)
                output.write("\n")
                output.close()
                temp_path.replace(args.output)
            finally:
                if temp_path.exists():
                    temp_path.unlink()
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for entry in report["summary"]:
        print(f'{entry["system"]}: {entry["mean_case_answer_coverage"]:.1%} '
              f'answer coverage across {entry["cases"]} cases')
    print(f"Report: {args.output}")


if __name__ == "__main__":
    main()
