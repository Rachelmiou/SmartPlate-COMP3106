# SmartPlate – AI Meal Planner

COMP 3106 – Introduction to Artificial Intelligence
Creator: Rachel Miou, 101316820
## Project Overview

SmartPlate is a Python-based meal planner designed to help university students plan their dinners while reducing grocery costs, cooking time, and food waste.

The program generates a five-day dinner plan based on the groceries available, their expiry dates, cooking-time limits, and dietary restrictions.

## AI Algorithms

SmartPlate uses two search algorithms:

#1. Greedy Search

Chooses the lowest-cost meal for each day. It is fast but does not consider all possible meal combinations for the full five days.

#2. Branch-and-Bound Search

Explores different meal combinations to find a better overall plan. It uses a lower bound to skip options that cannot improve the best solution found so far.

Both algorithms use a weighted cost function that considers:

- Grocery spending
- Cooking time
- Expired unused ingredients
- Repeated meals
- Changes to an existing plan during replanning

## Features

- Manage grocery inventory and expiry dates.
- Generate five-day dinner plans.
- Apply dietary and cooking-time restrictions.
- Compare greedy and branch-and-bound search.
- Automatically update meal plans when groceries change.
- Evaluate algorithm performance using simulated scenarios.

## How to Run

# Requirements: Python 3. No external libraries are required.

1. Download or clone the repository.
https://github.com/Rachelmiou/SmartPlate-COMP3106.git
2. Open the SmartPlate folder in a terminal.
3. Run:

"""
python3 main.py
"""

4. Follow the menu options to manage groceries or generate a meal plan.

## Evaluation

To run the experiments:

"""
python3 evaluation.py
"""

The evaluation compares greedy search and branch-and-bound using 60 simulated scenarios with recipe pool sizes of 6, 12, 24, and 40.

The results include total weighted cost, runtime, and states explored.

Branch-and-bound also gets compared with exhaustive search on small problems to check correctness.
