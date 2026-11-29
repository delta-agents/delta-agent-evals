# Comparing agents

Is one agent really better than another, or is it chance? `.on(agent=..., without_tools=...)` puts both side by side, here with the mean absolute error (MAE), and the Diebold-Mariano test of `scores` (`scores.stats.statistical_tests.diebold_mariano`) says whether the difference in error per question holds.

**Use case:** is the agent with a flood model better than the same language model without tools, which can only guess the water depth?

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("compare"))
```

=== "Code"

    ```python
    --8<-- "examples/comparing_agents.py"
    ```

=== "Output"

    ```python exec="on" result="text"
    --8<-- "docs/show.py"
    print(results("comparing_agents", "errors", "test"))
    ```
