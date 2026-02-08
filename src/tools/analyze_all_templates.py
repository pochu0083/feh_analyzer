"""Analyze color ratios (gold, silver, bronze) from all star templates."""

import cv2
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def analyze_color_percentages(image: np.ndarray) -> dict:
    """
    Calculate gold, silver, and bronze color percentages in an image.

    Args:
        image: Image in BGR format

    Returns:
        Dictionary with 'gold', 'silver', 'bronze' percentages
    """
    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Define target colors
    gold_rgb = np.array([248, 227, 129])    # #f8e381 - 5★
    silver_rgb = np.array([181, 197, 204])  # #b5c5cc - 4★
    bronze_rgb = np.array([207, 132, 83])   # #cf8453 - 3★

    tolerance = 30

    # Create color masks
    def create_mask(target):
        lower = np.clip(target - tolerance, 0, 255).astype(np.uint8)
        upper = np.clip(target + tolerance, 0, 255).astype(np.uint8)
        return cv2.inRange(rgb_image, lower, upper)

    gold_mask = create_mask(gold_rgb)
    silver_mask = create_mask(silver_rgb)
    bronze_mask = create_mask(bronze_rgb)

    # Calculate percentages
    total_pixels = image.shape[0] * image.shape[1]
    gold_pct = (np.count_nonzero(gold_mask) / total_pixels) * 100
    silver_pct = (np.count_nonzero(silver_mask) / total_pixels) * 100
    bronze_pct = (np.count_nonzero(bronze_mask) / total_pixels) * 100

    return {
        'gold': gold_pct,
        'silver': silver_pct,
        'bronze': bronze_pct
    }


def analyze_star_rating_templates(star_rating: int):
    """
    Analyze all templates for a specific star rating.

    Args:
        star_rating: 0, 3, 4, or 5
    """
    template_dir = Path(f"templates/{star_rating}star")

    if not template_dir.exists():
        print(f"Warning: Template directory not found: {template_dir}")
        return

    # Get all template files
    template_files = sorted(template_dir.glob("*.png"))

    if len(template_files) == 0:
        print(f"Warning: No templates found in {template_dir}")
        return

    print(f"\n{'='*70}")
    print(f"{star_rating}-Star Templates Analysis")
    print(f"{'='*70}\n")

    # Track per-position results
    position_results = {}

    for template_path in template_files:
        # Load template
        image = cv2.imread(str(template_path))
        if image is None:
            print(f"Warning: Could not load {template_path}")
            continue

        # Extract hero position from filename
        filename = template_path.stem
        if "hero" in filename:
            hero_num = int(filename.split("hero")[1].split("_")[0].split(".")[0])
            hero_position = hero_num - 1
        else:
            print(f"Warning: Could not extract hero position from {filename}")
            continue

        # Analyze colors
        colors = analyze_color_percentages(image)

        position_results[hero_position] = colors

        print(f"Hero {hero_num} (position {hero_position}):")
        print(f"  Gold:   {colors['gold']:6.2f}%")
        print(f"  Silver: {colors['silver']:6.2f}%")
        print(f"  Bronze: {colors['bronze']:6.2f}%")

    # Calculate statistics
    if len(position_results) > 0:
        print(f"\n{'-'*70}")
        print("Statistics:")

        for color in ['gold', 'silver', 'bronze']:
            values = [res[color] for res in position_results.values()]
            avg = np.mean(values)
            min_val = min(values)
            max_val = max(values)

            print(f"\n  {color.capitalize()}:")
            print(f"    Average: {avg:6.2f}%")
            print(f"    Min:     {min_val:6.2f}%")
            print(f"    Max:     {max_val:6.2f}%")
            print(f"    Range:   {max_val - min_val:6.2f}%")


def main():
    """Analyze all star rating templates."""
    print(f"\n{'#'*70}")
    print("# COMPREHENSIVE TEMPLATE COLOR ANALYSIS")
    print(f"{'#'*70}")

    # Analyze each star rating
    for rating in [5, 4, 3, 0]:
        analyze_star_rating_templates(rating)

    print(f"\n{'#'*70}")
    print("# SUMMARY & RECOMMENDATIONS")
    print(f"{'#'*70}\n")

    print("Key Observations:")
    print("  - Check if 5-star gold % is consistently ≥4%")
    print("  - Check if 3-star bronze % is consistently ≥4%")
    print("  - Check if 4-star silver % varies by position (due to background)")
    print("  - Position-specific thresholds may be needed for accurate detection")

    print(f"\n{'#'*70}\n")


if __name__ == "__main__":
    main()
