from __future__ import annotations

from dataclasses import dataclass
from typing import Final

RECIPE_PARAMETER_WEIGHT: Final = "weight"
RECIPE_PARAMETER_QUANTITY: Final = "quantity"


@dataclass(frozen=True, slots=True)
class RecipeSpec:
    """One microwave auto-program and its supported user parameter values."""

    order: int
    name: str
    parameter: str
    values: tuple[int, ...]

    @property
    def unit(self) -> str:
        """Return the unit used by the official recipe control."""
        if self.parameter == RECIPE_PARAMETER_QUANTITY:
            return "cups"
        return "g"


RECIPES: Final[tuple[RecipeSpec, ...]] = (
    RecipeSpec(1, "Potato", RECIPE_PARAMETER_WEIGHT, (250, 500, 750)),
    RecipeSpec(2, "Pasta", RECIPE_PARAMETER_WEIGHT, (50, 100, 150)),
    RecipeSpec(3, "Pizza", RECIPE_PARAMETER_WEIGHT, (200, 400)),
    RecipeSpec(4, "Popcorn", RECIPE_PARAMETER_WEIGHT, (100,)),
    RecipeSpec(5, "Vegetable", RECIPE_PARAMETER_WEIGHT, (200, 400, 600)),
    RecipeSpec(6, "Beverage", RECIPE_PARAMETER_QUANTITY, (1, 2, 3)),
    RecipeSpec(7, "Meat", RECIPE_PARAMETER_WEIGHT, (200, 400, 600)),
    RecipeSpec(8, "Fish", RECIPE_PARAMETER_WEIGHT, (200, 400, 600)),
)

RECIPES_BY_ORDER: Final = {recipe.order: recipe for recipe in RECIPES}


def get_recipe(menu_order: int | None) -> RecipeSpec | None:
    """Return the recipe definition for a MIoT menu-order value."""
    if menu_order is None:
        return None
    return RECIPES_BY_ORDER.get(int(menu_order))


def is_recipe_value_valid(menu_order: int | None, value: int) -> bool:
    """Return whether a value is supported by the selected recipe."""
    recipe = get_recipe(menu_order)
    return recipe is not None and value in recipe.values
