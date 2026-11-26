"""Offline comparison of catalog selection strategies."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import re


@dataclass(frozen=True)
class Entry:
    id: str
    kind: str
    name: str
    context: str = ""


@dataclass(frozen=True)
class Decision:
    outcome: str
    targets: frozenset[str] = frozenset()


def tokens(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"[a-z0-9]+", text.casefold()))


def mentions(text: str, phrase: str) -> bool:
    words, term = tokens(text), tokens(phrase)
    return bool(term) and any(
        words[start:start + len(term)] == term for start in range(len(words))
    )


def predicted_kind(query: str) -> str | None:
    match = re.search(r"\b(room|item)\b", query, re.IGNORECASE)
    return match[0].lower() if match else None


def retrieve(query: str, catalog: list[Entry], limit: int) -> list[Entry]:
    query_words = set(tokens(query))
    ranked = []
    for entry in catalog:
        overlap = query_words.intersection(tokens(entry.name))
        if overlap:
            score = len(overlap) + 3 * mentions(query, entry.name)
            score += mentions(query, entry.context)
            ranked.append((-score, entry.id, entry))
    return [entry for _, _, entry in sorted(ranked)[:limit]]


def select(query: str, candidates: list[Entry]) -> Decision:
    targets = set()
    for clause in re.split(r"\band\b", query, flags=re.IGNORECASE):
        explicit_kind = predicted_kind(clause)
        matches = [
            entry for entry in candidates
            if mentions(clause, entry.name)
            and (explicit_kind is None or explicit_kind == entry.kind)
        ]
        contextual = [
            entry for entry in matches
            if entry.context and mentions(clause, f"in {entry.context}")
        ]
        matches = contextual or matches
        if not matches:
            return Decision("no_match")
        if len(matches) > 1:
            return Decision("clarify")
        targets.add(matches[0].id)
    outcome = "multiple" if len(targets) > 1 else "select"
    return Decision(outcome, frozenset(targets))


def evaluate(catalog: list[Entry], cases: list[dict], mode: str, limit: int) -> dict:
    counts = {
        metric: [0, 0] for metric in (
            "exact", "single", "clarify", "no_match", "multiple_recognized",
            "multiple_exact", "candidate_recall", "kind",
        )
    }

    def record(metric: str, correct: int, total: int = 1) -> None:
        counts[metric][0] += correct
        counts[metric][1] += total

    for case in cases:
        query = case["query"]
        pool = catalog
        if mode == "two-step":
            kind = predicted_kind(query)
            if case["kind"] is not None:
                record("kind", kind == case["kind"])
            if kind is not None:
                pool = [entry for entry in catalog if entry.kind == kind]

        candidates = pool if mode == "baseline" else retrieve(query, pool, limit)
        actual = select(query, candidates)
        expected = Decision(case["outcome"], frozenset(case["targets"]))
        exact = actual == expected
        record("exact", exact)
        record({
            "select": "single", "clarify": "clarify", "no_match": "no_match",
            "multiple": "multiple_exact",
        }[expected.outcome], exact)
        if expected.outcome == "multiple":
            record("multiple_recognized", actual.outcome == "multiple")
        available = {entry.id for entry in candidates}
        record("candidate_recall", len(expected.targets & available), len(expected.targets))
    return {metric: f"{correct}/{total}" for metric, (correct, total) in counts.items() if total}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=4, help="shortlist size")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit must be positive")

    data = json.loads(Path(__file__).with_name("synthetic.json").read_text(encoding="utf-8"))
    catalog = [Entry(**entry) for entry in data["catalog"]]
    for mode in ("baseline", "direct", "two-step"):
        print(f"{mode}: {json.dumps(evaluate(catalog, data['cases'], mode, args.limit))}")


if __name__ == "__main__":
    main()
