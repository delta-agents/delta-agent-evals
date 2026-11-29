"""The contingency measures of `scores` as one `metric(fcst, obs)`, in the same calling convention.

It goes straight into `verify(...)`, like any `scores` metric; it computes nothing that `scores` does not.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import scores.categorical
import xarray as xr

CONTINGENCY = ("probability_of_detection", "false_alarm_ratio", "critical_success_index", "frequency_bias")


def contingency(
    fcst: xr.DataArray, obs: xr.DataArray, *, measures: Iterable[str] = CONTINGENCY, **kwargs: Any
) -> xr.Dataset:
    """Yes/no answers: any measures of scores' `BinaryContingencyManager`, from one table over all questions and runs."""
    table = scores.categorical.BinaryContingencyManager(fcst, obs.broadcast_like(fcst)).transform(**kwargs)
    return xr.Dataset({m: getattr(table, m)() for m in measures})
