# Assistant Evaluation Lab

A small, offline evaluation harness for comparing assistant answer snapshots. It uses fictional questions and annotated evidence to show how a missing answer detail differs from a retrieval gap.

## Run it

Python 3.9 or newer. The core harness uses the standard library.

```sh
python evaluator.py examples.json --output report.json
python -m unittest -v
```

The JSON report keeps each answer, its evidence, each score and reason, and a summary by assistant. Add another answer under the same assistant name to measure repeat agreement on requirement coverage. Add another assistant to compare on the same case.

| Example | Answer coverage | Evidence coverage | Support of matched requirements |
| --- | ---: | ---: | ---: |
| Partial pagination answer with full evidence | 50% | 100% | 100% |
| Complete export answer with incomplete evidence | 100% | 50% | 50% |

Answer coverage counts expected details found in the answer. Evidence coverage checks the same details in the retrieved passages. Support of matched requirements measures how many matched answer details also appear in the evidence. It is undefined when no answer requirements match. Per-system coverage averages cases equally, regardless of the number of repeats.

## Scope

The fixtures use saved responses and a deterministic, case-specific phrase rubric. The harness does not call an assistant or use a model judge. Phrase checks miss paraphrases without aliases, can count a phrase used in a negation, and do not detect unsupported claims outside the annotated requirements. The scores are diagnostic examples for this fixture set.
