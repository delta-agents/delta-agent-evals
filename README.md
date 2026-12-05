# delta-agent-evals

[![tests](https://github.com/delta-agents/delta-agent-evals/actions/workflows/tests.yaml/badge.svg)](https://github.com/delta-agents/delta-agent-evals/actions/workflows/tests.yaml)
[![docs](https://github.com/delta-agents/delta-agent-evals/actions/workflows/docs.yaml/badge.svg)](https://delta-agents.github.io/delta-agent-evals/)
[![Python](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-blue)](LICENSE)

**delta-agent-evals** evaluates the answers of artificial intelligence (AI) agents. Each evaluation has
a place in four: against a reference answer or against requirements, computed or judged. In every
place, a single function, `verify`, counts the results over all questions, runs and agents with the
metrics of [scores](https://github.com/nci/scores), built to verify water and weather models. The
questions run in [pydantic-evals](https://ai.pydantic.dev/evals/).

*Developed by [HKV lijn in water](https://www.hkv.nl) for [Delta Agents](https://delta-agents.nl).*

## Documentation

Explore the [documentation site](https://delta-agents.github.io/delta-agent-evals/), ordered by
these four places. Language models can read it via
[llms.txt](https://delta-agents.github.io/delta-agent-evals/llms.txt) and
[llms-full.txt](https://delta-agents.github.io/delta-agent-evals/llms-full.txt).
[notebooks/overstroomik_eval.ipynb](notebooks/overstroomik_eval.ipynb) evaluates real agents with and
without a tool: pass rate, error, consistency, tool calls, seconds and tokens per run.

## Example

Consider four questions on water depth after a dike breach and an agent that answers three. Here we
compute mean absolute error, root mean squared error, and the share within a tolerance:

```python
from pydantic_evals import Case, Dataset
from scores.continuous import mae, percent_within_x, rmse

from delta_agent_evals import each, verify

# the questions as text, with the reference answer: the water depth in metres
depths = {"fire station": 1.0, "town hall": 2.0, "school": 0.0, "pumping station": 4.0}
dataset = Dataset(
    name="depth",
    cases=[
        Case(inputs=f"If dike ring 52 breaches, how deep is the water at the {p}?", expected_output=d)
        for p, d in depths.items()
    ],
)


# the agent: here one with known answers, and none for the pumping station
async def agent(question: str) -> float | None:
    answers = {"fire station": 1.05, "town hall": 1.8, "school": 0.0}
    return next((d for p, d in answers.items() if p in question), None)


report = dataset.evaluate_sync(agent, progress=False)
errors = verify(None, mae, rmse).on(report)  # mae 0.083, rmse 0.119; the missing answer is left out
hits = verify(None, percent_within_x, threshold=each(0.1, 0.25, 0.5)).on(report)  # 67%, 100%, 100%
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/errors-dark.svg">
  <img alt="Per question the reference depth, the agent's answer and the error between them, with the band of a tolerance of 0.25 m" src="images/errors-light.svg">
</picture>

Answers can carry their own dimensions. Pass a map per lead time as a `Grid` to get the Fractions
Skill Score of `scores` at each lead time. Widening the window forgives a slightly offset map:

```python
from scores.spatial import fss_2d

from delta_agent_evals import each, verify

# maps: questions answered with a map per hour, as in examples/spatial_fss.py
fss = verify(
    None, fss_2d, event_threshold=0.5, window_size=each((1, 1), (3, 3)),
    spatial_dims=("y", "x"), preserve_dims=["lead_time"],
).on(maps)
fss["fss_2d"]  # per hour: 1.00, 0.75, 0.67 per 25 m pixel; 1.00, 0.92, 0.83 over 75 m
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/maps-dark.svg">
  <img alt="The reference and the answer map every hour, a window over both, and the Fractions Skill Score of each hour" src="images/maps-light.svg">
</picture>

## Features

- Apply any metric from `scores` to a pydantic-evals report through one entry point: `verify`, on
  the answers or on the result of any evaluator (`evaluator(name)`).
- Evaluate scalars (numbers, yes or no, probabilities) and multidimensional types: `Grid`,
  `Ensemble`, `Series`, or anything with `to_xarray()`.
- Count pass rates over all questions rather than averaging per question; count runs without an
  answer per agent.
- Score an agent's percentiles as an expert's on seed questions: statistical accuracy, information
  and weight of the classical model (`scores_extended`).
- Repeat a question to see how consistent an agent is; sweep options with `each(...)`.
- Compare agents side by side, with and without a tool, and test the difference with `scores`.
- Check reader interpretation: probability words like "likely" per reader (`PHRASES`) and water
  terms most laypeople misread (`Jargon`), also on live traffic.
- Get one `Verification`: an xarray Dataset, tidy table, and [Observable
  Plot](https://observablehq.com/plot/) figure; `verify(...)` is also a pydantic-evals report
  evaluator.

| Measure | Example | Use case |
|---|---|---|
| [Continuous errors](https://delta-agents.github.io/delta-agent-evals/reference/computed/continuous-errors/) | [continuous_errors.py](examples/continuous_errors.py) | How deep will the water be? |
| [Yes or no](https://delta-agents.github.io/delta-agent-evals/reference/computed/yes-or-no/) | [yes_or_no.py](examples/yes_or_no.py) | Will it flood? |
| [Maps](https://delta-agents.github.io/delta-agent-evals/reference/computed/maps/) | [spatial_fss.py](examples/spatial_fss.py) | Where is the water, every hour? |
| [Ensembles](https://delta-agents.github.io/delta-agent-evals/reference/computed/ensembles/) | [ensembles.py](examples/ensembles.py) | What will the water level be? |
| [Seed questions](https://delta-agents.github.io/delta-agent-evals/reference/computed/seed-questions/) | [seed_questions.py](examples/seed_questions.py) | Is the agent as sure as it should be? |
| [Comparing agents](https://delta-agents.github.io/delta-agent-evals/comparing-agents/) | [comparing_agents.py](examples/comparing_agents.py) | Better than without tools? |
| [Probability words](https://delta-agents.github.io/delta-agent-evals/reference/computed/probability-words/) | [probability_words.py](examples/probability_words.py) | How likely is it to flood? |
| [Judging the judge](https://delta-agents.github.io/delta-agent-evals/reference/judged/judging-the-judge/) | [judging_the_judge.py](examples/judging_the_judge.py) | Can the judge take the expert's place? |
| [Plain language](https://delta-agents.github.io/delta-agent-evals/requirements/computed/plain-language/) | [plain_language.py](examples/plain_language.py) | Do people understand the answer? |

## Installation

```bash
pip install git+https://github.com/delta-agents/delta-agent-evals
```

Or with [uv](https://docs.astral.sh/uv/) and the `plot` extra for figures:

```bash
uv add "delta-agent-evals[plot] @ git+https://github.com/delta-agents/delta-agent-evals"
```

## Getting help

Questions, bugs, or ideas? Open a [GitHub
issue](https://github.com/delta-agents/delta-agent-evals/issues).

## Development

[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

Read [Contributing](https://delta-agents.github.io/delta-agent-evals/contributing/) and
[CLAUDE.md](CLAUDE.md) for commands and conventions.

## Built on

delta-agent-evals relies on [scores](https://github.com/nci/scores) (Leeuwenburg et al. 2024,
<https://doi.org/10.21105/joss.06889>) for its metrics and
[pydantic-evals](https://ai.pydantic.dev/evals/) to run questions. What `scores` lacks, such as the
classical model of structured expert judgment (Cooke 1991; Rongen et al. 2024), is in
`scores_extended`, written as `scores` writes its own. Reader-interpretation checks draw
on Willems, Albers & Smeets (2020, <https://doi.org/10.22323/2.19020203>) and Venhuizen et al.
(2019, <https://doi.org/10.5194/hess-23-393-2019>).

## Licence

GNU General Public License (GPL) 3.0, [HKV lijn in water](https://www.hkv.nl). The
[docs/probability-phrases.md](docs/probability-phrases.md) figure is Creative Commons
Attribution-NonCommercial-NoDerivatives (CC BY-NC-ND) 4.0 by its authors.
