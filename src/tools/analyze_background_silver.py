"""Analyze background silver percentage from 0-star templates."""

import cv2
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def analyze_silver_percentage(image: np.ndarray) -> float:
    """
    Calculate silver color percentage in an image.

    Args:
        image: Image in BGR format

    Returns:
        Silver percentage (0-100)
    """
    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Define silver color
    silver_rgb = np.array([181, 197, 204])  # #b5c5cc
    tolerance = 30

    # Create mask
    lower = np.clip(silver_rgb - tolerance, 0, 255).astype(np.uint8)
    upper = np.clip(silver_rgb + tolerance, 0, 255).astype(np.uint8)
    mask = cv2.inRange(rgb_image, lower, upper)

    # Calculate percentage
    total_pixels = image.shape[0] * image.shape[1]
    silver_pixels = np.count_nonzero(mask)
    percentage = (silver_pixels / total_pixels) * 100

    return percentage


def main():
    """Analyze all 0-star templates to get baseline silver percentages."""
    template_dir = Path("templates/0star")

    if not template_dir.exists():
        print(f"Error: Template directory not found: {template_dir}")
        print("Please extract 0-star templates first:")
        print("  python -m src.tools.batch_extract_templates unopened_template.png 0")
        sys.exit(1)

    # Get all template files
    template_files = sorted(template_dir.glob("*.png"))

    if len(template_files) == 0:
        print(f"Error: No templates found in {template_dir}")
        sys.exit(1)

    print(f"\n{'='*70}")
    print("Background Silver Analysis (0-star templates)")
    print(f"{'='*70}\n")

    # Analyze each template
    hero_percentages = {}

    for template_path in template_files:
        # Load template
        image = cv2.imread(str(template_path))
        if image is None:
            print(f"Warning: Could not load {template_path}")
            continue

        # Extract hero position from filename (assumes format: *_hero1.png, *_hero2.png, etc.)
        filename = template_path.stem
        if "hero" in filename:
            hero_num = int(filename.split("hero")[1].split("_")[0].split(".")[0])
            hero_position = hero_num - 1  # Convert to 0-based index
        else:
            print(f"Warning: Could not extract hero position from {filename}")
            continue

        # Analyze silver percentage
        silver_pct = analyze_silver_percentage(image)

        hero_percentages[hero_position] = silver_pct
        print(f"Hero {hero_num} (position {hero_position}): {silver_pct:.2f}% silver")

    # Calculate statistics
    if len(hero_percentages) > 0:
        avg_silver = np.mean(list(hero_percentages.values()))
        min_silver = min(hero_percentages.values())
        max_silver = max(hero_percentages.values())

        print(f"\n{'-'*70}")
        print("Statistics:")
        print(f"  Average background silver: {avg_silver:.2f}%")
        print(f"  Minimum: {min_silver:.2f}%")
        print(f"  Maximum: {max_silver:.2f}%")
        print(f"  Range: {max_silver - min_silver:.2f}%")

        print(f"\n{'-'*70}")
        print("Recommended 4-star thresholds (background + margin):")
        print("(Use background + 5-8% as threshold)")
        print()

        # Sort by position for display
        for pos in sorted(hero_percentages.keys()):
            bg_silver = hero_percentages[pos]
            # Suggest threshold as background + 5-8%
            threshold_low = bg_silver + 5
            threshold_high = bg_silver + 8
            print(f"  Hero {pos+1}: Background={bg_silver:.2f}% → Threshold: {threshold_low:.2f}%-{threshold_high:.2f}%")

        print(f"\n{'-'*70}")
        print("Position-specific thresholds for star_detector.py:")
        print()
        print("# Position-specific silver thresholds (accounting for background brightness)")
        print("position_silver_thresholds = {")
        for pos in sorted(hero_percentages.keys()):
            bg_silver = hero_percentages[pos]
            threshold = (bg_silver + 6) / 100  # Background + 6%, convert to ratio
            print(f"    {pos}: {threshold:.4f},  # Hero {pos+1}: {bg_silver:.2f}% background + 6%")
        print("}")

        print(f"\n{'='*70}\n")


if __name__ == "__main__":
    main()
