# Ensembles

For an answer with several values at once, an `Ensemble`: how good and how spread they are together, as the continuous ranked probability score (CRPS, `crps_for_ensemble`), how well they warn above a threshold (`brier_score_for_ensemble`), and whether the truth falls inside them as often as it should (`rank_histogram`). The CRPS weighs
error and spread in one number and can miss a bias that the rank histogram shows (Rongen et al.
2025, on [seed questions](seed-questions.md)).

**Use case:** what will the water level at the Zutphen gauge be in 6 hours? The agent answers with four members, three times.

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("ensemble"))
```

=== "Code"

    ```python
    --8<-- "examples/ensembles.py"
    ```

=== "Output"

    ```python exec="on" result="text"
    --8<-- "docs/show.py"
    print(results("ensembles", "crps", "brier", "ranks"))
    ```
