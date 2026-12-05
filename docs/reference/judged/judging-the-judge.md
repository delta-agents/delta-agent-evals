# Judging the judge

Before a judge, such as a language model behind `LLMJudge` of pydantic-evals, takes the place of an
expert, its verdicts are verified against the expert's: the judge's verdict is the forecast, the
expert's the observation. Its misses and false alarms come from one table (`contingency`), over
all answers at once: a judge that passes as many answers as the expert can still pass the wrong ones. How often the two agree counts for little: two who each pass half of
the answers at random already agree on half of them. Cohen's kappa (`cohens_kappa`) counts only the
agreement beyond that.

**Use case:** does an agent's answer after a dike breach mean the same as the reference answer? The
judge misses an answer that says the opposite in nearly the same words, and fails one that says the
same in other words.

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("verdicts"))
```

=== "Code"

    ```python
    --8<-- "examples/judging_the_judge.py"
    ```

=== "Output"

    ```python exec="on" result="text"
    --8<-- "docs/show.py"
    print(results("judging_the_judge", "table", "agreement"))
    ```
