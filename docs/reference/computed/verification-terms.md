# In verification terms

Computed against a reference, the scores of an agent eval are the scores of forecast verification
under another name: the answer is the forecast, the reference answer the observation, and repeated
runs are the members of an ensemble.

| In an agent eval | In forecast verification | In `scores` |
|---|---|---|
| How far off a number is | Mean absolute error (MAE), root mean squared error (RMSE) | `mae`, `rmse` |
| Too high or too low | Bias, mean error | `mean_error` |
| Passes within a tolerance | Percent within x | `percent_within_x` |
| Says yes when it should | Probability of detection (POD), hit rate | `contingency` |
| A yes that is wrong | False alarm ratio (FAR) | `contingency` |
| How sure, and right | Brier score | `brier_score` |
| Repeated runs, good and consistent together | Continuous ranked probability score (CRPS) | `crps_for_ensemble` |
| The truth falls among the runs as often as it should | Rank histogram | `rank_histogram` |
| A map placed nearly right | Fractions Skill Score (FSS) | `fss_2d` |
| Is agent A really better than B | Diebold-Mariano test | `diebold_mariano` |
| A run without an answer | A missing forecast, left out | `.missing` |
