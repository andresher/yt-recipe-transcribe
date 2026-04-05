from pydantic import BaseModel
from typing import Optional


class RecipeIngredient(BaseModel):
    text: str


class RecipeInstruction(BaseModel):
    text: str


class Recipe(BaseModel):
    name: str
    description: str
    author: str
    prep_time_minutes: Optional[int] = None
    cook_time_minutes: Optional[int] = None
    total_time_minutes: Optional[int] = None
    servings: Optional[str] = None
    cuisine: Optional[str] = None
    category: Optional[str] = None
    ingredients: list[RecipeIngredient]
    instructions: list[RecipeInstruction]
    notes: Optional[str] = None
