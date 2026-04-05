"""Render a Recipe into an HTML page with schema.org JSON-LD markup."""

import json

from jinja2 import Template

from .models import Recipe

LABELS = {
    "en": {
        "ingredients": "Ingredients",
        "instructions": "Instructions",
        "notes": "Notes",
        "source": "Source",
        "on_youtube": "on YouTube",
        "prep_time": "Prep Time",
        "cook_time": "Cook Time",
        "total_time": "Total Time",
        "servings": "Servings",
        "cuisine": "Cuisine",
        "category": "Category",
    },
    "es": {
        "ingredients": "Ingredientes",
        "instructions": "Instrucciones",
        "notes": "Notas",
        "source": "Fuente",
        "on_youtube": "en YouTube",
        "prep_time": "Preparaci\u00f3n",
        "cook_time": "Cocci\u00f3n",
        "total_time": "Tiempo Total",
        "servings": "Porciones",
        "cuisine": "Cocina",
        "category": "Categor\u00eda",
    },
}


def _get_labels(lang: str) -> dict:
    return LABELS.get(lang, LABELS["en"])


def minutes_to_iso8601(minutes: int) -> str:
    """Convert minutes to ISO 8601 duration format (e.g. PT1H30M)."""
    if minutes < 60:
        return f"PT{minutes}M"
    hours, mins = divmod(minutes, 60)
    if mins == 0:
        return f"PT{hours}H"
    return f"PT{hours}H{mins}M"


def _format_minutes(minutes: int) -> str:
    """Format minutes for display (e.g. '1 hr 30 min')."""
    if minutes < 60:
        return f"{minutes} min"
    hours, mins = divmod(minutes, 60)
    if mins == 0:
        return f"{hours} hr"
    return f"{hours} hr {mins} min"


_TEMPLATE = Template("""\
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{{ recipe.name }}</title>
  <script type="application/ld+json">
{{ jsonld | safe }}
  </script>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: Georgia, 'Times New Roman', serif;
      background: #fdf6ee;
      color: #3b2f2f;
      line-height: 1.7;
      max-width: 800px;
      margin: 0 auto;
      padding: 2rem 1.5rem;
    }
    h1 {
      font-size: 2rem;
      color: #5a3e2b;
      margin-bottom: 0.5rem;
      line-height: 1.3;
    }
    .description {
      font-style: italic;
      color: #6b5544;
      margin-bottom: 1.5rem;
      font-size: 1.05rem;
    }
    .thumbnail {
      width: 100%;
      max-height: 420px;
      object-fit: cover;
      border-radius: 8px;
      margin-bottom: 1.5rem;
    }
    .meta-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 1.2rem;
      background: #f5e6d3;
      border-radius: 8px;
      padding: 1rem 1.5rem;
      margin-bottom: 2rem;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      font-size: 0.95rem;
    }
    .meta-item { display: flex; flex-direction: column; }
    .meta-label { font-weight: 700; color: #8b5e3c; font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; }
    .meta-value { color: #3b2f2f; }
    h2 {
      font-size: 1.4rem;
      color: #5a3e2b;
      border-bottom: 2px solid #e0c9a6;
      padding-bottom: 0.3rem;
      margin: 2rem 0 1rem;
    }
    .ingredients-list {
      list-style: disc;
      padding-left: 1.5rem;
    }
    .ingredients-list li {
      margin-bottom: 0.4rem;
      font-size: 1.05rem;
    }
    .instructions-list {
      padding-left: 1.5rem;
    }
    .instructions-list li {
      margin-bottom: 1rem;
      font-size: 1.05rem;
      padding-left: 0.3rem;
    }
    .instructions-list li::marker {
      font-weight: 700;
      color: #8b5e3c;
    }
    .notes {
      background: #f5e6d3;
      border-left: 4px solid #c9a96e;
      padding: 1rem 1.5rem;
      border-radius: 0 8px 8px 0;
      margin-top: 1rem;
      white-space: pre-wrap;
    }
    .source-link {
      margin-top: 2.5rem;
      padding-top: 1.5rem;
      border-top: 1px solid #e0c9a6;
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
      font-size: 0.9rem;
      color: #6b5544;
    }
    .source-link a {
      color: #8b5e3c;
      text-decoration: none;
      font-weight: 600;
    }
    .source-link a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <h1>{{ recipe.name }}</h1>
  <p class="description">{{ recipe.description }}</p>
{% if metadata.thumbnail %}
  <img class="thumbnail" src="{{ metadata.thumbnail }}" alt="{{ recipe.name }}">
{% endif %}
{% if meta_items %}
  <div class="meta-bar">
  {% for label, value in meta_items %}
    <div class="meta-item">
      <span class="meta-label">{{ label }}</span>
      <span class="meta-value">{{ value }}</span>
    </div>
  {% endfor %}
  </div>
{% endif %}
  <h2>{{ labels.ingredients }}</h2>
  <ul class="ingredients-list">
  {% for ing in recipe.ingredients %}
    <li>{{ ing.text }}</li>
  {% endfor %}
  </ul>

  <h2>{{ labels.instructions }}</h2>
  <ol class="instructions-list">
  {% for step in recipe.instructions %}
    <li>{{ step.text }}</li>
  {% endfor %}
  </ol>
{% if recipe.notes %}
  <h2>{{ labels.notes }}</h2>
  <div class="notes">{{ recipe.notes }}</div>
{% endif %}
  <div class="source-link">
    {{ labels.source }}: <a href="{{ metadata.url }}" target="_blank" rel="noopener">{{ metadata.channel }} {{ labels.on_youtube }}</a>
  </div>
</body>
</html>
""")


def render_recipe_html(recipe: Recipe, metadata: dict, lang: str = "en") -> str:
    """Render a Recipe and video metadata into a full HTML page.

    Args:
        recipe: The parsed Recipe object.
        metadata: Dict with keys: title, description, channel, thumbnail, url.
        lang: Language code for UI labels (e.g. "en", "es").

    Returns:
        A complete HTML string with embedded JSON-LD and styled content.
    """
    labels = _get_labels(lang)

    # Build JSON-LD
    ld: dict = {
        "@context": "https://schema.org",
        "@type": "Recipe",
        "name": recipe.name,
        "author": {"@type": "Person", "name": recipe.author},
        "description": recipe.description,
        "recipeIngredient": [ing.text for ing in recipe.ingredients],
        "recipeInstructions": [
            {"@type": "HowToStep", "text": step.text}
            for step in recipe.instructions
        ],
    }

    if metadata.get("thumbnail"):
        ld["image"] = metadata["thumbnail"]

    if recipe.prep_time_minutes is not None:
        ld["prepTime"] = minutes_to_iso8601(recipe.prep_time_minutes)
    if recipe.cook_time_minutes is not None:
        ld["cookTime"] = minutes_to_iso8601(recipe.cook_time_minutes)
    if recipe.total_time_minutes is not None:
        ld["totalTime"] = minutes_to_iso8601(recipe.total_time_minutes)
    if recipe.servings is not None:
        ld["recipeYield"] = recipe.servings
    if recipe.cuisine is not None:
        ld["recipeCuisine"] = recipe.cuisine
    if recipe.category is not None:
        ld["recipeCategory"] = recipe.category

    jsonld = json.dumps(ld, indent=2, ensure_ascii=False)

    # Build meta items for the visual bar
    meta_items: list[tuple[str, str]] = []
    if recipe.prep_time_minutes is not None:
        meta_items.append((labels["prep_time"], _format_minutes(recipe.prep_time_minutes)))
    if recipe.cook_time_minutes is not None:
        meta_items.append((labels["cook_time"], _format_minutes(recipe.cook_time_minutes)))
    if recipe.total_time_minutes is not None:
        meta_items.append((labels["total_time"], _format_minutes(recipe.total_time_minutes)))
    if recipe.servings is not None:
        meta_items.append((labels["servings"], recipe.servings))
    if recipe.cuisine is not None:
        meta_items.append((labels["cuisine"], recipe.cuisine))
    if recipe.category is not None:
        meta_items.append((labels["category"], recipe.category))

    return _TEMPLATE.render(
        recipe=recipe,
        metadata=metadata,
        jsonld=jsonld,
        meta_items=meta_items,
        labels=labels,
    )
