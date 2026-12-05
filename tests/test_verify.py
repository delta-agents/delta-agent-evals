"""verify on real Datasets of questions as text: repeated runs, failed runs, report evaluators and the result."""

import itertools
from collections import defaultdict
from dataclasses import dataclass

import pytest
from pydantic import BaseModel
from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import Evaluator, EvaluatorContext
from scores.continuous import mae, percent_within_x
from scores.probability import crps_for_ensemble

from delta_agent_evals import answers, each, evaluator, verify

QUESTIONS = {
    f"How deep is the water at {place} if dike ring 52 breaches?": depth
    for place, depth in [("the fire station", 1.0), ("the town hall", 2.0)]
}
DATASET = Dataset(name="depth", cases=[Case(inputs=q, expected_output=d) for q, d in QUESTIONS.items()])


def test_repeated_runs_are_an_ensemble():
    counter = defaultdict(itertools.count)

    async def wobbly(question: str) -> float:  # -0.1, 0 and +0.1 around the truth on three runs
        return QUESTIONS[question] + (next(counter[question]) - 1) * 0.1

    report = DATASET.evaluate_sync(wobbly, repeat=3, progress=False, max_concurrency=1)
    fcst, obs, missing = answers(report, None)
    assert dict(fcst.sizes) == {"question": 2, "run": 3} and dict(obs.sizes) == {"question": 2} and missing == 0
    # fair CRPS of {-0.1, 0, 0.1} around the truth: mean|x - y| = 0.2/3, spread term 0.8/12
    v = verify(None, crps_for_ensemble, ensemble_member_dim="run", method="fair").on(report)
    assert float(v["crps_for_ensemble"]) == pytest.approx(0.2 / 3 - 0.8 / 12)


def test_a_failed_run_is_a_missing_answer():
    async def flaky(question: str) -> float:
        if "town hall" in question:
            raise RuntimeError("the flood model did not answer")
        return 1.5

    v = verify(None, mae).on(DATASET.evaluate_sync(flaky, progress=False))
    assert v.missing == 1 and float(v["mae"]) == pytest.approx(0.5)

    async def steady(question: str) -> float:
        return 1.5

    # side by side, each agent keeps its own count
    runs = {a.__name__: DATASET.evaluate_sync(a, progress=False) for a in (flaky, steady)}
    assert verify(None, mae).on(**runs).missing.to_series().to_dict() == {"flaky": 1, "steady": 0}


@dataclass
class NotNegative(Evaluator):
    """A requirement for every answer: a water depth is never negative."""

    def evaluate(self, ctx: EvaluatorContext) -> bool:
        return ctx.output >= 0


@dataclass
class Closeness(Evaluator):
    """A score from 0 to 1 that stands in for a judge: 1 minus the error, at least 0."""

    def evaluate(self, ctx: EvaluatorContext) -> float:
        return max(0.0, 1 - abs(ctx.output - ctx.expected_output))


def test_evaluator_results_count_like_answers():
    ds = Dataset(name="depth", cases=DATASET.cases, evaluators=[NotNegative(), Closeness()])

    async def careless(question: str) -> float:  # 1.0 at the fire station, -0.5 at the town hall
        return 1.0 if "fire station" in question else -0.5

    async def flaky(question: str) -> float:
        if "town hall" in question:
            raise RuntimeError("the flood model did not answer")
        return 1.0

    runs = {a.__name__: ds.evaluate_sync(a, progress=False) for a in (careless, flaky)}
    passed = verify(evaluator("NotNegative"), percent_within_x, threshold=0).on(**runs)
    # careless passes 1 of 2; flaky passes the one question it answers, and its failed run is missing
    assert passed["percent_within_x"].values.tolist() == [50.0, 100.0]
    assert passed.missing.values.tolist() == [0, 1]
    # closeness 1 and 0 (2.5 m off) for careless: 1 short of a full score is 0 and 1, mae 0.5
    assert float(verify(evaluator("Closeness"), mae).on(runs["careless"])["mae"]) == pytest.approx(0.5)


def test_a_function_of_the_answer_as_field():
    class Answer(BaseModel):
        impact: str

    classes = ["none", "low", "medium", "high"]
    ds = Dataset(
        name="impact",
        cases=[
            Case(
                inputs="What is the impact on the A12 if dike ring 52 breaches?", expected_output=Answer(impact="high")
            )
        ],
    )

    async def agent(question: str) -> Answer:
        return Answer(impact="medium")

    def impact_class(answer: Answer) -> int:
        return classes.index(answer.impact)

    v = verify(impact_class, mae).on(ds.evaluate_sync(agent, progress=False))
    assert float(v["mae"]) == 1  # one class off


def test_report_evaluator_and_tidy_table():
    async def agent(question: str) -> float:
        return QUESTIONS[question] + 0.2

    ds = Dataset(name="depth", cases=DATASET.cases, report_evaluators=[verify(None, mae, preserve_dims=["question"])])
    report = ds.evaluate_sync(agent, progress=False)
    assert not report.report_evaluator_failures
    (table,) = report.analyses
    assert table.columns == ["question", "measure", "value"] and [r[2] for r in table.rows] == [0.2, 0.2]


def test_sweeps_and_agents_become_coordinates():
    async def a(question: str) -> float:
        return QUESTIONS[question] + 0.2

    async def b(question: str) -> float:
        return 0.0

    def shifted_mae(fcst, obs, offset, **options):
        return mae(fcst + offset, obs, **options)

    runs = {"a": DATASET.evaluate_sync(a, progress=False), "b": DATASET.evaluate_sync(b, progress=False)}
    v = verify(None, shifted_mae, offset=each(0.0, -0.2)).on(**runs)
    # a is 0.2 m too deep: no error once shifted back by 0.2; the coordinates come out sorted
    assert v["shifted_mae"].sel(agent="a").values.tolist() == pytest.approx([0.0, 0.2])
    assert v["offset"].values.tolist() == [-0.2, 0.0]
    assert list(v.to_frame().columns) == ["agent", "offset", "measure", "value"]


def test_a_typo_in_the_field_raises():
    async def agent(question: str) -> float:
        return 1.0

    with pytest.raises(AttributeError, match="max_dpeth_m"):
        verify("max_dpeth_m", mae).on(DATASET.evaluate_sync(agent, progress=False))


def test_reports_need_distinct_names():
    async def agent(question: str) -> float:
        return 1.0

    # two runs of the same task have the same report name: one would silently replace the other
    twice = [DATASET.evaluate_sync(agent, progress=False) for _ in range(2)]
    with pytest.raises(ValueError, match="distinct names"):
        verify(None, mae).on(*twice)
    assert verify(None, mae).on(first=twice[0], second=twice[1])["agent"].values.tolist() == ["first", "second"]


def test_plot_lines_per_lead_time(tmp_path):
    pytest.importorskip("pyobsplot")
    import spatial_fss

    path = tmp_path / "fss.html"
    spatial_fss.maps.plot(format="html", path=str(path), title="FSS of the breach map")
    svg = path.read_text()
    # one colour per window: both window sizes in the legend
    assert "FSS of the breach map" in svg and all(f">{w}<" in svg for w in ("(1, 1)", "(3, 3)"))


def test_figure_spec_has_tips():
    import spatial_fss

    from delta_agent_evals.plot import figure_spec

    df, marks, figure = figure_spec(spatial_fss.maps)
    # one measure, fss_2d, for 2 windows x 3 hours: lines and dots coloured per window, without facets
    assert len(df) == 6 and [name for name, _, _ in marks] == ["lineY", "dot"]
    assert marks[1][2]["tip"] and marks[1][2]["stroke"] == "window_size" and "marginRight" not in figure


def test_water_terms_where_they_are():
    from delta_agent_evals import water_terms

    text = "Downstream, the river basin floods; the Delta Programme has a river."
    # "river basin" wins over "river" inside it, "floods" is "flood" in the plural, "Delta" in capitals is a name
    spans = [(text[a:b], t.term) for a, b, t in water_terms(text)]
    assert spans == [("river basin", "river basin"), ("floods", "flood"), ("river", "river")]
