"""Analyze color ratios with new silver color #a0bbc3."""

import cv2
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def analyze_color_percentages(image: np.ndarray, silver_rgb: np.ndarray) -> dict:
    """
    Calculate gold, silver, and bronze color percentages in an image.

    Args:
        image: Image in BGR format
        silver_rgb: RGB values for silver color

    Returns:
        Dictionary with 'gold', 'silver', 'bronze' percentages
    """
    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Define target colors
    gold_rgb = np.array([248, 227, 129])    # #f8e381 - 5★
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


def analyze_star_rating_templates(star_rating: int, silver_rgb: np.ndarray):
    """
    Analyze all templates for a specific star rating.

    Args:
        star_rating: 0, 3, 4, or 5
        silver_rgb: RGB values for silver color
    """
    template_dir = Path(f"templates/{star_rating}star")

    if not template_dir.exists():
        print(f"Warning: Template directory not found: {template_dir}")
        return {}

    # Get all template files
    template_files = sorted(template_dir.glob("*.png"))

    if len(template_files) == 0:
        print(f"Warning: No templates found in {template_dir}")
        return {}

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
        colors = analyze_color_percentages(image, silver_rgb)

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

    return position_results


def main():
    """Analyze all star rating templates with new silver color."""
    # New silver color: #a0bbc3 (160, 187, 195)
    silver_rgb = np.array([160, 187, 195])

    print(f"\n{'#'*70}")
    print("# COLOR ANALYSIS WITH NEW SILVER: #a0bbc3 (160, 187, 195)")
    print(f"{'#'*70}")

    # Analyze each star rating
    results = {}
    for rating in [0, 3, 4, 5]:
        results[rating] = analyze_star_rating_templates(rating, silver_rgb)

    # Calculate recommended thresholds
    print(f"\n{'#'*70}")
    print("# RECOMMENDED THRESHOLDS")
    print(f"{'#'*70}\n")

    if 0 in results and 4 in results:
        bg_silver = results[0]  # Background (0-star)
        star4_silver = results[4]  # 4-star

        print("Position-specific silver thresholds (background vs 4-star):\n")
        print("Position | Background | 4-Star  | Midpoint | Recommended")
        print("-" * 70)

        for pos in sorted(set(bg_silver.keys()) | set(star4_silver.keys())):
            bg = bg_silver.get(pos, {}).get('silver', 0)
            s4 = star4_silver.get(pos, {}).get('silver', 0)

            if bg > 0 or s4 > 0:
                midpoint = (bg + s4) / 2
                recommended = midpoint / 100  # Convert to ratio

                print(f"Hero {pos+1}  | {bg:7.2f}%   | {s4:7.2f}% | {midpoint:7.2f}% | {recommended:.4f}")

    print(f"\n{'#'*70}\n")


if __name__ == "__main__":
    main()
