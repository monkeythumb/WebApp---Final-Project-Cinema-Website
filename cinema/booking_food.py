from . import db, model


def food_choices():
    """Return the food items and packages available to add to a booking."""
    food_items = db.session.execute(
        db.select(model.FoodItem).order_by(model.FoodItem.name)
    ).scalars().all()
    packages = db.session.execute(
        db.select(model.Package).order_by(model.Package.name)
    ).scalars().all()
    return food_items, packages


def read_food_form(form, seats):
    """Return food/package quantities and an error, if the submitted choices are invalid."""
    food_items, packages = food_choices()
    food_quantities = {}
    package_quantities = {}

    for item in food_items:
        try:
            quantity = int(form.get(f"food{item.id}") or 0)
        except (TypeError, ValueError):
            return food_quantities, package_quantities, "Food quantities must be whole numbers."
        if quantity < 0:
            return food_quantities, package_quantities, "Food quantities cannot be negative."
        if quantity:
            food_quantities[item.id] = quantity

    package_tickets = 0
    for package in packages:
        try:
            quantity = int(form.get(f"package_{package.id}") or 0)
        except (TypeError, ValueError):
            return food_quantities, package_quantities, "Package quantities must be whole numbers."
        if quantity < 0:
            return food_quantities, package_quantities, "Package quantities cannot be negative."
        if quantity:
            package_quantities[package.id] = quantity
            package_tickets += quantity * package.ticket_included

    if package_tickets > seats:
        return food_quantities, package_quantities, "Package tickets cannot exceed the number of seats."
    return food_quantities, package_quantities, None
