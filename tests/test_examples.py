"""The examples are the documentation: their numbers, worked out by hand."""

import re
import runpy
from pathlib import Path

import comparing_agents
import continuous_errors
import ensembles
import judging_the_judge
import numpy as np
import plain_language
import probability_words
import pytest
import seed_questions
import spatial_fss
import yes_or_no

from delta_agent_evals import PHRASES, WATER_TERMS

DOCS = Path(__file__).parents[1] / "docs"
README = Path(__file__).parents[1] / "README.md"


def values(v, measure):
    return v[measure].values.tolist()


def test_continuous_errors():
    # errors 0.05, 0.2, 0 on three answers; the fourth question has none
    assert float(continuous_errors.errors["mae"]) == pytest.approx(0.25 / 3)
    assert float(continuous_errors.errors["rmse"]) == pytest.approx(((0.05**2 + 0.2**2) / 3) ** 0.5)
    assert continuous_errors.errors.missing == 1
    # of the three answers, 2, 3 and 3 are within 0.1, 0.25 and 0.5 m; the missing one is left out
    assert values(continuous_errors.hits, "percent_within_x") == pytest.approx([200 / 3, 100, 100])


def test_yes_or_no():
    table = yes_or_no.table.data
    assert float(table.probability_of_detection) == pytest.approx(2 / 3)  # 2 hits, 1 miss
    assert float(table.false_alarm_ratio) == pytest.approx(1 / 3)  # 1 false alarm of 3 warnings
    # P(yes) = 0.9, 0.4, 0.7, 1.0 against 1, 1, 0, 1
    assert float(yes_or_no.brier["brier_score"]) == pytest.approx((0.01 + 0.36 + 0.49 + 0) / 4)


def test_spatial_fss():
    # reference wet columns 0-1, 0-3, 0-5; the agent's 0-1, 1-4, 2-7
    fss = spatial_fss.maps["fss_2d"]
    assert spatial_fss.maps["window_size"].values.tolist() == [(1, 1), (3, 3)]
    # per pixel, FSS = 1 - mismatches / (wet in answer + wet in reference), per row of the polder:
    # 1 - 0/4 = 1, 1 - 2/8 = 0.75, 1 - 4/12 = 0.667
    assert fss.isel(window_size=0).values.tolist() == pytest.approx([1, 0.75, 2 / 3])
    # over 3 x 3 pixels the fractions of wet columns in the 8 windows (centred on columns 1-8) are compared:
    # at 16:00 reference 3,3,2,1,0,0,0,0 and answer 2,3,3,2,1,0,0,0 thirds -> 1 - 4 / (23 + 27) = 0.92;
    # at 17:00 reference 3,3,3,3,2,1,0,0 and answer 1,2,3,3,3,3,2,1 thirds -> 1 - 15 / (41 + 46) = 0.828
    assert fss.isel(window_size=1).values.tolist() == pytest.approx([1, 1 - 4 / 50, 1 - 15 / 87])


def test_ensembles():
    # fair CRPS = mean|x - y| - sum_{i != j} |x_i - x_j| / (2 M (M - 1)) per question, then the mean
    assert float(ensembles.crps["crps_for_ensemble"]) == pytest.approx((1 / 6 + 0.1 + 0.8) / 3)
    # fair Brier of i of m = 4 members above 1.5 m against event y: (i/m - y)^2 - i (m - i) / (m^2 (m - 1));
    # i = 2, 1, 4 against y = 1, 0, 0: 0.25 - 4/48 = 1/6, 0.0625 - 3/48 = 0, 1 - 0 = 1
    brier = values(ensembles.brier, "brier_score_for_ensemble")
    assert brier == pytest.approx([(1 / 6 + 0 + 1) / 3])  # one per threshold

    # without an answer at 12:00 that question is left out
    async def no_answer_at_noon(question: str):
        if "12:00" in question:
            raise RuntimeError("no ensemble")
        return await ensembles.agent(question)

    report = ensembles.dataset.evaluate_sync(no_answer_at_noon, progress=False)
    brier = ensembles.above_alarm.on(report)
    assert int(brier.missing) == 1 and values(brier, "brier_score_for_ensemble") == pytest.approx([(1 / 6 + 0) / 2])
    # members below the observation: 2, 3, 0 -> ranks 3, 4, 1 of 5
    assert values(ensembles.ranks, "rank_histogram") == pytest.approx([1 / 3, 0, 1 / 3, 1 / 3, 0])


def test_seed_questions():
    # measured minus the 50th percentile: 0.5, 0.6, 0.4 above the 95th (+0.3); 0.1, 0.2, 0.1, 0.2, 0.1
    # between the 50th and 95th; -0.1, -0.2 between the 5th and 50th; none below the 5th (-0.3)
    assert values(seed_questions.bins, "rank_histogram") == pytest.approx([0, 0.2, 0.5, 0.3])
    # quantile score of level a: a (y - q) when y >= q, else (1 - a) (q - y); per percentile the mean of ten
    # 5th: 0.05 * sum(d + 0.3) = 0.05 * (1.9 + 3); 50th: 0.5 * sum|d| = 0.5 * 2.5
    # 95th: 0.95 * (0.2 + 0.3 + 0.1) above it, 0.05 * (0.2 + 0.1 + 0.2 + 0.1 + 0.2 + 0.4 + 0.5) below it
    found = [float(seed_questions.quantiles[p]["quantile_score"]) for p in (5, 50, 95)]
    assert found == pytest.approx([0.0245, 0.125, 0.0655])
    # statistical accuracy: 2 N I(s, p) with s = (0, 0.2, 0.5, 0.3), p = (0.05, 0.45, 0.45, 0.05), N = 10,
    # 0.2 ln(0.2 / 0.45) + 0.5 ln(0.5 / 0.45) + 0.3 ln(0.3 / 0.05) = 0.428, so 2 N I = 8.56;
    # P(chi-square with 3 degrees of freedom > 8.56) = 0.036, below the cut-off of 0.05: weight 0
    expert = seed_questions.expert
    assert float(expert["statistical_accuracy"]) == pytest.approx(0.0357, abs=1e-4)
    assert float(expert["classical_model_weight"]) == 0
    # information, sum p ln(p / r) with p = (0.05, 0.45, 0.45, 0.05) and r the bins' share of the background:
    # inside the 0.6 m band, bins 0.06, 0.3, 0.3, 0.06 of 0.72: 0.1 ln 0.6 + 0.9 ln 1.08 = 0.01818, 7 times;
    # e = 0.2, 0.3, 0.1 m above it, bins 0.1 (0.6 + e), 0.3, 0.3, e + 0.1 (0.6 + e) of 1.2 (0.6 + e):
    # 0.2145, 0.3098, 0.1126; the mean of ten (7 * 0.01818 + 0.6368) / 10 = 0.07641
    assert float(expert["information_score"]) == pytest.approx(0.076407, abs=1e-6)


def test_comparing_agents():
    assert values(comparing_agents.errors, "mae") == pytest.approx([0.65 / 4, 5 / 4])
    # per question the agent's error minus the guess's: 0.05 - 0.5, 0.2 - 0.5, 0 - 1.5, 0.4 - 2.5
    d = np.array([-0.45, -0.3, -1.5, -2.1])
    # Diebold-Mariano for 1-step differences: mean / sqrt(variance / n), times sqrt((n - 1) / n) (Harvey et al.)
    statistic = d.mean() / np.sqrt(d.var() / 4) * np.sqrt(3 / 4)
    test = comparing_agents.test.squeeze()
    assert float(test["mean"]) == pytest.approx(d.mean()) and float(test["dm_test_stat"]) == pytest.approx(statistic)
    # with four questions the 95% interval of the mean difference, from Student's t, still holds 0
    assert float(test["ci_lower"]) < 0 < float(test["ci_upper"])


def test_probability_words():
    assert PHRASES["waarschijnlijk"] is PHRASES["likely"]
    # likely, possible, unlikely, very likely against floods, floods, dry, floods; Brier = mean (p - outcome)^2
    low = ((0.57 - 1) ** 2 + (0.22 - 1) ** 2 + 0.03**2 + (0.70 - 1) ** 2) / 4
    mean = ((0.75 - 1) ** 2 + (0.47 - 1) ** 2 + 0.16**2 + (0.86 - 1) ** 2) / 4
    high = ((0.91 - 1) ** 2 + (0.70 - 1) ** 2 + 0.36**2 + (0.95 - 1) ** 2) / 4
    assert values(probability_words.brier, "brier_score") == pytest.approx([low, mean, high])
    assert probability_words.brier.missing == 1  # "fifty-fifty" is not one of the 29 words


def test_phrase_table_in_the_docs_matches_phrases():
    rows = re.findall(
        r"^\| ([a-z ]+) \| ([a-z ]+) \| (\d+) \| (\d+)–(\d+) \|$",
        (DOCS / "probability-phrases.md").read_text(),
        re.MULTILINE,
    )
    assert [(d, e, int(m), int(lo), int(hi)) for d, e, m, lo, hi in rows] == list(dict.fromkeys(PHRASES.values()))


def test_plain_language():
    flagged = {
        name: [c.assertions["Jargon"].reason for c in report.cases if not c.assertions["Jargon"].value]
        for name, report in plain_language.reports.items()
    }
    # Table B1: discharge, river basin and groundwater are read as hydrologists do by 45%, 13% and 36% of laypeople;
    # "downstream" (58%) passes, and "river" inside "river basin" is not counted twice
    assert [r.split(":")[0] for r in flagged["hydrologist"]] == ['"discharge"', '"river basin"', '"groundwater"']
    assert flagged["plain"] == []
    # hydrologist: 0 of 3 answers pass; plain: 3 of 3, so 0% and 100%
    assert plain_language.plain_answers["percent_within_x"].values.tolist() == [0.0, 100.0]


def test_water_terms_in_the_docs_match():
    text = (DOCS / "water-terms.md").read_text()
    rows = re.findall(r"^\| ([a-z ]+) \| ([^|]+) \| (\d+)% \| (\d+)% \|$", text, re.MULTILINE)
    assert [(t, m, int(e), int(lay)) for t, m, e, lay in rows] == list(WATER_TERMS.values())


def test_the_example_in_the_readme(tmp_path):
    example = tmp_path / "readme.py"
    example.write_text(re.search(r"```python\n(.*?)```", README.read_text(), re.DOTALL).group(1))
    found = runpy.run_path(str(example))
    # errors 0.05, 0.2 and 0 on three answers; the pumping station has none
    assert float(found["errors"]["mae"]) == pytest.approx(0.25 / 3) and int(found["errors"].missing) == 1
    assert float(found["errors"]["rmse"]) == pytest.approx(((0.05**2 + 0.2**2) / 3) ** 0.5)
    # 2, 3 and 3 of the three answers are within 0.1, 0.25 and 0.5 m
    assert values(found["hits"], "percent_within_x") == pytest.approx([200 / 3, 100, 100])


def test_judging_the_judge():
    table = judging_the_judge.table.data
    # the event is an answer that says something else: 2 caught (A1, N348), 1 missed (first floor),
    # 1 false alarm (gas and power), 2 passed by both
    assert float(table.probability_of_detection) == pytest.approx(2 / 3)
    assert float(table.false_alarm_ratio) == pytest.approx(1 / 3)
    # the judge fails as many answers as the expert, (2 + 1) / (2 + 1): the count hides both errors
    assert float(table.frequency_bias) == 1.0
    # agreement on 4 of 6; by chance (3/6)(3/6) + (3/6)(3/6) = 1/2, so kappa = (2/3 - 1/2) / (1 - 1/2) = 1/3
    agreement = judging_the_judge.agreement.data
    assert float(agreement.accuracy) == pytest.approx(2 / 3)
    assert float(agreement.cohens_kappa) == pytest.approx(1 / 3)


def test_the_four_places_of_the_docs():
    show = runpy.run_path(str(DOCS / "show.py"))
    cells = show["quadrants"]()["cells"]
    # a place is empty while its folder only holds index.md; each question is the bold start of its page
    assert [c["empty"] for c in cells] == [False, False, False, True]
    assert cells[2]["question"] == "Does the answer follow the rules?"
    # the jargon figure reads its passes through evaluator(): all hydrologist's answers fail, all plain ones pass
    assert show["jargon"]()["passed"] == [[0.0, 1.0]] * 3
