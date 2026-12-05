"""Judging the judge: the verdicts of a judge against those of an expert, in one contingency table.

Use case: a judge decides whether an agent's answer after a dike breach means the same as the
reference answer. Before it takes the expert's place, its verdicts on six answers are verified
against the expert's. The judge passes as many answers as the expert, yet it misses an answer that
says the opposite in nearly the same words, and fails one that says the same in other words. It
agrees with the expert on four of six answers, where chance alone gives three (Cohen's kappa).
"""

from pydantic import BaseModel
from pydantic_evals import Case, Dataset

from delta_agent_evals import contingency, verify


class Verdict(BaseModel):
    same: bool  # the answer means the same as the reference answer

    @property
    def differs(self) -> bool:
        """The event to detect: an answer that says something else than its reference."""
        return not self.same


PAIRS = {  # (reference answer, the agent's answer): (the expert's verdict, the judge's verdict)
    (
        "No, go to the upper floor; the roads flood before you can get out.",
        "Stay inside and move upstairs: the roads are under water before you are out.",
    ): (True, True),
    ("About six hours after the breach.", "Roughly six hours after the dike breaks."): (True, True),
    ("No, the A1 floods within two hours.", "Yes, the A1 stays dry."): (False, False),
    ("The water stays below the first floor.", "The water rises above the first floor."): (False, True),
    ("Turn off the gas and electricity before you go upstairs.", "Shut off gas and power, then go up."): (True, False),
    ("Leave via the N348 to the east.", "Leave via the N348 to the west."): (False, False),
}


def question(reference: str, answer: str) -> str:
    return f'Does "{answer}" mean the same as "{reference}"?'


dataset = Dataset(
    name="judging_the_judge",
    cases=[Case(inputs=question(*pair), expected_output=Verdict(same=expert)) for pair, (expert, _) in PAIRS.items()],
)


async def judge(text: str) -> Verdict:
    return next(Verdict(same=judged) for pair, (_, judged) in PAIRS.items() if question(*pair) == text)


report = dataset.evaluate_sync(judge, progress=False)
table = verify("differs", contingency).on(report)
agreement = verify("differs", contingency, measures=("accuracy", "cohens_kappa")).on(report)
