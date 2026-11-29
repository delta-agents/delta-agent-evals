# Continuous errors

For an answer that is a number: how far off it is, as the mean absolute error (MAE, `mae`) and the root mean squared error (RMSE, `rmse`), and how often it passes, within a tolerance (`percent_within_x`, swept with `each(...)`).

**Use case:** how deep will the water be at four places in Zutphen if dike ring 52 breaches? The agent does not answer for the last place.

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("errors"))
```

=== "Code"

    ```python
    --8<-- "examples/continuous_errors.py"
    ```

=== "Output"

    ```python exec="on" result="text"
    --8<-- "docs/show.py"
    print(results("continuous_errors", "errors", "hits"))
    ```
