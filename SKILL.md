---
name: gemini-imagegen
description: Generate images using Google Gemini API. Use when user asks to generate, create, or make an image, picture, illustration, artwork, or visual content. "Nano Banana" = gemini-3-pro-image-preview (high quality). "Nano Banana Light" = gemini-2.5-flash-image (fast/cheap).
---
# Gemini Image Generation

Generate high-quality images using Google's Gemini models with native image generation capabilities.

## Setup

**Environment variable required:** `GEMINI_API_KEY`

## Supported Models

| Alias | Model | Best For | Max Resolution |
|-------|-------|----------|----------------|
| **Nano Banana** | `gemini-3-pro-image-preview` | Quality, 4K support | 4096px |
| **Nano Banana Light** | `gemini-2.5-flash-image` | Speed, budget | 1024px |

## Quick Start

Generate an image:
```bash
python ~/.claude/skills/gemini-imagegen/scripts/generate_image.py "A cat in space" cat.png
```

With options:
```bash
python ~/.claude/skills/gemini-imagegen/scripts/generate_image.py \
  "Epic mountain landscape" \
  landscape.png \
  --aspect 16:9 \
  --size 2K
```

Using Nano Banana (pro model) for higher quality:
```bash
python ~/.claude/skills/gemini-imagegen/scripts/generate_image.py \
  "A futuristic cityscape" \
  city.png \
  --model gemini-3-pro-image-preview \
  --aspect 16:9 \
  --size 4K
```

## Two Modes

The script operates in two modes:

### 1. Simple Mode (Default)
Just generates images from your prompt. No branding, no corporate colors, just creative image generation.

```bash
python generate_image.py "A sunset over mountains" sunset.png
```

### 2. Branded Mode (Explicit Only)
Activated **only when you explicitly provide** `--brand-config` or `--reference` flags. Incorporates brand assets, colors, and style guidelines.

```bash
# With brand config
python generate_image.py "Product banner" banner.png --brand-config brand.json

# With reference images
python generate_image.py "Logo showcase" out.png --reference logo.png --reference icon.png

# With both
python generate_image.py "Marketing banner" banner.png \
  --brand-config brand.json \
  --reference logo.png \
  --aspect 16:9
```

## Configuration Options

| Parameter | Options | Default | Description |
|-----------|---------|---------|-------------|
| `--model`, `-m` | `gemini-2.5-flash-image`, `gemini-3-pro-image-preview` | `gemini-2.5-flash-image` | Model to use |
| `--aspect`, `-a` | `1:1`, `2:3`, `3:2`, `3:4`, `4:3`, `4:5`, `5:4`, `9:16`, `16:9`, `21:9` | None | Aspect ratio |
| `--size`, `-s` | `1K`, `2K`, `4K` | None | Resolution (4K only with pro model) |
| `--reference`, `-r` | Path to image | None | Reference image (can use multiple times) |
| `--brand-config`, `-b` | Path to JSON | None | Brand configuration file |

## Brand Config Format

When using branded mode, create a JSON file with your brand guidelines:

```json
{
  "name": "Your Brand",
  "colors": {
    "primary": "#1A73E8",
    "secondary": "#34A853",
    "accent": "#EA4335"
  },
  "typography": {
    "font_family": "Inter, sans-serif",
    "headings": "Bold, tight letter-spacing"
  },
  "logo_description": "Describe your logo visually for the AI",
  "style_rules": [
    "Use generous white space",
    "Professional, clean aesthetic"
  ],
  "mood": "Professional, trustworthy, modern"
}
```

## Core API Pattern

```python
from google import genai
from google.genai import types

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

config = types.GenerateContentConfig(
    response_modalities=["TEXT", "IMAGE"],
    image_config=types.ImageConfig(
        aspect_ratio="16:9",
        image_size="2K"
    )
)

response = client.models.generate_content(
    model="gemini-2.5-flash-image",
    contents=["A beautiful sunset over mountains"],
    config=config,
)

# Save generated image
for part in response.parts:
    if part.inline_data is not None:
        image = part.as_image()
        image.save("output.png")
```

## Best Practices

### Prompt Engineering
- Be descriptive: "a golden retriever puppy playing in colorful autumn leaves, warm afternoon sunlight filtering through trees"
- Specify style: "digital art", "photorealistic", "watercolor painting", "oil painting"
- Include mood/atmosphere: "serene", "dramatic", "whimsical", "mysterious"

### For Branded Content
- Include specific hex color codes in your prompt
- Describe logo placement: "logo in top left corner"
- Specify typography style: "clean sans-serif headings"
- Reference your brand mood: "professional", "playful", "luxurious"

**Note:** AI image generation cannot perfectly replicate logos. For production use, composite actual vector assets onto generated images.

## Notes

- Requires `GEMINI_API_KEY` environment variable
- Generated images include SynthID watermarks
- Generation typically takes 5-15 seconds
- Branding is **never applied automatically** - only when explicitly requested via flags
