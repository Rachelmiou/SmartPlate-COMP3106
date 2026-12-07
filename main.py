"""SmartPlate command-line interface. Run from this folder: python3 main.py"""

import json
from datetime import date
from inventory import (load_inventory, save_inventory, add_grocery,
                       use_grocery, remove_grocery, expiry_reminders)
from planner import greedy_planner
from branch_bound import branch_and_bound_planner
from replanning import load_plan, save_plan, make_plan, print_plan


def show_inventory(inventory):
    # Display groceries and their expiry dates
    if not inventory:
        print("No groceries recorded.")
    for name in sorted(inventory):
        for batch in inventory[name]:
            print(f"  {name}: {batch['quantity']} unit(s), expires {batch['expiry']}")


def show_recipes(recipes):
    # Display all recipes with their ingredients and dietary tags
    for index, recipe in enumerate(recipes, 1):
        ingredients = ", ".join(f"{name} x{count}" for name, count in recipe["ingredients"].items())
        tags = ", ".join(recipe["dietary_tags"]) or "none"
        print(f"{index:2}. {recipe['name']} ({recipe['cooking_time']} min)")
        print(f"    Ingredients: {ingredients}")
        print(f"    Dietary tags: {tags}")


def show_reminders(inventory):
    # Show groceries that have expired or will expire soon
    reminders = expiry_reminders(inventory)
    if not reminders:
        print("No groceries expire within the next 3 days.")
    for name, qty, expiry, days_left in reminders:
        status = "expired" if days_left < 0 else "expires today" if days_left == 0 else f"expires in {days_left} day(s)"
        print(f"  {name}: {qty} unit(s), {status} ({expiry})")


def plan_dinners(recipes, inventory, method="greedy"):
    # Get the user's meal planning preferences
    entered_date = input("First dinner date (YYYY-MM-DD, Enter for today): ").strip()
    start_date = date.fromisoformat(entered_date) if entered_date else date.today()
    time_text = input("Maximum cooking time in minutes (Enter for 30): ").strip()
    max_time = int(time_text) if time_text else 30
    diet_text = input("Dietary tags (vegetarian, vegan, gluten_free; blank for none): ").strip().lower()
    dietary = [tag.strip() for tag in diet_text.split(",") if tag.strip()]

    # Generate and save the new meal plan
    saved = make_plan(recipes, inventory, method=method, start_date=start_date,
                      max_time=max_time, dietary=dietary)
    save_plan(saved)
    print_plan(saved)
    print("Saved to meal_plan.json. This is the baseline for future replanning.")


def update_saved_plan(recipes, inventory):
    # Update the saved meal plan when groceries change
    previous = load_plan()
    if previous is None:
        return
    print("\nGroceries changed. Updating the saved dinner plan...")
    saved = make_plan(recipes, inventory, previous=previous)
    save_plan(saved)
    print_plan(saved)
    print("Updated meal_plan.json.")


def main():
    # Load recipes and the current grocery inventory
    with open("recipes.json", "r", encoding="utf-8") as file:
        recipes = json.load(file)
    inventory = load_inventory()

    while True:
        print("\nSMARTPLATE - Final Project")
        print("1. View groceries")
        print("2. Add groceries")
        print("3. Use groceries")
        print("4. Remove an ingredient")
        print("5. Expiry reminders")
        print("6. View recipes")
        print("7. Generate a five-day greedy meal plan")
        print("8. Generate a five-day branch-and-bound meal plan")
        print("9. View saved plan")
        print("10. Replan saved meals using current groceries")
        print("11. Run 60-scenario evaluation and update charts")
        print("0. Save and exit")
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1":
                show_inventory(inventory)
            elif choice == "2":
                name = input("Ingredient name: ")
                qty = int(input("Quantity (whole units): "))
                expiry = input("Expiry date (YYYY-MM-DD): ").strip()
                add_grocery(inventory, name, qty, expiry)
                save_inventory(inventory)
                print("Added and saved.")
                update_saved_plan(recipes, inventory)
            elif choice == "3":
                name = input("Ingredient name: ")
                qty = int(input("Quantity to use: "))
                use_grocery(inventory, name, qty)
                save_inventory(inventory)
                print("Inventory updated and saved.")
                update_saved_plan(recipes, inventory)
            elif choice == "4":
                name = input("Ingredient to remove: ")
                remove_grocery(inventory, name)
                save_inventory(inventory)
                print("Removed and saved.")
                update_saved_plan(recipes, inventory)
            elif choice == "5":
                show_reminders(inventory)
            elif choice == "6":
                show_recipes(recipes)
            elif choice == "7":
                plan_dinners(recipes, inventory)
            elif choice == "8":
                plan_dinners(recipes, inventory, "branch-and-bound")
            elif choice == "9":
                saved = load_plan()
                print_plan(saved) if saved else print("No saved plan yet. Choose 7 or 8.")
            elif choice == "10":
                saved = load_plan()
                if saved:
                    updated = make_plan(recipes, inventory, previous=saved)
                    save_plan(updated)
                    print_plan(updated)
                else:
                    print("No saved plan yet. Choose 7 or 8.")
            elif choice == "11":
                from evaluation import main as evaluate
                evaluate()
            elif choice == "0":
                save_inventory(inventory)
                print("Goodbye!")
                break
            else:
                print("Please enter a valid menu option.")
        except (ValueError, KeyError) as error:
            print("Could not complete action:", error)

main()