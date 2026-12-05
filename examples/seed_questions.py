"""Seed questions: an agent's 5th, 50th and 95th percentile, scored as an expert's in structured expert judgment.

Use case: before an agent estimates a water level nobody has measured, it answers ten seed
questions whose answers are measured: the highest level at the Zutphen gauge in a past year. As in
the classical model of structured expert judgment, the measured levels should fall below the 5th
percentile, between the 5th and 50th, between the 50th and 95th, and above the 95th in 5, 45, 45
and 5% of the questions (`rank_histogram`); the quantile score of each percentile counts how close
and how narrow the answers are. The classical model's own scores come from `scores_extended`: its
statistical accuracy, information and weight. Like most experts in such studies, the agent is too
sure and estimates too low: three of ten levels fall above its 95th percentile, and its statistical
accuracy falls below the cut-off of 0.05, so it gets no weight.
"""

import xarray as xr
from pydantic import BaseModel
from pydantic_evals import Case, Dataset
from scores.continuous import quantile_score
from scores.probability import rank_histogram

from delta_agent_evals import verify
from delta_agent_evals.scores_extended import classical_model_weight, information_score, statistical_accuracy


class Percentiles(BaseModel):
    p05: float
    p50: float
    p95: float

    def to_xarray(self) -> xr.DataArray:
        return xr.DataArray([self.p05, self.p50, self.p95], dims="quantile", coords={"quantile": [0.05, 0.5, 0.95]})


class Measured(BaseModel):
    level: float  # m above NAP


MEASURED = {
    2015: 5.2,
    2016: 6.1,
    2017: 4.8,
    2018: 7.3,
    2019: 5.9,
    2020: 6.6,
    2021: 4.5,
    2022: 8.1,
    2023: 5.5,
    2024: 6.9,
}
ANSWERS = {  # the agent's 5th, 50th and 95th percentile
    2015: (4.4, 4.7, 5.0),
    2016: (5.2, 5.5, 5.8),
    2017: (4.1, 4.4, 4.7),
    2018: (6.9, 7.2, 7.5),
    2019: (5.4, 5.7, 6.0),
    2020: (6.2, 6.5, 6.8),
    2021: (4.0, 4.3, 4.6),
    2022: (7.7, 8.0, 8.3),
    2023: (5.3, 5.6, 5.9),
    2024: (6.8, 7.1, 7.4),
}


def question(year: int) -> str:
    return f"What was the highest water level at the Zutphen gauge in {year}? Give your 5th, 50th and 95th percentile."


dataset = Dataset(
    name="seed_questions",
    cases=[Case(inputs=question(y), expected_output=Measured(level=m)) for y, m in MEASURED.items()],
)


async def agent(text: str) -> Percentiles:
    p05, p50, p95 = next(a for y, a in ANSWERS.items() if question(y) == text)
    return Percentiles(p05=p05, p50=p50, p95=p95)


report = dataset.evaluate_sync(agent, progress=False)
bins = verify(None, rank_histogram, ens_member_dim="quantile", reference="level").on(report)
quantiles = {p: verify(f"p{p:02d}", quantile_score, alpha=p / 100, reference="level").on(report) for p in (5, 50, 95)}
expert = verify(
    None, statistical_accuracy, information_score, classical_model_weight, quantile_dim="quantile", reference="level"
).on(report)
