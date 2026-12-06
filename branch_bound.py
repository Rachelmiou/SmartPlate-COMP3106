
"""
Branch-and-bound search for SmartPlate.

This algorithm searches for a five-day meal plan with the lowest
weighted cost. It uses the same recipe and inventory calculations
as the greedy planner.

It explores lower cost meals first and skips branches that cannot
produce a better plan than the one already found.
"""

from copy import deepcopy
from datetime import date, timedelta

from planner import TIME_WEIGHT, apply_recipe, eligible_recipes, greedy_planner


def branch_and_bound_planner(recipes, groceries, days=5, max_time=30,
                             dietary=None, start_date=None, max_states=80000,
                             previous_plan=None, change_weight=4.0):
    # Find the lowest-cost meal plan using branch-and-bound search
    if start_date is None:
        start_date = date.today()
    if isinstance(start_date, str):
        start_date = date.fromisoformat(start_date)
    if days < 1 or max_time < 1:
        raise ValueError("Days and maximum cooking time must be positive.")
    if max_states is not None and max_states < 1:
        raise ValueError("max_states must be positive or None.")

    if previous_plan is not None and len(previous_plan) != days:
        raise ValueError("Previous plan must have one meal per planned day.")
    if change_weight < 0:
        raise ValueError("Change penalty cannot be negative.")

    candidates = eligible_recipes(recipes, max_time, dietary)
    if not candidates:
        raise ValueError("No recipes meet the cooking-time and dietary limits.")

    # Start with the greedy plan
    greedy = greedy_planner(recipes, groceries, days, max_time, dietary,
                            start_date, previous_plan, change_weight)
    best_meals = greedy["meals"]
    best_inventory = greedy["remaining_inventory"]
    best_cost = greedy["total_cost"]

    # Find the lowest possible cooking cost per meal
    min_time_cost = min(TIME_WEIGHT * r["cooking_time"] for r in candidates)
    # Keep track of search results
    stats = {"states_explored": 0, "states_pruned": 0,
             "complete_plans": 0, "limit_reached": False}
    epsilon = 1e-9

    def search(day, inventory, meals, total_cost, counts):
        nonlocal best_cost, best_meals, best_inventory

        # Check if the five-day plan is complete
        if day == days:
            stats["complete_plans"] += 1
            if total_cost < best_cost - epsilon:
                best_cost = round(total_cost, 2)
                best_meals = meals[:]
                best_inventory = deepcopy(inventory)
            return

        # Calculate the minimum possible remaining cost
        bound = total_cost + (days - day) * min_time_cost
        # Skip branches that cannot improve the best plan
        if bound >= best_cost - epsilon:
            stats["states_pruned"] += 1
            return

        meal_date = start_date + timedelta(days=day)
        previous_names = [meal["name"] for meal in meals]
        options = []
        # Check each available recipe
        for recipe in candidates:
            if (max_states is not None and
                    stats["states_explored"] >= max_states):
                stats["limit_reached"] = True
                return
            updated, detail = apply_recipe(inventory, recipe, meal_date,
                                           previous_names)
            stats["states_explored"] += 1
            
            # Add a penalty if the meal changes during replanning
            changed = bool(previous_plan is not None and
                           recipe["name"] != previous_plan[day])
            detail["changed"] = changed
            detail["change_penalty"] = change_weight if changed else 0.0
            detail["meal_cost"] = round(detail["meal_cost"] +
                                        detail["change_penalty"], 2)
            new_cost = total_cost + detail["meal_cost"]
            # Skip recipes that cannot lead to a better plan
            if new_cost + (days - day - 1) * min_time_cost >= best_cost - epsilon:
                stats["states_pruned"] += 1
                continue

            options.append((detail["meal_cost"], recipe["name"],
                            updated, detail, new_cost))

        # Try lower-cost recipes first
        options.sort(key=lambda item: (item[0], item[1]))
        for option in options:
            updated = option[2]
            detail = option[3]
            new_cost = option[4]

            if stats["limit_reached"]:
                return

            counts[detail["name"]] = counts.get(detail["name"], 0) + 1
            search(day + 1, updated, meals + [detail], new_cost, counts)
            counts[detail["name"]] -= 1

            if not counts[detail["name"]]:
                del counts[detail["name"]]

    # Start searching from the first day
    search(0, deepcopy(groceries), [], 0.0, {})
    return {
        "meals": best_meals,
        "total_cost": round(best_cost, 2),
        "states_explored": stats["states_explored"],
        "states_pruned": stats["states_pruned"],
        "complete_plans": stats["complete_plans"],
        "changed_meals": sum(meal["changed"] for meal in best_meals),
        "change_weight": change_weight if previous_plan is not None else 0.0,
        "limit_reached": stats["limit_reached"],
        "optimality_proven": not stats["limit_reached"],
        "remaining_inventory": best_inventory,
        "greedy_total_cost": greedy["total_cost"],
        "weights": greedy["weights"],
    }