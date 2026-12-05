# Seed questions

For an answer as percentiles, as an expert gives it in structured expert judgment: a 5th, 50th and
95th percentile. Before the experts' estimates of what nobody has measured are used, they answer
seed questions whose answers are measured, and are scored on them (Cooke's classical model; Rongen
et al. 2024 and 2025 for floods). An agent can answer and be scored the same way:

- whether it is as sure as it should be: the measured values fall below the 5th percentile, between
  the 5th and 50th, between the 50th and 95th and above the 95th in 5, 45, 45 and 5% of the
  questions; `rank_histogram` counts them, with the percentiles as members (`ens_member_dim="percentile"`)
- how close and how narrow each percentile is: `quantile_score` (`alpha=0.05`, `0.5`, `0.95`)
- the classical model's own scores, from `scores_extended`, which holds what `scores` does not have
  in the style of `scores`: `statistical_accuracy`, the p-value of a chi-square test on those four
  shares; `information_score`, how narrow the percentiles are against a wide background range; and
  `classical_model_weight`, their product, 0 below a statistical accuracy of 0.05

**Use case:** before an agent estimates a water level nobody has measured, it answers ten seed
questions: the highest level at the Zutphen gauge in a past year. Like most experts, it is too sure
and estimates too low, and gets no weight.

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("seeds"))
```

=== "Code"

    ```python
    --8<-- "examples/seed_questions.py"
    ```

=== "Output"

    ```python exec="on" result="text"
    --8<-- "docs/show.py"
    print(results("seed_questions", "bins", "quantiles", "expert"))
    ```

Rongen, Morales-Nápoles and Kok (2024), [Using the classical model for structured expert judgment to
estimate extremes](https://doi.org/10.5194/hess-28-2831-2024), Hydrology and Earth System Sciences
28, 2831–2848. Rongen, Nane, Morales-Nápoles and Cooke (2025), [Continuous distributions and measures
of statistical accuracy for structured expert judgment](https://doi.org/10.1002/ffo2.70009), Futures
& Foresight Science 7, e70009.
