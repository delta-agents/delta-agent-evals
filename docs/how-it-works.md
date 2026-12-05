# How it works

## Four places

Every evaluation of an answer has a place on the [Overview](index.md): against a reference answer
or against requirements, which need no reference answer and so also run on live traffic; computed,
the same result every time, or judged by a language model, an expert or a reader.

The places differ in how one answer is evaluated; the counting over questions, runs and agents is
the same in each, with `verify`.

## The steps of verify

pydantic-evals runs the questions; `verify` turns the answers into arrays, and a metric of `scores`
compares them.

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("steps"))
```

```python
verify(field, *metrics, reference=None, **options).on(report)
```

- **field** picks what is compared in each answer: the answer itself (`None`), an attribute, a
  function of the answer, or the result of an evaluator (`evaluator(name)`).
- **metrics** are any functions `metric(fcst, obs, **options)`, as every metric of `scores` is. All
  statistics come from `scores`; what it does not have, delta-agent-evals does not compute.
- **report** is a pydantic-evals report. Several reports, one per agent, go side by side:
  `.on(agent=report, baseline=other)`, in every place; see [Comparing agents](comparing-agents.md).

The result is one `Verification`: the measures as an xarray Dataset, a table with `.to_frame()` and a
figure with `.plot()`. `verify(...)` also works as a report evaluator of pydantic-evals.

## Four things to keep in mind

1. **Count over all questions.** A pass rate is the passing answers over all questions and runs
   together, not an average of rates per question.
2. **Compare with a baseline.** A score means something next to another: a simple guess, the same
   language model without tools, or the previous version of the agent.
3. **A failed run is a result.** An agent that skips the hard questions should not look better;
   report the runs without an answer next to every score.
4. **Check how the answer reads.** An answer can be right and still be misread, such as a
   [probability word](probability-phrases.md) or a [water term](water-terms.md).
