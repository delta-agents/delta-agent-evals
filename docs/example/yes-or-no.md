# Yes or no

For an answer that is yes or no: how often the agent says yes when it should (the probability of detection, POD), how often its yes is wrong (false alarm ratio, FAR), both together (critical success index, CSI) and whether it says yes too often (frequency bias), all from one table (`contingency`). How sure the agent is gets the Brier score (`brier_score`), against the yes or no of the reference (`reference="floods"`).

**Use case:** will four places in Zutphen flood if dike ring 52 breaches? The agent has a hit, a miss, a false alarm and another hit, and says how sure it is.

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("contingency"))
```

=== "Code"

    ```python
    --8<-- "examples/yes_or_no.py"
    ```

=== "Output"

    ```python exec="on" result="text"
    --8<-- "docs/show.py"
    print(results("yes_or_no", "table", "brier"))
    ```
