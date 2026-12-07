# SmartPlate Stage 5 - Evaluation Results

## Experiment setup

- **60 simulated scenarios**: 15 each for recipe pools [6, 12, 24, 40].
- Base seed: **3106**; planning starts on **2026-12-01**.
- Each scenario plans **5 dinners**, with randomized groceries, expiry dates, time limits, and dietary restrictions.
- Branch-and-bound checks at most **10,000 child states** per scenario. Any capped result is **not proved optimal**.
- Both methods use the same recipe pool, inventory transitions, and weighted objective.
- Average runtimes are observed on the machine executing the experiment and vary by computer.
- Costs are **weighted scores, not dollars**. Ingredient prices are illustrative.

## Main comparison

| Recipes | Scenarios | Avg greedy cost | Avg B&B cost | Relative score improvement | B&B proven optimal | B&B search capped |
|---:|---:|---:|---:|---:|---:|---:|
| 6 | 15 | 34.37 | 32.98 | 4.0% | 15 | 0 |
| 12 | 15 | 31.73 | 31.25 | 1.5% | 14 | 1 |
| 24 | 15 | 37.82 | 36.13 | 4.5% | 3 | 12 |
| 40 | 15 | 38.02 | 36.72 | 3.4% | 1 | 14 |

Across all 60 scenarios, the total weighted score decreased from **2129.00** with greedy search to **2056.25** with branch-and-bound (**3.4% lower**).
Optimality was proved in **33/60** searches. The search limit was reached in **27/60** searches.
**Interpretation:** Branch-and-bound always starts with the greedy result, so its best returned cost is never higher. This does not mean every capped search found the global optimum.

## Small-case exhaustive validation

| Test | Recipes | Days | Exhaustive cost | Branch cost | Match |
|---|---:|---:|---:|---:|---|
| tiny A | 3 | 3 | 7.50 | 7.50 | Yes |
| tiny B | 4 | 3 | 15.75 | 15.75 | Yes |
| tiny C | 5 | 3 | 9.25 | 9.25 | Yes |
| tiny D | 4 | 4 | 10.25 | 10.25 | Yes |

## Replanning after grocery changes

- Tested **15** additional seeded grocery-change scenarios.
- Average dinners changed by branch-and-bound with a change penalty of 4: **0.00 of 5**.
- Average recalculated weighted score: **31.05**.
- A smaller number of changes does not necessarily mean a smaller total cost; the change penalty makes stability part of the objective.

## What to discuss in the final report

1. Compare the score, grocery spending, wasted units, total cooking time, runtime, and states explored using `scenario_results.csv`.
2. Show the cost and runtime charts from the `results/` directory.
3. Explain why the branch-and-bound heuristic finds complete plans before exploring all possibilities.
4. Distinguish **proved optimum** from **best found at the search limit**.
5. Explain limitations: synthetic data, per-unit purchase assumption, estimated prices, and completed dinners not being locked during replanning.
6. Note that all results are generated from the included code and fixed seeds; rerun the program to reproduce them.
