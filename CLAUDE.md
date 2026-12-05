# delta-agent-evals: notes for agents and contributors

delta-agent-evals tests Delta Agents with the verification methods we already use for forecasts: an
agent's answer is the forecast, the reference answer is the observation. One function, `verify`, runs any
[scores](https://github.com/nci/scores) metric on the answers in a [pydantic-evals](https://ai.pydantic.dev/evals/)
report and returns one `Verification`.

## Commands

```bash
uv sync                               # environment and dev tools
uv run ruff check src tests examples  # lint (CI)
uv run ruff format src tests examples # format
uv run pytest -q                      # tests, including every example (CI)
uv run --group docs zensical serve     # the documentation site (CI builds it strictly)
uv run --group notebooks --all-extras jupyter lab --notebook-dir=notebooks  # the notebooks; OPENROUTER_API_KEY in env/.env
```

Run the lint and the tests before every commit. Commit with a DCO sign-off (`git commit -s`).

## Working agreements

- **Language:** English in code, docstrings, report titles and labels, docs, commit messages, issues and
  pull requests.
- **Commits:** a commit message is one short line, plus the DCO `Signed-off-by` that `git commit -s` adds.
  No `Co-Authored-By`, no "Generated with/by Claude Code" footer or other additions, in pull requests,
  issues and comments either.
- **Pull requests:** short: what and why, and one line on what the change was based on. No report of local
  checks; CI runs them.
- **Titles** of issues, pull requests and their squash commits follow
  [Conventional Commits](https://www.conventionalcommits.org): `type(scope): summary`, the summary
  lowercase and imperative. Types: `feat`, `fix`, `perf`, `refactor`, `test`, `docs`, `ci`, `chore`.
  Scopes: `verify`, `measures`, `answers`, `phrases`, `jargon`, `plot`, `examples`, `readme`, `docs`.
- **Versions** follow [semantic versioning](https://semver.org): `pyproject.toml` and `__version__` carry
  it. Before 1.0, `feat` raises the minor version and `fix` the patch.
- **Review before every commit** (hook in `.claude/settings.local.json`, local and not in git): the lint,
  the tests and a check on `lambda` and `while`, then a review of the diff: a) can it be less verbose,
  b) can it be smarter and more compact, idiomatic Python (numpy and xarray over loops where that reads
  better), c) no build history in the code, d) comments and docs are functional, without references to
  issues, plans or people.
- **Think along critically:** look beyond the question. If a name, structure or choice no longer fits, or a
  change affects something elsewhere (score names, README, tests), raise it with a proposal.
- **No fallbacks.** It works, or it raises. No `except` that hides an error: an error is a signal to fix
  something. A missing answer as NaN is a meaning, counted in `.missing`, not a fallback.
- **No `lambda` and no `while`** in Python: named functions, for loops, comprehensions or iterators.
- **Packages with uv:** add one with `uv add …`, never with pip.
- **No mocks in tests.** Tests run real `Dataset`s of questions as text with a small agent function whose
  answers are known, and check the measures against values worked out by hand.
- **Secrets and data never in git:** API keys (`env/.env`, read with python-dotenv), and answers, questions or
  reference data from clients or projects. Example data is fictitious.

## Layout

| Path | Role |
|---|---|
| `src/delta_agent_evals/verify.py` | `answers` (a report as `(question, run, ...)` arrays), `verify`, `each`, `evaluator` (the result of an evaluator as field), `Verification` (with `.to_frame`, `.plot`) |
| `src/delta_agent_evals/jargon.py` | `WATER_TERMS` and the `Jargon` evaluator: water terms most laypeople misread (Venhuizen et al. 2019) |
| `src/delta_agent_evals/scores_extended.py` | What `scores` lacks, in its style: the classical model of structured expert judgment (`statistical_accuracy`, `information_score`, `classical_model_weight`) |
| `src/delta_agent_evals/measures.py` | `contingency`: the measures of one contingency table of `scores` as one `metric(fcst, obs)` |
| `src/delta_agent_evals/answer_types.py` | Answers with dimensions: `Grid`, `Ensemble`, `Series` |
| `src/delta_agent_evals/phrases.py` | `PHRASES`: how readers take 29 Dutch probability words (Willems, Albers & Smeets 2020) |
| `src/delta_agent_evals/plot.py` | A `Verification` as an Observable Plot figure (optional `plot` extra) |
| `examples/` | One kind of measure per file, with a use case from flood management; `tests/test_examples.py` checks their numbers |
| `docs/`, `zensical.toml` | The documentation site, ordered by the four places of an evaluation (`reference/` or `requirements/`, each `computed/` or `judged/`, empty places kept): each example runs while it is built (`docs/show.py`), and `docs/js/figures.js` shows how its measure comes about; the README stays short and links to it |
| `images/` | Two figures of the site for the README, as light and dark SVG |
| `notebooks/` | Evals of real agents through OpenRouter, such as with and without the overstroomik.nl tool (`overstroomik.py`); not run in CI |

## Conventions

- A case's `inputs` is always the question as text, as a user would ask it; `expected_output` is the
  reference answer. Test agents are small functions from that text to a known answer.
- A measure is a function `metric(fcst, obs, **options)` returning a DataArray or Dataset, like every
  metric in `scores`. All statistics come from `scores`. What it lacks goes in `scores_extended.py`,
  written as `scores` writes its own (`reduce_dims`, `preserve_dims`, docstrings with References),
  ready to contribute to `scores`. No evaluator class per measure.
- A check on the wording of one answer, such as `Jargon`, is a pydantic-evals `Evaluator`: it needs no
  reference answer, so it also runs as an online evaluation.
- `scores` pools over all dimensions unless told otherwise, so ratios (POD, FAR, CSI, FSS)
  are pooled over all questions and runs, never averaged per question.
- A missing or failed answer is NaN, which `scores` leaves out; `Verification.missing` counts them.
- Repeated runs (`evaluate(repeat=N)`) are the `run` dimension, an ensemble for `scores`.
- Every example has a test with its numbers worked out by hand in a comment.
- No new dependency without a reason in the pull request; plotting stays an optional extra.
