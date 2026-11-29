"""Comparing agents: two agents side by side, and the Diebold-Mariano test of `scores` on their errors.

Use case: is the agent with a flood model better than the same language model without tools, which
can only guess the water depth?
"""

from pydantic_evals import Case, Dataset
from scores.continuous import mae
from scores.stats.statistical_tests import diebold_mariano

from delta_agent_evals import verify

TRUTH = {"fire station": 1.0, "town hall": 2.0, "school": 0.0, "pumping station": 4.0}
ANSWERS = {"fire station": 1.05, "town hall": 1.8, "school": 0.0, "pumping station": 3.6}

dataset = Dataset(
    name="comparing_agents",
    cases=[
        Case(inputs=f"If dike ring 52 breaches, how deep is the water at the {p} in Zutphen?", expected_output=d)
        for p, d in TRUTH.items()
    ],
)


async def agent(question: str) -> float:
    return next(d for p, d in ANSWERS.items() if p in question)


async def without_tools(question: str) -> float:
    return 1.5  # a language model without the flood model guesses


runs = {
    "agent": dataset.evaluate_sync(agent, progress=False),
    "without_tools": dataset.evaluate_sync(without_tools, progress=False),
}
errors = verify(None, mae).on(**runs)
per_question = verify(None, mae, preserve_dims=["question"]).on(**runs)
# the difference in error per question, as one series of 1-step-ahead score differences for scores
d = per_question["mae"].sel(agent="agent") - per_question["mae"].sel(agent="without_tools")
test = diebold_mariano(
    d.expand_dims(pair=["agent - without_tools"]).assign_coords(h=("pair", [1])),
    "pair",
    "h",
    method="HLN",
    statistic_distribution="t",
)
