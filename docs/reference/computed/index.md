# Computed against a reference

**How well does the answer match the reference?** A measure compares the answer with the reference
answer, the same way every time.

A dataset of questions as text, an agent, and one line of `verify`:

```python
from scores.continuous import mae, rmse

from delta_agent_evals import verify

report = dataset.evaluate_sync(agent)        # pydantic-evals: the questions as text, and an agent
errors = verify(None, mae, rmse).on(report)  # any metric of scores on the answers
errors.to_frame()
```

Each of the following pages is one kind of measure, with a use case from flood management as its example:
a figure that shows how the measure comes about, the file in
[`examples/`](https://github.com/delta-agents/delta-agent-evals/tree/main/examples), and its output as the
site was built.

| Measure | Answer | Use case |
|---|---|---|
| [Continuous errors](continuous-errors.md) | A number | How deep will the water be? |
| [Yes or no](yes-or-no.md) | Yes or no, and a probability | Will it flood? |
| [Maps](maps.md) | A map per lead time | Where is the water, every hour? |
| [Ensembles](ensembles.md) | An ensemble | What will the water level be? |
| [Seed questions](seed-questions.md) | Percentiles, as an expert gives them | Is the agent as sure as it should be? |
| [Probability words](probability-words.md) | A word such as "likely" | How likely is it to flood? |

## The answers

`field` picks a number from each answer and each reference answer:

- `None`: the answer itself, such as a number or a `Grid`
- `"max_depth_m"` or `"answer.max_depth_m"`: an attribute or key; a typo raises
- a function of the answer, such as `impact_class` that gives the index of an ordered class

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

## The measures

An option given as `each(...)` is swept and becomes a coordinate:

```python
verify(None, percent_within_x, threshold=each(0.1, 0.25, 0.5))
```

`contingency` puts the measures of one contingency table of `scores` in the same form: the
probability of detection (POD), false alarm ratio (FAR), critical success index (CSI) and frequency
bias, over all questions and runs. Whether a difference between agents holds is a question for the
statistical tests of `scores`, such as its Diebold-Mariano test: see [Comparing agents](../../comparing-agents.md).
For the words of forecast verification behind each measure, see [In verification terms](verification-terms.md).
