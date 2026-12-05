"""
Greedy meal planner for SmartPlate.

This file handles recipe filtering, grocery usage, cost calculations,
and generating a five-day meal plan using greedy search.
"""

from copy import deepcopy
from datetime import date, timedelta

# Example prices per ingredient unitt
PRICES = {
    "avocado": 2.00, "black_beans": 1.50, "bread": 1.00,
    "broccoli": 2.00, "carrot": 0.50, "cheese": 1.50,
    "chicken": 5.00, "chickpeas": 1.50, "couscous": 1.50,
    "cucumber": 1.00, "egg": 0.50, "lentils": 1.50,
    "lettuce": 2.00, "mushroom": 2.00, "onion": 0.75,
    "pasta": 1.50, "peas": 1.00, "potato": 0.75,
    "rice": 1.00, "salmon": 6.00, "spinach": 2.00,
    "tomato": 1.00, "tortilla": 1.00, "tuna": 3.00,
    "turkey": 4.50,
}

# Weights used to calculate the overall cost of a meal
GROCERY_WEIGHT = 1.0
TIME_WEIGHT = 0.05
WASTE_WEIGHT = 3.0
REPEAT_WEIGHT = 2.0


def eligible_recipes(recipes, max_time, dietary=None):
    """Find recipes that meet the cooking time and dietary restrictions."""
    dietary = dietary or []
    return [
        recipe for recipe in recipes
        if recipe["cooking_time"] <= max_time
        and all(tag in recipe["dietary_tags"] for tag in dietary)
    ]


def use_and_purchase(inventory, ingredient, amount, meal_date):
    """
    Use available groceries before buying more
    Ingredients with earlier expiry dates are used first.
    If there is not enough of an ingredient, the missing amount is purchased.
    Purchased ingredients are assumed to be used immediately.
    """
    remaining = amount
    batches = inventory.get(ingredient, [])
    # Check existing groceries starting with those that expire first
    for batch in sorted(batches, key=lambda item: item["expiry"]):
        if date.fromisoformat(batch["expiry"]) < meal_date:
            continue
        used = min(remaining, batch["quantity"])
        batch["quantity"] -= used
        remaining -= used
        if remaining == 0:
            break
    # Remove empty batches from the inventory
    if ingredient in inventory:
        inventory[ingredient] = [b for b in batches if b["quantity"] > 0]
        if not inventory[ingredient]:
            del inventory[ingredient]
    return remaining, remaining * PRICES[ingredient]


def discard_expired(inventory, meal_date):
    """
    Remove expired groceries after dinner and count how much food is wasted.
    Groceries can still be used on their expiry date.
    """
    wasted = 0
    for name in list(inventory):
        remaining = []
        for batch in inventory[name]:
            if date.fromisoformat(batch["expiry"]) <= meal_date:
                wasted += batch["quantity"]
            else:
                remaining.append(batch)
        if remaining:
            inventory[name] = remaining
        else:
            del inventory[name]
    return wasted


def apply_recipe(inventory, recipe, meal_date, previous_meals):
    """
    Calculate the cost of preparing a recipe and update the inventory.

    Returns a new inventory and the details of the selected meal.
    Original inventory is not changed.
    """
    updated = deepcopy(inventory)
    groceries_needed = {}
    grocery_cost = 0.0

    # Use existing ingredients and calculate any additional purchases
    for ingredient, quantity in recipe["ingredients"].items():
        missing, cost = use_and_purchase(updated, ingredient, quantity, meal_date)
        if missing:
            groceries_needed[ingredient] = missing
        grocery_cost += cost

    # Calculate waste, repeated meals, and the total weighted cost
    wasted = discard_expired(updated, meal_date)
    repeats = previous_meals.count(recipe["name"])
    meal_cost = (GROCERY_WEIGHT * grocery_cost
                 + TIME_WEIGHT * recipe["cooking_time"]
                 + WASTE_WEIGHT * wasted
                 + REPEAT_WEIGHT * repeats)
    details = {
        "name": recipe["name"],
        "date": meal_date.isoformat(),
        "cooking_time": recipe["cooking_time"],
        "purchases": groceries_needed,
        "grocery_cost": round(grocery_cost, 2),
        "wasted_units": wasted,
        "repeat_count": repeats,
        "meal_cost": round(meal_cost, 2),
    }
    return updated, details


def greedy_planner(recipes, groceries, days=5, max_time=30,
                   dietary=None, start_date=None, previous_plan=None,
                   change_weight=4.0):
    """
    Generate a meal plan by choosing the lowest-cost recipe each day.

    The algorithm makes the best immediate choice without checking all
    possible five day meal combinations. This means the final plan is
    not always the lowest-cost plan overall.

    The original grocery inventory is not changed
    """
    if start_date is None:
        start_date = date.today()
    if isinstance(start_date, str):
        start_date = date.fromisoformat(start_date)
    if days < 1 or max_time < 1:
        raise ValueError("Days and maximum cooking time must be positive.")

    candidates = eligible_recipes(recipes, max_time, dietary)
    if not candidates:
        raise ValueError("No recipes meet the cooking-time and dietary limits.")

    if previous_plan is not None and len(previous_plan) != days:
        raise ValueError("Previous plan must have one meal per planned day.")
    if change_weight < 0:
        raise ValueError("Change penalty cannot be negative.")

    inventory = deepcopy(groceries)
    meals = []
    total_cost = 0.0
    explored = 0

        # Plan one dinner at a time
    for day in range(days):
        meal_date = start_date + timedelta(days=day)
        names = [meal["name"] for meal in meals]
        options = []

        # Calculate the cost of each available recipe
        for recipe in candidates:
            next_inventory, details = apply_recipe(inventory, recipe, meal_date, names)
            changed = bool(previous_plan is not None and
                           recipe["name"] != previous_plan[day])
            details["changed"] = changed
            details["change_penalty"] = change_weight if changed else 0.0
            details["meal_cost"] = round(details["meal_cost"] +
                                         details["change_penalty"], 2)

            options.append((details["meal_cost"], recipe["name"], next_inventory, details))
            explored += 1

        # Find the recipe with the lowest cost
        best_option = min(options, key=lambda item: (item[0], item[1]))

        # Get the updated inventory and chosen meal
        inventory = best_option[2]
        chosen = best_option[3]

        meals.append(chosen)
        total_cost += chosen["meal_cost"]

    return {
        "meals": meals,
        "total_cost": round(total_cost, 2),
        "states_explored": explored,
        "changed_meals": sum(meal["changed"] for meal in meals),
        "change_weight": change_weight if previous_plan is not None else 0.0,
        "remaining_inventory": inventory,
        "weights": {"grocery": GROCERY_WEIGHT, "time": TIME_WEIGHT,
                    "waste": WASTE_WEIGHT, "repeat": REPEAT_WEIGHT},
    }