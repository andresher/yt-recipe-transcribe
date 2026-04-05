import anthropic

from .models import Recipe

SYSTEM_PROMPT = """\
You are a recipe extraction assistant. Given a YouTube video transcript and metadata, \
extract a structured recipe.

Guidelines:
- Extract ALL ingredients mentioned in the transcript or description.
- Write clear, numbered instruction steps from the cooking process shown.
- Include prep time, cook time, and total time if mentioned (in minutes).
- Use the video description to supplement or correct the transcript — descriptions \
often have cleaner ingredient lists.
- Use the channel name as the recipe author.
- If the video is NOT a recipe (e.g. it's a vlog, review, or unrelated content), \
set the name to "NOT_A_RECIPE".
"""

RECIPE_TOOL = {
    "name": "save_recipe",
    "description": "Save the extracted recipe in structured format.",
    "input_schema": Recipe.model_json_schema(),
}


def extract_recipe(transcript: str, metadata: dict, lang: str = "en") -> Recipe:
    """Extract a structured recipe from a YouTube transcript using Claude."""
    client = anthropic.Anthropic()

    lang_instruction = ""
    if lang != "en":
        lang_instruction = f"\n\nIMPORTANT: Write ALL recipe content (name, description, ingredients, instructions, notes) in the language with code '{lang}'. Keep the JSON field names in English, but all values must be in that language."

    user_message = (
        f"Video Title: {metadata.get('title', '')}\n"
        f"Channel: {metadata.get('channel', '')}\n"
        f"URL: {metadata.get('url', '')}\n\n"
        f"Video Description:\n{metadata.get('description', '')}\n\n"
        f"Transcript:\n{transcript}"
        f"{lang_instruction}"
    )

    response = client.messages.create(
        model="claude-sonnet-4-6-20250514",
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        tools=[RECIPE_TOOL],
        tool_choice={"type": "tool", "name": "save_recipe"},
        messages=[{"role": "user", "content": user_message}],
    )

    tool_input = next(
        block.input for block in response.content if block.type == "tool_use"
    )

    recipe = Recipe.model_validate(tool_input)

    if recipe.name == "NOT_A_RECIPE":
        raise ValueError("This video does not appear to contain a recipe.")

    return recipe
