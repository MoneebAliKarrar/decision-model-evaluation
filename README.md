# Catalog decision evaluation

A small offline portfolio example of the evaluation method used in a Clef proof of concept. Given a free-text request and a catalog, the evaluator measures whether a selector returns the correct catalog entry, asks for clarification, reports no match, or resolves multiple references. The catalog describes fictional rooms and furnishings.

## Run locally

Use Python 3.10 or later. The example uses only the standard library and runs offline on a CPU.

```sh
python3 -B benchmark.py
python3 -B benchmark.py --limit 1
python3 -B -m unittest discover -s tests -v
```

The command prints aggregate counts. The default shortlist size is four.

## Evaluation design

- **Baseline** searches the full catalog using deterministic phrase matching.
- **Direct** ranks the mixed catalog by name-token overlap, with bonuses for exact names and context. It then runs the same selector on the shortlist.
- **Two-step** first guesses the entry kind from the first explicit kind word, filters the catalog when it finds one, then uses the same ranker and selector. Queries without an explicit kind keep the full catalog.

`synthetic.json` holds catalog records and independent expected outcomes. `benchmark.py` passes only the request and catalog candidates to the selection logic, then compares the resulting outcome and ID set with the labels. No actions are executed. The offline rules stand in for decision calls, making the effects of retrieval and kind filtering easy to inspect.

Exact accuracy requires both the right outcome and the exact ID set. Candidate recall counts expected IDs present in the candidate pool across cases with target IDs, including both IDs in each pair. Multiple-reference recognition checks the outcome alone on expected multiple cases. Kind accuracy covers cases with a single labeled kind. The tests cover ambiguous names, context, target-set scoring, shortlist effects, and a kind-filter failure.

## Synthetic results

| Metric | Baseline | Direct | Two-step |
| --- | ---: | ---: | ---: |
| Exact outcome and IDs | 7/8 | 7/8 | 6/8 |
| Single selection | 3/4 | 3/4 | 3/4 |
| Clarification | 1/1 | 1/1 | 1/1 |
| No match | 1/1 | 1/1 | 1/1 |
| Multiple references recognized | 2/2 | 2/2 | 1/2 |
| Exact multiple ID set | 2/2 | 2/2 | 1/2 |
| Candidate recall | 8/8 | 7/8 | 6/8 |
| Kind accuracy | — | — | 6/7 |

All three modes miss the unlisted alias “seat.” The baseline has the correct entry available and still misses the selection, illustrating why recall and exact accuracy need separate denominators. The two-step filter removes the item from a request for both a room and an item. With a shortlist of one, both shortlist modes also lose a duplicate-name candidate and incorrectly return a single match on the ambiguity case.

These eight hand-authored cases exercise specific behaviors. The example uses deterministic English phrase rules and a six-entry catalog. It measures neither Clef inference nor production accuracy, safety, latency, or performance at scale.
