"""Inventory operations for SmartPlate"""

import json
from datetime import date


def load_inventory(path="groceries.json"):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_inventory(inventory, path="groceries.json"):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(inventory, file, indent=2)
        file.write("\n")


def add_grocery(inventory, name, quantity, expiry):
    # Add a batch so different purchases can have different expiry dates
    name = name.strip().lower()
    if not name or quantity <= 0:
        raise ValueError("Ingredient name is required and quantity must be positive.")
    date.fromisoformat(expiry)  # Validate YYYY-MM-DD.
    inventory.setdefault(name, []).append({"quantity": quantity, "expiry": expiry})
    inventory[name].sort(key=lambda batch: batch["expiry"])


def use_grocery(inventory, name, quantity, on_date=None):
    """ Use the earliest-expiring non-expired batches first
    Skip expired groceries and prevent negative quantities
    Raises ValueError if there is not enough usable food
    """
    name = name.strip().lower()
    if quantity <= 0:
        raise ValueError("Quantity must be positive.")
    if on_date is None:
        on_date = date.today()
    batches = inventory.get(name, [])
    usable = sum(b["quantity"] for b in batches
                 if date.fromisoformat(b["expiry"]) >= on_date)
    if quantity > usable:
        raise ValueError(f"Only {usable} usable unit(s) of {name} available.")

    remaining = quantity
    # Use ingredients that expire sooner before newer ones
    for batch in sorted(batches, key=lambda b: b["expiry"]):
        if date.fromisoformat(batch["expiry"]) < on_date:
            continue
        amount = min(remaining, batch["quantity"])
        batch["quantity"] -= amount
        remaining -= amount
        if remaining == 0:
            break
    inventory[name] = [b for b in batches if b["quantity"] > 0]
    if not inventory[name]:
        del inventory[name]


def remove_grocery(inventory, name):
    # Remove the ingredient completely from inventory
    name = name.strip().lower()
    if name not in inventory:
        raise ValueError(f"{name} is not in the inventory.")
    del inventory[name]


def expiry_reminders(inventory, today=None, within_days=3):
    # Return groceries that have expired or will expire soon
    if today is None:
        today = date.today()
    reminders = []
    for name, batches in inventory.items():
        for batch in batches:
            days_left = (date.fromisoformat(batch["expiry"]) - today).days
            if days_left <= within_days:
                reminders.append((name, batch["quantity"], batch["expiry"], days_left))
    return sorted(reminders, key=lambda row: (row[3], row[0]))