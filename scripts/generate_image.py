#!/usr/bin/env python3
"""
Generate images from text prompts using Gemini API.

Works in two modes:
1. SIMPLE MODE (default): Just generate images from prompts
2. BRANDED MODE: When --brand-config or --reference is provided, incorporates brand assets

Usage:
    # Simple image generation
    python generate_image.py "A cat in space" cat.png
    python generate_image.py "Epic landscape" landscape.png --aspect 16:9 --size 2K

    # Branded image generation (only when explicitly requested)
    python generate_image.py "Product banner" banner.png --brand-config brand.json
    python generate_image.py "Logo showcase" logo.png --reference logo.png --reference icon.png

Environment:
    GEMINI_API_KEY - Required API key
    DYLD_LIBRARY_PATH - May need /opt/homebrew/lib for cairo on macOS (branded mode only)
"""

import argparse
import base64
import json
import os
import sys
from pathlib import Path

from google import genai
from google.genai import types


def load_image_as_bytes(image_path: str) -> tuple[bytes, str]:
    """Load an image file and return bytes with mime type."""
    path = Path(image_path)
    suffix = path.suffix.lower()

    mime_types = {
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.gif': 'image/gif',
        '.webp': 'image/webp',
    }

    mime_type = mime_types.get(suffix, 'image/png')

    with open(path, 'rb') as f:
        image_data = f.read()

    return image_data, mime_type


def build_brand_context(brand_config: dict) -> str:
    """Build a structured brand context string from config."""
    parts = ["=== BRAND STYLE GUIDE ===\n"]

    if 'name' in brand_config:
        parts.append(f"Brand Name: {brand_config['name']}\n")

    if 'colors' in brand_config:
        parts.append("\nCOLOR PALETTE:")
        for color_name, color_value in brand_config['colors'].items():
            parts.append(f"  - {color_name}: {color_value}")

    if 'typography' in brand_config:
        parts.append("\n\nTYPOGRAPHY:")
        typo = brand_config['typography']
        if isinstance(typo, dict):
            for key, value in typo.items():
                parts.append(f"  - {key}: {value}")
        else:
            parts.append(f"  {typo}")

    if 'style_rules' in brand_config:
        parts.append("\n\nSTYLE RULES:")
        for rule in brand_config['style_rules']:
            parts.append(f"  - {rule}")

    if 'logo_description' in brand_config:
        parts.append(f"\n\nLOGO DESCRIPTION:\n{brand_config['logo_description']}")

    if 'mood' in brand_config:
        parts.append(f"\n\nBRAND MOOD/TONE: {brand_config['mood']}")

    parts.append("\n\n=== END BRAND GUIDE ===\n")

    return '\n'.join(parts)


def generate_image(
    prompt: str,
    output_path: str,
    model: str = "gemini-2.5-flash-image",
    aspect_ratio: str | None = None,
    image_size: str | None = None,
    reference_images: list[str] | None = None,
    brand_config_path: str | None = None,
) -> str | None:
    """Generate an image from a text prompt.

    Args:
        prompt: Text description of the image to generate
        output_path: Path to save the generated image
        model: Gemini model to use
        aspect_ratio: Aspect ratio (1:1, 16:9, 9:16, etc.)
        image_size: Resolution (1K, 2K, 4K - 4K only for pro model)
        reference_images: Optional list of reference image paths (activates branded mode)
        brand_config_path: Optional path to brand config JSON (activates branded mode)

    Returns:
        Any text response from the model, or None
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY environment variable not set")

    client = genai.Client(api_key=api_key)

    # Determine if we're in branded mode
    branded_mode = bool(reference_images or brand_config_path)

    # Build the content
    if branded_mode:
        content_parts = []

        # Add brand context if provided
        if brand_config_path:
            with open(brand_config_path, 'r') as f:
                brand_config = json.load(f)
            brand_context = build_brand_context(brand_config)
            content_parts.append(brand_context)

        # Add reference images if provided
        if reference_images:
            content_parts.append("\nREFERENCE IMAGES (use these as visual brand references):\n")
            for img_path in reference_images:
                img_data, mime_type = load_image_as_bytes(img_path)
                img_name = Path(img_path).name
                content_parts.append(f"[Reference: {img_name}]")
                content_parts.append(
                    types.Part.from_bytes(
                        data=img_data,
                        mime_type=mime_type
                    )
                )

        # Add enhanced prompt for branded mode
        enhanced_prompt = f"""
TASK: Generate an image based on the following request, incorporating the brand guidelines and visual references provided above.

USER REQUEST:
{prompt}

IMPORTANT:
1. Use the colors specified in the brand palette
2. Match the typography style described
3. Incorporate visual elements from reference images
4. Maintain the brand mood and aesthetic

Generate the image now.
"""
        content_parts.append(enhanced_prompt)
        contents = content_parts
    else:
        # Simple mode - just the prompt
        contents = [prompt]

    # Build config
    config_kwargs = {"response_modalities": ["TEXT", "IMAGE"]}

    image_config_kwargs = {}
    if aspect_ratio:
        image_config_kwargs["aspect_ratio"] = aspect_ratio
    if image_size:
        image_config_kwargs["image_size"] = image_size

    if image_config_kwargs:
        config_kwargs["image_config"] = types.ImageConfig(**image_config_kwargs)

    config = types.GenerateContentConfig(**config_kwargs)

    response = client.models.generate_content(
        model=model,
        contents=contents,
        config=config,
    )

    text_response = None
    image_saved = False

    for part in response.parts:
        if part.text is not None:
            text_response = part.text
        elif part.inline_data is not None:
            image = part.as_image()
            image.save(output_path)
            image_saved = True

    if not image_saved:
        raise RuntimeError("No image was generated. Check your prompt and try again.")

    return text_response


def main():
    parser = argparse.ArgumentParser(
        description="Generate images from text prompts using Gemini API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Simple generation
  %(prog)s "A sunset over mountains" sunset.png
  %(prog)s "A futuristic city" city.png --aspect 16:9 --model gemini-3-pro-image-preview

  # Branded generation (only when you explicitly provide brand assets)
  %(prog)s "Product banner" banner.png --brand-config my_brand.json
  %(prog)s "Logo showcase" out.png --reference logo.png --reference icon.png
"""
    )
    parser.add_argument("prompt", help="Text prompt describing the image")
    parser.add_argument("output", help="Output file path (e.g., output.png)")
    parser.add_argument(
        "--model", "-m",
        default="gemini-2.5-flash-image",
        choices=["gemini-2.5-flash-image", "gemini-3-pro-image-preview"],
        help="Model to use (default: gemini-2.5-flash-image)"
    )
    parser.add_argument(
        "--aspect", "-a",
        choices=["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"],
        help="Aspect ratio"
    )
    parser.add_argument(
        "--size", "-s",
        choices=["1K", "2K", "4K"],
        help="Image resolution (4K only available with pro model)"
    )
    parser.add_argument(
        "--reference", "-r",
        action="append",
        dest="references",
        help="Path to reference image for branding (can be used multiple times)"
    )
    parser.add_argument(
        "--brand-config", "-b",
        dest="brand_config",
        help="Path to brand configuration JSON file"
    )

    args = parser.parse_args()

    # Inform user of mode
    if args.references or args.brand_config:
        print("Mode: Branded image generation")
    else:
        print("Mode: Simple image generation")

    try:
        text = generate_image(
            prompt=args.prompt,
            output_path=args.output,
            model=args.model,
            aspect_ratio=args.aspect,
            image_size=args.size,
            reference_images=args.references,
            brand_config_path=args.brand_config,
        )

        print(f"Image saved to: {args.output}")
        if text:
            print(f"Model response: {text}")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
