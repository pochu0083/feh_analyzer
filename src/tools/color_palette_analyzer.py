"""Extract top colors from each hero star region."""

import cv2
import numpy as np
from pathlib import Path
import sys
from collections import Counter

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.detection.region_detector import RegionDetector


def rgb_to_hex(r, g, b):
    """Convert RGB to hex color code."""
    return f"#{r:02x}{g:02x}{b:02x}"


def get_top_colors(image, n_colors=3):
    """
    Get the top N most common colors in an image.

    Args:
        image: Image array (BGR format from OpenCV)
        n_colors: Number of top colors to return

    Returns:
        List of tuples (hex_color, percentage, rgb_tuple)
    """
    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Reshape to list of pixels
    pixels = rgb_image.reshape(-1, 3)

    # Quantize colors to reduce similar shades (optional)
    # Round to nearest 16 to reduce color variations
    quantized = (pixels // 16) * 16

    # Convert to tuples for counting
    pixel_tuples = [tuple(pixel) for pixel in quantized]

    # Count occurrences
    color_counts = Counter(pixel_tuples)

    # Get top N colors
    top_colors = color_counts.most_common(n_colors)

    # Calculate total pixels
    total_pixels = len(pixel_tuples)

    # Format results
    results = []
    for (r, g, b), count in top_colors:
        hex_color = rgb_to_hex(r, g, b)
        percentage = (count / total_pixels) * 100
        results.append((hex_color, percentage, (r, g, b)))

    return results


def analyze_image_regions(image_path: str):
    """
    Analyze top colors in each of the 5 hero star regions.

    Args:
        image_path: Path to FEH summoning screenshot
    """
    # Load image
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not load {image_path}")
        return

    height, width = img.shape[:2]
    print(f"\n{'='*70}")
    print(f"Color Palette Analysis: {Path(image_path).name}")
    print(f"Image Size: {width}x{height}")
    print(f"{'='*70}\n")

    # Extract star regions using the region detector
    region_detector = RegionDetector()
    star_regions = region_detector.extract_all_star_regions(img, num_heroes=5)

    # Analyze each region
    for i, region_data in enumerate(star_regions):
        star_image = region_data['star_image']
        position = region_data['position']
        h, w = star_image.shape[:2]

        print(f"Hero {position + 1} Star Region ({w}x{h} pixels)")
        print("-" * 70)

        # Get top 3 colors
        top_colors = get_top_colors(star_image, n_colors=3)

        for rank, (hex_color, percentage, (r, g, b)) in enumerate(top_colors, 1):
            # Create color preview bar
            bar_length = int(percentage / 2)  # Scale to fit
            bar = '█' * bar_length

            print(f"  {rank}. {hex_color}  RGB({r:3d}, {g:3d}, {b:3d})  "
                  f"{percentage:5.1f}%  {bar}")

        print()

    print("="*70)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Analyze top colors in hero star regions"
    )
    parser.add_argument(
        "image",
        help="Path to FEH summoning screenshot"
    )

    args = parser.parse_args()

    if not Path(args.image).exists():
        print(f"Error: File not found: {args.image}")
        sys.exit(1)

    analyze_image_regions(args.image)


if __name__ == "__main__":
    main()
