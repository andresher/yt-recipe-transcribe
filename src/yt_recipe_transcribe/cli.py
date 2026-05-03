"""CLI entry point for yt-recipe-transcribe."""

import json
import os
import sys

import click
from dotenv import load_dotenv

from .html_render import render_recipe_html
from .models import Recipe
from .server import serve_recipe
from .transcript import (
    detect_platform,
    extract_video_id,
    get_tiktok_content,
    get_transcript,
    get_video_metadata,
)


@click.group()
def main():
    """Extract recipes from YouTube videos and serve them for MealBoard import."""
    pass


@main.command()
@click.argument("url")
@click.option("--lang", "-l", default="en", help="Transcript language code (e.g. en, es, fr).")
@click.option("--output", "-o", default=None, help="Output JSON file path (default: prints to stdout).")
def extract(url: str, lang: str, output: str | None):
    """Extract transcript and metadata from a YouTube or TikTok video."""
    try:
        platform = detect_platform(url)
    except ValueError as e:
        click.echo(click.style(f"Error: {e}", fg="red"))
        sys.exit(1)

    click.echo("Fetching video metadata...", err=True)
    try:
        metadata = get_video_metadata(url)
    except Exception as e:
        click.echo(click.style(f"Error fetching video: {e}", fg="red"))
        sys.exit(1)

    click.echo(f"Extracting content for: {metadata.get('title', url)}", err=True)

    if platform == "tiktok":
        try:
            transcript = get_tiktok_content(url)
        except ValueError as e:
            click.echo(click.style(f"Error: {e}", fg="red"))
            sys.exit(1)
    else:
        try:
            video_id = extract_video_id(url)
            transcript = get_transcript(video_id, lang=lang)
        except ValueError as e:
            click.echo(click.style(f"Error: {e}", fg="red"))
            sys.exit(1)

    data = {"metadata": metadata, "transcript": transcript, "lang": lang}

    if output:
        with open(output, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        click.echo(click.style(f"Saved to {output}", fg="green"), err=True)
    else:
        click.echo(json.dumps(data, indent=2, ensure_ascii=False))


@main.command()
@click.argument("recipe_json", type=click.Path(exists=True))
@click.option("--lang", "-l", default=None, help="Language for page labels (e.g. en, es). Defaults to lang in JSON file.")
@click.option("--port", default=8080, help="Port for the local server.")
@click.option("--host", default="0.0.0.0", help="Host to bind the server to.")
@click.option("--output", "-o", default=None, help="Save HTML to file instead of serving.")
def render(recipe_json: str, lang: str | None, port: int, host: str, output: str | None):
    """Render a recipe JSON file into HTML and serve it for MealBoard import."""
    with open(recipe_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    try:
        recipe = Recipe.model_validate(data["recipe"])
    except (KeyError, Exception) as e:
        click.echo(click.style(f"Error parsing recipe JSON: {e}", fg="red"))
        click.echo('Expected format: {"recipe": {...}, "metadata": {...}}')
        sys.exit(1)

    lang = lang or data.get("lang", "en")
    metadata = data.get("metadata", {})
    html = render_recipe_html(recipe, metadata, lang=lang)

    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(html)
        click.echo(click.style(f"Saved to {output}", fg="green"))
    else:
        serve_recipe(html, host=host, port=port)


@main.command()
@click.argument("url")
@click.option("--lang", "-l", default="en", help="Language code (e.g. en, es, fr).")
@click.option("--port", default=8080, help="Port for the local server.")
@click.option("--host", default="0.0.0.0", help="Host to bind the server to.")
@click.option("--output", "-o", default=None, help="Save HTML to file instead of serving.")
def auto(url: str, lang: str, port: int, host: str, output: str | None):
    """Full pipeline: extract transcript, parse with Claude API, and serve.

    Requires ANTHROPIC_API_KEY in .env or environment.
    """
    load_dotenv()
    from .recipe_extract import extract_recipe

    if not os.environ.get("ANTHROPIC_API_KEY"):
        click.echo(click.style("Error: ANTHROPIC_API_KEY not set.", fg="red"))
        click.echo("Create a .env file with: ANTHROPIC_API_KEY=your-key-here")
        click.echo("Or use 'yt-recipe extract' + 'yt-recipe render' for a manual workflow.")
        sys.exit(1)

    try:
        platform = detect_platform(url)
    except ValueError as e:
        click.echo(click.style(f"Error: {e}", fg="red"))
        sys.exit(1)

    click.echo("Fetching video metadata...")
    try:
        metadata = get_video_metadata(url)
    except Exception as e:
        click.echo(click.style(f"Error fetching video: {e}", fg="red"))
        sys.exit(1)

    click.echo(f"Extracting content for: {metadata.get('title', url)}")

    if platform == "tiktok":
        try:
            transcript = get_tiktok_content(url)
        except ValueError as e:
            click.echo(click.style(f"Error: {e}", fg="red"))
            sys.exit(1)
    else:
        try:
            video_id = extract_video_id(url)
            transcript = get_transcript(video_id, lang=lang)
        except ValueError as e:
            click.echo(click.style(f"Error: {e}", fg="red"))
            sys.exit(1)

    click.echo("Sending to Claude for recipe extraction...")
    try:
        recipe = extract_recipe(transcript, metadata, lang=lang)
    except ValueError as e:
        click.echo(click.style(f"Error: {e}", fg="red"))
        sys.exit(1)
    except Exception as e:
        click.echo(click.style(f"API error: {e}", fg="red"))
        sys.exit(1)

    click.echo(click.style(f"Recipe extracted: {recipe.name}", fg="green"))

    html = render_recipe_html(recipe, metadata, lang=lang)

    if output:
        with open(output, "w", encoding="utf-8") as f:
            f.write(html)
        click.echo(f"Saved to {output}")
    else:
        serve_recipe(html, host=host, port=port)
