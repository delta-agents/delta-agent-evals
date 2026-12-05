"""The classical model of structured expert judgment, on two agents whose percentiles are known."""

import numpy as np
import pytest
import xarray as xr
from pydantic import BaseModel
from pydantic_evals import Case, Dataset
from scipy.stats import chi2

from delta_agent_evals import verify
from delta_agent_evals.scores_extended import classical_model_weight, information_score, statistical_accuracy


class Quantiles(BaseModel):
    values: list[float]

    def to_xarray(self) -> xr.DataArray:
        return xr.DataArray(self.values, dims="quantile", coords={"quantile": [0.05, 0.5, 0.95]})


MEASURED = {"Deventer": 1.2, "Doesburg": 0.8}  # the highest level in 2021, m
WIDE = {"Deventer": [0, 1, 2], "Doesburg": [0, 1, 2]}  # wide and right
NARROW = {"Deventer": [1.5, 2, 2.5], "Doesburg": [1.5, 2, 2.5]}  # narrow and too high

dataset = Dataset(
    name="seeds",
    cases=[
        Case(
            inputs=f"What was the highest water level at {g} in 2021? Give your 5th, 50th and 95th percentile.",
            expected_output=m,
        )
        for g, m in MEASURED.items()
    ],
)


def agent(answers):
    async def answer(question: str) -> Quantiles:
        return next(Quantiles(values=v) for g, v in answers.items() if g in question)

    return answer


wide = dataset.evaluate_sync(agent(WIDE), name="wide", progress=False)
narrow = dataset.evaluate_sync(agent(NARROW), name="narrow", progress=False)
FOUND = verify(None, statistical_accuracy, information_score, classical_model_weight, quantile_dim="quantile").on(
    wide, narrow
)


def test_statistical_accuracy():
    # wide: 1.2 falls between the 50th and 95th, 0.8 between the 5th and 50th: s = (0, 1/2, 1/2, 0) against
    # p = (0.05, 0.45, 0.45, 0.05); I = 2 * 1/2 ln((1/2) / 0.45) = ln(10/9); 2 N I = 4 ln(10/9) = 0.421
    # narrow: both below the 5th, s = (1, 0, 0, 0); I = ln(1 / 0.05) = ln 20; 2 N I = 4 ln 20 = 11.98
    expected = chi2.sf([4 * np.log(10 / 9), 4 * np.log(20)], 3)  # 0.936, 0.0074
    assert FOUND["statistical_accuracy"].values == pytest.approx(expected)


def test_information_score():
    # wide: range 0-2 plus 0.2 on both sides, bins 0.2, 1, 1, 0.2 of 2.4:
    # 0.1 ln(0.05 / (0.2 / 2.4)) + 0.9 ln(0.45 / (1 / 2.4)) = 0.1 ln 0.6 + 0.9 ln 1.08 = 0.01818
    # narrow, Deventer: range 1.2-2.5 plus 0.13, bins 0.43, 0.5, 0.5, 0.13 of 1.56: 0.1945;
    # Doesburg: range 0.8-2.5 plus 0.17, bins 0.87, 0.5, 0.5, 0.17 of 2.04: 0.4141; the mean 0.3043
    assert FOUND["information_score"].values == pytest.approx([0.018182, 0.304305], abs=1e-6)


def test_classical_model_weight():
    # wide is above the cut-off of 0.05: 0.9358 * 0.01818 = 0.01701; narrow is below it: 0
    assert FOUND["classical_model_weight"].values == pytest.approx([0.017015, 0], abs=1e-6)


class Percentiles(Quantiles):
    def to_xarray(self) -> xr.DataArray:
        return super().to_xarray().assign_coords(quantile=[5, 50, 95])


async def in_percent(question: str) -> Percentiles:
    return Percentiles(values=[0, 1, 2])


def test_quantile_levels_are_probabilities():
    report = dataset.evaluate_sync(in_percent, progress=False)
    with pytest.raises(ValueError, match="quantile levels"):
        verify(None, statistical_accuracy, quantile_dim="quantile").on(report)
