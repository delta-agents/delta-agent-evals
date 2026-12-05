"""Measures that `scores` does not have, written as `scores` writes its own.

Each is a `metric(fcst, obs, ...)` on xarray with `reduce_dims` and `preserve_dims`, built on the
functions of `scores` where it has them, so that it can move into `scores` as it is.

The classical model of structured expert judgment scores an expert's quantiles (such as the 5th,
50th and 95th percentile) on seed questions whose answers are measured: statistical accuracy
(whether the measured values fall between the quantiles as often as they should), information
(how narrow the quantiles are) and the expert's weight, their product above a cut-off.
"""

from __future__ import annotations

import numpy as np
import xarray as xr
from scipy.stats import chi2
from scores.probability import rank_histogram
from scores.processing import aggregate
from scores.typing import FlexibleDimensionTypes
from scores.utils import gather_dimensions


def _bin_probabilities(fcst: xr.DataArray, quantile_dim: str) -> xr.DataArray:
    """The probability of each bin between the quantile levels, the coordinate of `quantile_dim`, along `rank`."""
    levels = np.asarray(fcst[quantile_dim].values, dtype=float)
    if not ((levels > 0) & (levels < 1)).all() or (np.diff(levels) <= 0).any():
        raise ValueError(f"The coordinate {quantile_dim!r} needs increasing quantile levels in (0, 1), not {levels}")
    p = np.diff([0, *levels, 1])
    return xr.DataArray(p, dims="rank", coords={"rank": np.arange(1, len(p) + 1)})


def _relative_entropy(s: xr.DataArray, p: xr.DataArray, dim: str) -> xr.DataArray:
    """sum s ln(s / p) along `dim`, with 0 ln 0 = 0."""
    return xr.where(s > 0, s * np.log(s.where(s > 0) / p), 0).sum(dim).where(s.notnull().all(dim))


def statistical_accuracy(
    fcst: xr.DataArray,
    obs: xr.DataArray,
    quantile_dim: str,
    *,
    reduce_dims: FlexibleDimensionTypes | None = None,
    preserve_dims: FlexibleDimensionTypes | None = None,
) -> xr.DataArray:
    """
    Calculates the statistical accuracy (calibration score) of quantile forecasts in the classical
    model of structured expert judgment.

    The quantiles of each forecast case cut the line into bins, with probabilities that follow from
    the quantile levels: 0.05, 0.45, 0.45 and 0.05 for the 5th, 50th and 95th percentile. Over the
    N cases, ``s`` is the fraction of observations in each bin (the rank histogram, with the
    quantiles as members) and ``p`` the probabilities. Then 2 N I(s, p), with the relative entropy
    I(s, p) = sum s ln(s / p), is asymptotically chi-square distributed with as many degrees of
    freedom as there are quantiles. The statistical accuracy is its p-value: from 0 to 1, higher is
    better.

    Cases with a NaN in the forecast or observation are left out of N.

    Args:
        fcst: quantile forecasts, with the dimension ``quantile_dim`` and the quantile levels as its
            coordinate, in increasing order within (0, 1)
        obs: observations
        quantile_dim: name of the dimension in ``fcst`` that indexes the quantiles
        reduce_dims: Optionally specify which dimensions to pool the cases over. All other
            dimensions will be preserved. The default is to pool over all dimensions.
        preserve_dims: Optionally specify which dimensions to preserve. All other dimensions will
            be pooled. Only one of ``reduce_dims`` and ``preserve_dims`` can be supplied.

    Returns:
        xarray of statistical accuracy, between 0 and 1.

    Raises:
        ValueError
            if the quantile levels are not increasing within (0, 1).

    References:
        - Cooke, R. M. (1991). Experts in uncertainty: opinion and subjective probability in science.
            Oxford University Press.
        - Rongen, G., Morales-Nápoles, O. and Kok, M. (2024). Using the classical model for structured
            expert judgment to estimate extremes: a case study of discharges in the Meuse River.
            Hydrology and Earth System Sciences, 28, 2831-2848. https://doi.org/10.5194/hess-28-2831-2024
    """
    p = _bin_probabilities(fcst, quantile_dim)
    dims = gather_dimensions(
        fcst.dims,
        obs.dims,
        reduce_dims=reduce_dims,
        preserve_dims=preserve_dims,
        score_specific_fcst_dims=quantile_dim,
    )
    s = rank_histogram(fcst, obs, quantile_dim, reduce_dims=dims)
    n = (fcst.notnull().all(quantile_dim) & obs.notnull()).sum(dims)
    statistic = 2 * n * _relative_entropy(s, p, "rank")
    return xr.apply_ufunc(chi2.sf, statistic, p.size - 1)


def information_score(
    fcst: xr.DataArray,
    obs: xr.DataArray,
    quantile_dim: str,
    *,
    overshoot: float = 0.1,
    reduce_dims: FlexibleDimensionTypes | None = None,
    preserve_dims: FlexibleDimensionTypes | None = None,
) -> xr.DataArray:
    """
    Calculates the information score of quantile forecasts in the classical model of structured
    expert judgment: how narrow the quantiles are against a uniform background.

    For each forecast case, the background range runs from the lowest to the highest of its
    quantiles and the observation, widened by ``overshoot`` times its width on both sides. (The
    classical model shares this range among all experts on a question; here each forecast is
    scored on its own, as ``verify`` does per agent.) The
    information is the relative entropy of the forecast's bin probabilities ``p`` (0.05, 0.45,
    0.45 and 0.05 for the 5th, 50th and 95th percentile) against the fraction of the background
    range in each bin ``r``: sum p ln(p / r). It is 0 for quantiles as wide as the background and
    grows as they narrow; its mean over the cases is the score. The observation sets the range
    only; how close the quantiles are to it is the statistical accuracy.

    Args:
        fcst: quantile forecasts, with the dimension ``quantile_dim`` and the quantile levels as its
            coordinate, in increasing order within (0, 1)
        obs: observations
        quantile_dim: name of the dimension in ``fcst`` that indexes the quantiles
        overshoot: the share of the range added on both sides of the background range
        reduce_dims: Optionally specify which dimensions to average over. All other dimensions will
            be preserved. The default is to average over all dimensions.
        preserve_dims: Optionally specify which dimensions to preserve. All other dimensions will
            be averaged. Only one of ``reduce_dims`` and ``preserve_dims`` can be supplied.

    Returns:
        xarray of information scores, 0 or more.

    Raises:
        ValueError
            if the quantile levels are not increasing within (0, 1).

    References:
        - Cooke, R. M. (1991). Experts in uncertainty: opinion and subjective probability in science.
            Oxford University Press.
        - Rongen, G., Morales-Nápoles, O. and Kok, M. (2024). Using the classical model for structured
            expert judgment to estimate extremes: a case study of discharges in the Meuse River.
            Hydrology and Earth System Sciences, 28, 2831-2848. https://doi.org/10.5194/hess-28-2831-2024
    """
    p = _bin_probabilities(fcst, quantile_dim)
    dims = gather_dimensions(
        fcst.dims,
        obs.dims,
        reduce_dims=reduce_dims,
        preserve_dims=preserve_dims,
        score_specific_fcst_dims=quantile_dim,
    )
    low = np.fmin(fcst.min(quantile_dim), obs)
    high = np.fmax(fcst.max(quantile_dim), obs)
    margin = overshoot * (high - low)
    inner = fcst.drop_vars(quantile_dim).rename({quantile_dim: "rank"})
    edges = xr.concat([(low - margin).expand_dims("rank"), inner, (high + margin).expand_dims("rank")], dim="rank")
    r = edges.diff("rank").assign_coords(rank=p["rank"]) / (high - low + 2 * margin)
    return aggregate(_relative_entropy(p, r, "rank").where(fcst.notnull().all(quantile_dim)), reduce_dims=dims)


def classical_model_weight(
    fcst: xr.DataArray,
    obs: xr.DataArray,
    quantile_dim: str,
    *,
    cutoff: float = 0.05,
    overshoot: float = 0.1,
    reduce_dims: FlexibleDimensionTypes | None = None,
    preserve_dims: FlexibleDimensionTypes | None = None,
) -> xr.DataArray:
    """
    Calculates the weight of an expert in the classical model of structured expert judgment: the
    statistical accuracy times the information score, and 0 when the statistical accuracy is
    below ``cutoff``.

    Args:
        fcst: quantile forecasts, with the dimension ``quantile_dim`` and the quantile levels as its
            coordinate, in increasing order within (0, 1)
        obs: observations
        quantile_dim: name of the dimension in ``fcst`` that indexes the quantiles
        cutoff: the statistical accuracy below which an expert gets no weight
        overshoot: see :py:func:`information_score`
        reduce_dims: Optionally specify which dimensions to pool over. The default is all.
        preserve_dims: Optionally specify which dimensions to preserve, such as the experts. Only
            one of ``reduce_dims`` and ``preserve_dims`` can be supplied.

    Returns:
        xarray of weights, 0 or more; they are not normalised to sum to 1.

    References:
        - Cooke, R. M. (1991). Experts in uncertainty: opinion and subjective probability in science.
            Oxford University Press.
        - Rongen, G., Morales-Nápoles, O. and Kok, M. (2024). Using the classical model for structured
            expert judgment to estimate extremes: a case study of discharges in the Meuse River.
            Hydrology and Earth System Sciences, 28, 2831-2848. https://doi.org/10.5194/hess-28-2831-2024
    """
    dims = {"reduce_dims": reduce_dims, "preserve_dims": preserve_dims}
    accuracy = statistical_accuracy(fcst, obs, quantile_dim, **dims)
    information = information_score(fcst, obs, quantile_dim, overshoot=overshoot, **dims)
    return (accuracy * information).where(accuracy >= cutoff, 0).where(accuracy.notnull())
