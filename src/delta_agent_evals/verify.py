"""Any `scores` metric on the answers in a pydantic-evals report.

The answers and the reference answers of a report become two xarray arrays with a `question` and
a `run` dimension (and the answer's own dimensions, such as `lead_time`, `y`, `x`). A missing or
failed answer is NaN, which `scores` leaves out. Every metric of `scores` takes `(fcst, obs, ...)`
and pools over all dimensions unless told otherwise, so ratios such as POD or FSS are pooled over
all questions, never averaged per question.
"""

from __future__ import annotations

import itertools
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Self

import numpy as np
import pandas as pd
import xarray as xr
from pydantic_evals.evaluators.report_evaluator import ReportEvaluator, ReportEvaluatorContext
from pydantic_evals.reporting import EvaluationReport, ReportCase
from pydantic_evals.reporting.analyses import ReportAnalysis, ScalarResult, TableResult


class evaluator(str):
    """The result of an evaluator in each case, by its name: `evaluator("Jargon")`.

    A pass is 1 and a fail 0, a score its number; a case without the result, such as a failed run
    or a failed evaluator, is NaN. Its reference is the requirement, 1 (a pass or a full score)
    unless `reference` says otherwise.
    """


Field = str | Callable[[Any], Any] | None
"""A dotted path into the answer (`"answer.max_depth_m"`), a function of the answer, `evaluator(name)`,
or None for the answer itself."""
Reference = Field | float
"""A field of the reference answer, or one number for every question, such as a requirement."""


def _value(answer: Any, path: Field) -> xr.DataArray:
    """The field of one answer: a number, a bool as 0/1, or anything with `to_xarray()`; NaN when there is none.

    A dict may leave a key out; an attribute the answer does not have is a typo in the path and raises.
    """
    if answer is not None and callable(path):
        answer = path(answer)
    elif answer is not None and path is not None:
        for part in path.split("."):
            if answer is None:
                break
            answer = answer.get(part) if isinstance(answer, dict) else getattr(answer, part)
    if hasattr(answer, "to_xarray"):
        return answer.to_xarray().astype(float)
    return xr.DataArray(np.nan if answer is None else float(answer))


def _result(case: Any, name: str) -> Any:
    """The value of an evaluator's assertion or score in one case; None for a failed run or evaluator."""
    found = {**case.scores, **case.assertions}.get(name) if isinstance(case, ReportCase) else None
    return found and found.value


def answers(
    report: EvaluationReport, path: Field, reference: Reference = None
) -> tuple[xr.DataArray, xr.DataArray, int]:
    """The answers as `(question, run, ...)`, the references as `(question, ...)`, and the number of runs without an answer.

    `reference` is the path into the reference answer when it differs from `path`, or one number for
    every question, such as a requirement. Repeated runs (`evaluate(repeat=N)`) share a question; a
    failed run is NaN.
    """
    judged = isinstance(path, evaluator)
    if reference is None and judged:
        reference = 1.0
    runs: dict[str, list[Any]] = defaultdict(list)
    for c in [*report.cases, *report.failures]:
        runs[c.source_case_name or c.name].append(c)
    fcst, obs = [], []
    for cases in runs.values():
        ref = (
            xr.DataArray(float(reference))
            if isinstance(reference, int | float)
            else _value(cases[0].expected_output, path if reference is None else reference)
        )
        out = [
            (_value(_result(c, path), None) if judged else _value(getattr(c, "output", None), path)).broadcast_like(ref)
            for c in cases
        ]
        fcst.append(xr.concat(xr.broadcast(*out), dim=pd.RangeIndex(len(out), name="run")))
        obs.append(ref)
    questions = pd.Index(list(runs), name="question")
    fcst_da = xr.concat(xr.broadcast(*fcst), dim=questions, join="outer")  # a missing answer is NaN in every dimension
    missing = int(fcst_da.isnull().all([d for d in fcst_da.dims if d not in ("question", "run")]).sum())
    return fcst_da, xr.concat(obs, dim=questions), missing


class each(tuple):
    """Sweep an option: `event_threshold=each(0.1, 0.5)` computes both and adds an `event_threshold` coordinate.

    Several sweeps give every combination; the coordinates come out sorted.
    """

    def __new__(cls, *values: Any) -> Self:
        return super().__new__(cls, values)


@dataclass
class Verification:
    """The measures of one field: an xarray Dataset with a coordinate per agent, swept option or kept dimension."""

    data: xr.Dataset
    missing: xr.DataArray
    """Runs without an answer, per agent, left out of every measure."""

    def __getitem__(self, measure: str) -> xr.DataArray:
        return self.data[measure]

    def to_frame(self) -> pd.DataFrame:
        """A tidy table: one row per measure and coordinate."""
        return pd.concat([_frame(self.data[m], str(m)) for m in self.data], ignore_index=True)

    def plot(self, x: str | None = None, **options: Any) -> Any:
        """An Observable Plot figure (needs the `plot` extra); see `delta_agent_evals.plot.plot`."""
        from .plot import plot

        return plot(self, x, **options)

    def to_analysis(self, title: str) -> ReportAnalysis:
        """A pydantic-evals analysis: one number, or the tidy table."""
        df = self.to_frame()
        note = f"{int(self.missing.sum())} runs without an answer left out"
        if len(df) == 1:
            return ScalarResult(title=title, value=round(float(df.value[0]), 4), description=note)
        rows = df.round(4).astype(object).where(df.notna(), None).values.tolist()
        return TableResult(title=title, description=note, columns=list(df.columns), rows=rows)


def _frame(da: xr.DataArray, name: str) -> pd.DataFrame:
    if not da.dims:
        return pd.DataFrame({"measure": [name], "value": [float(da)]})
    df = da.to_dataframe(name="value").reset_index()[[*da.dims, "value"]]
    return df.assign(measure=name)[[*da.dims, "measure", "value"]]


@dataclass(repr=False)
class Verify(ReportEvaluator):
    """`scores` metrics on one field of the answers; build it with `verify(...)`."""

    field: Field
    metrics: tuple[Callable[..., Any], ...]
    options: dict[str, Any] = field(default_factory=dict)
    reference: Reference = None

    def on(self, *reports: EvaluationReport, **named: EvaluationReport) -> Verification:
        """Verify one report, or several side by side along an `agent` dimension (named, or by report name)."""
        names = [r.name for r in reports] + list(named)
        if not names or len(set(names)) < len(names):
            raise ValueError(f"Needs reports with distinct names, not {names}: name them, .on(a=..., b=...)")
        named = {r.name: r for r in reports} | named
        results = {name: self._one(r) for name, r in named.items()}
        agents = pd.Index(list(named), name="agent")
        data = xr.concat([d for d, _ in results.values()], dim=agents)
        missing = xr.DataArray([m for _, m in results.values()], coords=[agents])
        if len(named) == 1:
            data, missing = data.squeeze("agent", drop=True), missing.squeeze("agent", drop=True)
        return Verification(data, missing)

    def _one(self, report: EvaluationReport) -> tuple[xr.Dataset, int]:
        fcst, obs, missing = answers(report, self.field, self.reference)
        swept = {k: v for k, v in self.options.items() if isinstance(v, each)}
        fixed = {k: v for k, v in self.options.items() if k not in swept}
        results = [
            xr.merge([_dataset(m(fcst, obs, **fixed, **dict(zip(swept, combo))), m) for m in self.metrics]).expand_dims(
                {k: _coordinate(v) for k, v in zip(swept, combo)}
            )
            for combo in itertools.product(*swept.values())
        ]
        return (xr.combine_by_coords(results) if swept else results[0]), missing

    def evaluate(self, ctx: ReportEvaluatorContext) -> ReportAnalysis:
        return self.on(ctx.report).to_analysis(f"{_name(self.field)}: {', '.join(map(_name, self.metrics))}")


def _coordinate(value: Any) -> Any:
    """One value of a sweep as a coordinate; a tuple, such as a window of (3, 3), stays one value."""
    return pd.Index([value], dtype=object, tupleize_cols=False) if isinstance(value, tuple) else [value]


def _name(f: Any) -> str:
    return f if isinstance(f, str) else getattr(f, "__name__", "answer" if f is None else repr(f))


def _dataset(result: xr.DataArray | xr.Dataset, metric: Callable[..., Any]) -> xr.Dataset:
    return result if isinstance(result, xr.Dataset) else result.to_dataset(name=_name(metric))


def verify(field: Field, *metrics: Callable[..., Any], reference: Reference = None, **options: Any) -> Verify:
    """Verify one field of the answers with any `scores` metrics.

    `verify("max_depth_m", mae, rmse).on(report)`; options go to every metric, and an option given
    as `each(...)` is swept. Use it as a report evaluator too: `report_evaluators=[verify(...)]`.
    The share of passes of an evaluator, over all questions and runs:
    `verify(evaluator("Jargon"), percent_within_x, threshold=0)`.
    """
    return Verify(field, metrics, options, reference)
