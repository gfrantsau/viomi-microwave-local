from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components" / "viomi_microwave"))

from recipes import (  # noqa: E402
    RECIPES,
    RECIPE_PARAMETER_QUANTITY,
    RECIPE_PARAMETER_WEIGHT,
    get_recipe,
    is_recipe_value_valid,
)


def test_recipe_catalog_matches_official_program_values() -> None:
    assert [(recipe.name, recipe.values) for recipe in RECIPES] == [
        ("Potato", (250, 500, 750)),
        ("Pasta", (50, 100, 150)),
        ("Pizza", (200, 400)),
        ("Popcorn", (100,)),
        ("Vegetable", (200, 400, 600)),
        ("Beverage", (1, 2, 3)),
        ("Meat", (200, 400, 600)),
        ("Fish", (200, 400, 600)),
    ]


def test_recipe_parameter_types_are_explicit() -> None:
    assert get_recipe(1).parameter == RECIPE_PARAMETER_WEIGHT
    assert get_recipe(4).parameter == RECIPE_PARAMETER_WEIGHT
    assert get_recipe(6).parameter == RECIPE_PARAMETER_QUANTITY


def test_recipe_values_are_validated_per_program() -> None:
    assert is_recipe_value_valid(1, 250)
    assert is_recipe_value_valid(1, 750)
    assert not is_recipe_value_valid(1, 5000)

    assert is_recipe_value_valid(6, 3)
    assert not is_recipe_value_valid(6, 4)

    assert get_recipe(999) is None
