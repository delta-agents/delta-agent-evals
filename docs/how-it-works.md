# How it works

## Four places

Every evaluation of an answer has a place on the [Overview](index.md): against a reference answer
or against requirements, which need no reference answer and so also run on live traffic; computed,
the same result every time, or judged by a language model, an expert or a reader.

The places differ in how one answer is evaluated; the counting over questions, runs and agents is
the same in each. `verify` compares the answers with their references, and with `evaluator(name)` it
counts the result of any pydantic-evals evaluator, such as `Jargon` or a judge, against the
requirement that it passes:

```python
verify(evaluator("Jargon"), percent_within_x, threshold=0).on(report)  # the share of plain answers
```

## The steps of verify

pydantic-evals runs the questions; `verify` turns the answers into arrays; a metric of `scores` scores
them. For the words of forecast verification behind each score, see [In verification terms](verification-terms.md).

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("steps"))
```

```python
verify(field, *metrics, reference=None, **options).on(report)
```

### From answers to arrays

`field` picks what is verified in each answer and each reference answer:

- `None`: the answer itself, such as a number or a `Grid`
- `"max_depth_m"` or `"answer.max_depth_m"`: an attribute or key; a typo raises
- `lambda a: CLASSES.index(a.impact)`: any function of the answer, here an ordered class

`reference="floods"` picks another field in the reference answer, such as a probability against a
yes or no. A yes or no counts as 1 or 0. Anything with `to_xarray()` brings its own dimensions:

| Answer type | Dimensions | For |
|---|---|---|
| `Grid(lead_time, data)` | `lead_time, y, x` | A map per lead time; in a report it shows as shape, max and mean |
| `Ensemble(lead_time, members)` | `lead_time, member` | An ensemble per lead time |
| `Series(lead_time, values)` | `lead_time` | A value per lead time, such as an observed water level |

The answers become an array with a `question` and a `run` dimension. Repeated runs
(`evaluate(repeat=5)`) show how consistent an agent is. A missing or failed answer is NaN (not a
number), which `scores` leaves out; `.missing` counts these runs per agent.

### Metrics

A metric is any function `metric(fcst, obs, **options)`, as every metric in `scores` is. Options go
to every metric; an option given as `each(...)` is swept and becomes a coordinate:

```python
verify(None, percent_within_x, threshold=each(0.1, 0.25, 0.5))
```

All statistics come from `scores`; what `scores` does not have, delta-agent-evals does not compute. Only
`contingency` puts the measures of one contingency table of `scores` in the same form: the probability of
detection (POD), false alarm ratio (FAR), critical success index (CSI) and frequency bias, over all
questions and runs.

### The result

`.on(report)` returns a `Verification`: its `.data` is an xarray Dataset with a variable per measure,
`v["mae"]` one of them, `.to_frame()` a tidy table and `.plot()` an
[Observable Plot](https://observablehq.com/plot/) figure. Several reports go side by side along an
`agent` dimension:

```python
errors = verify(None, mae).on(agent=report, without_tools=baseline)
```

Whether a difference holds is a question for the statistical tests of `scores`, such as its
Diebold-Mariano test on the difference in error per question: see [Comparing agents](reference/computed/comparing-agents.md).

`verify(...)` is also a report evaluator of pydantic-evals:
`Dataset(..., report_evaluators=[verify("floods", contingency)])`. `Jargon` checks one answer at a
time and needs no reference answer: `Dataset(..., evaluators=[Jargon()])`, offline or on live traffic.

## Four things to keep in mind

1. **Count over all questions.** A pass rate is the passing answers over all questions together, not
   an average of rates per question, as `scores` does by default.
2. **Compare with a baseline.** A score means something next to another: a simple guess, the same
   language model without tools, or the previous version of the agent.
3. **A failed run is a result.** `scores` leaves a missing answer out, so an agent that skips the hard
   questions looks better; report `.missing` next to every score, or count a failed run as a fail.
4. **Check how the answer reads.** "Likely" is anywhere from 57% to 91% to the people who read it
   ([probability words](probability-phrases.md)), and only 13% of laypeople read "river basin" as a
   hydrologist does ([water terms](water-terms.md)).
