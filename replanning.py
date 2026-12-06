"""save a dinner plan and replan against the original meal schedule"""

import json
from datetime import date

from branch_bound import branch_and_bound_planner
from planner import greedy_planner

PLAN_FILE = "meal_plan.json"
CHANGE_WEIGHT = 4.0  # Penalty for changing a dinner from the original plan


def save_plan(plan, path=PLAN_FILE):
    # Save the meal plan to a JSON file
    with open(path, "w", encoding="utf-8") as file:
        json.dump(plan, file, indent=2)
        file.write("\n")


def load_plan(path=PLAN_FILE):
    # Load the saved meal plan if it exists
    try:
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return None


def make_plan(recipes, inventory, method="branch-and-bound", start_date=None,
              days=5, max_time=30, dietary=None, previous=None,
              change_weight=CHANGE_WEIGHT, max_states=80000):
    # Create a new meal plan or update an existing one

    if previous is not None:
        # Keep the original settings when updating a saved plan
        settings = previous["settings"]
        method = settings["method"]
        start_date = settings["start_date"]
        days = settings["days"]
        max_time = settings["max_time"]
        dietary = settings["dietary"]
        baseline = previous["original_meals"]
    else:
        # Set up a new meal plan
        baseline = None
        if start_date is None:
            start_date = date.today()
        if isinstance(start_date, date):
            start_date = start_date.isoformat()
        dietary = dietary or []
        settings = {"method": method, "start_date": start_date,
                    "days": days, "max_time": max_time, "dietary": dietary}
    # Run the selected planning algorithm
    if method == "branch-and-bound":
        result = branch_and_bound_planner(
            recipes, inventory, days=days, max_time=max_time,
            dietary=dietary, start_date=start_date, max_states=max_states,
            previous_plan=baseline, change_weight=change_weight)
    elif method == "greedy":
        result = greedy_planner(
            recipes, inventory, days=days, max_time=max_time,
            dietary=dietary, start_date=start_date,
            previous_plan=baseline, change_weight=change_weight)
    else:
        raise ValueError("Method must be 'greedy' or 'branch-and-bound'.")
    
    # Save the original dinners for future comparisons
    if baseline is None:
        baseline = [meal["name"] for meal in result["meals"]]

    saved = {"settings": settings, "original_meals": baseline,
             "result": result}
    return saved


def print_plan(saved):
    # Display the meal plan and highlight changed dinners
    result = saved["result"]
    print("\nYOUR DINNER PLAN")
    for index, meal in enumerate(result["meals"], 1):
        old = saved["original_meals"][index - 1]
        flag = f" [changed from {old}]" if meal["name"] != old else ""
        print(f"Day {index} ({meal['date']}): {meal['name']}{flag}")
        print(f"  {meal['cooking_time']} min | Cost: {meal['meal_cost']:.2f}")
        
        # Show any ingredients that need to be purchased
        if meal["purchases"]:
            print("  Buy:", ", ".join(
                f"{name} x{amount}" for name, amount in meal["purchases"].items()))
        print(f"  Expired unused units: {meal['wasted_units']}")
    
    # Show the total cost and search results
    print(f"Total weighted cost: {result['total_cost']:.2f}")
    print(f"Dinners changed: {result['changed_meals']} of {len(result['meals'])}")
    print(f"States evaluated: {result['states_explored']}")
    
    if "optimality_proven" in result:
        if result["optimality_proven"]:
            print("Search completed: optimal cost proven under this model.")
        else:
            print("Search limit reached: optimality not proven.")
    print("Planning does not use or remove groceries from the saved inventory.")