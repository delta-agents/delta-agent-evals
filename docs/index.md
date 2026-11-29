# How good are an AI agent's answers?

delta-agent-evals scores the answers of an artificial intelligence (AI) agent against reference
answers: how often they pass, how far off they are, how consistent they are over repeated runs, and
what a tool adds. The questions run in [pydantic-evals](https://ai.pydantic.dev/evals/); the numbers
come from [scores](https://github.com/nci/scores), built to verify water and weather models.

- Answers as a number, a yes or no, a probability, several values at once or a map per hour
- Pass rates counted over all questions together, not averaged per question
- Agents side by side: with and without a tool, or one model against another
- Whether people understand the answer: probability words and water jargon

Developed for [Delta Agents](https://delta-agents.nl) by [HKV lijn in water](https://www.hkv.nl); it
works with any agent evaluated with pydantic-evals.

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("steps"))
```

## Getting started

- [Installation](installation.md)
- [Example usage](example/index.md)

## User guide

- [How it works](how-it-works.md)
- Background: [reading probability words](probability-phrases.md) and [reading water terms](water-terms.md)
- [API reference](api.md): the application programming interface (API), from the docstrings

## Questions and contributing

- [Contributing](contributing.md)

delta-agent-evals is licensed under the GNU General Public License (GPL) 3.0; questions and issues are welcome on
[GitHub](https://github.com/delta-agents/delta-agent-evals).
