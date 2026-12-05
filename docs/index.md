# How good are an AI agent's answers?

delta-agent-evals evaluates the answers of an artificial intelligence (AI) agent. Each evaluation has
a place in four: against a reference answer or against requirements, computed or judged. The
questions run in [pydantic-evals](https://ai.pydantic.dev/evals/); the measures against a reference
come from [scores](https://github.com/nci/scores), built to verify water and weather models.

Developed for [Delta Agents](https://delta-agents.nl) by [HKV lijn in water](https://www.hkv.nl); it
works with any agent evaluated with pydantic-evals.

```python exec="on" html="true"
--8<-- "docs/show.py"
print(figure("quadrants"))
```

## Getting started

- [Installation](installation.md)
- Against a reference: [computed](reference/computed/index.md) or [judged](reference/judged/index.md)
- Against requirements: [computed](requirements/computed/index.md) or [judged](requirements/judged/index.md)

## User guide

- [How it works](how-it-works.md): the four places, and the steps of `verify`
- Background: [reading probability words](probability-phrases.md) and [reading water terms](water-terms.md)
- [API reference](api.md): the application programming interface (API), from the docstrings

## Questions and contributing

- [Contributing](contributing.md)

delta-agent-evals is licensed under the GNU General Public License (GPL) 3.0; questions and issues are welcome on
[GitHub](https://github.com/delta-agents/delta-agent-evals).
