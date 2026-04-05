# yt-recipe-transcribe

Extract recipes from YouTube cooking videos and serve them as structured web pages that [MealBoard](https://www.mealboard.com/) can import.

## How it works

```
YouTube URL → transcript + metadata → AI recipe parsing → HTML with schema.org JSON-LD → local server → MealBoard imports
```

1. Extracts the video transcript (captions) and metadata (title, description, channel, thumbnail)
2. Parses the transcript into a structured recipe (via Claude API or manually with Claude Code)
3. Renders an HTML page with [schema.org Recipe](https://schema.org/Recipe) JSON-LD markup
4. Serves it on a local HTTP server so MealBoard can scrape the recipe from its built-in browser

## Installation

```bash
# Clone and set up
git clone https://github.com/<your-username>/yt-recipe-transcribe.git
cd yt-recipe-transcribe

# Create virtual environment
python -m venv .venv
source .venv/Scripts/activate  # Windows
# source .venv/bin/activate    # macOS/Linux

# Install
pip install -e .
```

## Usage

### Manual workflow (no API key needed)

If you use [Claude Code](https://claude.ai/code) or claude.ai, you don't need an API key:

```bash
# Step 1: Extract transcript from a YouTube video
yt-recipe extract "https://www.youtube.com/watch?v=VIDEO_ID" -o extracted.json

# Step 2: Ask Claude Code / claude.ai to parse extracted.json into a recipe
#         It will create a recipe.json with the structured recipe

# Step 3: Render and serve for MealBoard
yt-recipe render recipe.json
```

### Automatic workflow (requires API key)

If you have an Anthropic API key, the full pipeline runs in one command:

```bash
# Set your API key
cp .env.example .env
# Edit .env and add your key: ANTHROPIC_API_KEY=sk-ant-...

# Run the full pipeline
yt-recipe auto "https://www.youtube.com/watch?v=VIDEO_ID"
```

### Spanish (and other languages)

Works with videos in any language that has captions. Use `--lang` to set the language:

```bash
# Extract with Spanish transcript
yt-recipe extract "https://youtu.be/VIDEO_ID" --lang es -o extracted.json

# Render will auto-detect language from the JSON, or override with --lang
yt-recipe render recipe.json --lang es
```

Currently supported UI languages: English (`en`), Spanish (`es`). The recipe content itself can be in any language.

### Importing into MealBoard

The server binds to `0.0.0.0` by default, so it's accessible from other devices on your network. When the server starts, it prints URLs:

```
Recipe server running!
  Local:     http://127.0.0.1:8080
  Network:   http://192.168.1.100:8080
  Tailscale: http://100.x.x.x:8080  <-- use this in MealBoard
Press Ctrl+C to stop.
```

If you use [Tailscale](https://tailscale.com/), the Tailscale IP is auto-detected. Open the URL in MealBoard's built-in browser and tap "Import Recipe".

### CLI reference

```
yt-recipe extract <url> [--lang CODE] [-o FILE]     Extract transcript + metadata
yt-recipe render <recipe.json> [--lang CODE] [--port N] [--host ADDR] [-o FILE]  Serve recipe HTML
yt-recipe auto <url> [--lang CODE] [--port N] [--host ADDR] [-o FILE]  Full pipeline (needs API key)
```

| Option | Description |
|--------|-------------|
| `--lang, -l` | Language code for transcript/UI (default: `en`) |
| `--port` | Server port (default: `8080`) |
| `--host` | Server bind address (default: `0.0.0.0`) |
| `--output, -o` | Save to file instead of serving |

## Recipe JSON format

The `render` command expects a JSON file with this structure:

```json
{
  "recipe": {
    "name": "Recipe Name",
    "description": "Short description",
    "author": "Channel Name",
    "prep_time_minutes": 10,
    "cook_time_minutes": 30,
    "total_time_minutes": 40,
    "servings": "4 servings",
    "cuisine": "Italian",
    "category": "Dinner",
    "ingredients": [
      {"text": "2 cups flour"},
      {"text": "1 tsp salt"}
    ],
    "instructions": [
      {"text": "Preheat oven to 350F."},
      {"text": "Mix dry ingredients."}
    ],
    "notes": "Optional notes"
  },
  "metadata": {
    "title": "Video Title",
    "channel": "Channel Name",
    "thumbnail": "https://i.ytimg.com/vi/.../maxresdefault.jpg",
    "url": "https://www.youtube.com/watch?v=..."
  },
  "lang": "en"
}
```

## Requirements

- Python 3.11+
- For `auto` command: [Anthropic API key](https://console.anthropic.com/)
- For Tailscale URL detection: [Tailscale](https://tailscale.com/) installed and connected
