"""Analyze dominant colors in star regions to determine star rating."""

import cv2
import numpy as np
from pathlib import Path
import sys
from collections import Counter

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def analyze_color_distribution(image_path: str):
    """
    Analyze the color distribution in a star region image.

    Args:
        image_path: Path to star region image
    """
    # Load image
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not load {image_path}")
        return

    height, width = img.shape[:2]
    print(f"\n{'='*60}")
    print(f"Analyzing: {Path(image_path).name}")
    print(f"Size: {width}x{height}")
    print(f"{'='*60}\n")

    # Convert to HSV for better color analysis
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)

    # Also get RGB values
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

    # Analyze ALL pixels (not just brightest - they're just highlights)
    all_pixels_hsv = hsv.reshape(-1, 3)
    all_pixels_rgb = rgb.reshape(-1, 3)

    # Also analyze mid-brightness pixels (star body, not highlights)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    mid_lower = np.percentile(gray, 40)  # 40-70th percentile
    mid_upper = np.percentile(gray, 70)
    mid_mask = (gray > mid_lower) & (gray < mid_upper)
    mid_pixels_hsv = hsv[mid_mask]

    print(f"Total pixels: {width * height:,}")
    print(f"Mid-brightness pixels (40-70%): {len(mid_pixels_hsv):,}")
    print()

    # Analyze HSV distribution of ALL pixels
    print("HSV Analysis (ALL Pixels):")
    print("-" * 40)

    hues = all_pixels_hsv[:, 0]
    saturations = all_pixels_hsv[:, 1]
    values = all_pixels_hsv[:, 2]

    print(f"Hue        - Mean: {np.mean(hues):6.1f}, Median: {np.median(hues):6.1f}, Std: {np.std(hues):6.1f}")
    print(f"Saturation - Mean: {np.mean(saturations):6.1f}, Median: {np.median(saturations):6.1f}, Std: {np.std(saturations):6.1f}")
    print(f"Value      - Mean: {np.mean(values):6.1f}, Median: {np.median(values):6.1f}, Std: {np.std(values):6.1f}")
    print()

    # RGB Analysis
    print("RGB Analysis (ALL Pixels):")
    print("-" * 40)

    reds = all_pixels_rgb[:, 0]
    greens = all_pixels_rgb[:, 1]
    blues = all_pixels_rgb[:, 2]

    print(f"Red   - Mean: {np.mean(reds):6.1f}, Median: {np.median(reds):6.1f}, Std: {np.std(reds):6.1f}")
    print(f"Green - Mean: {np.mean(greens):6.1f}, Median: {np.median(greens):6.1f}, Std: {np.std(greens):6.1f}")
    print(f"Blue  - Mean: {np.mean(blues):6.1f}, Median: {np.median(blues):6.1f}, Std: {np.std(blues):6.1f}")
    print()

    # Determine dominant color category based on HSV
    median_hue = np.median(hues)
    median_sat = np.median(saturations)
    median_val = np.median(values)

    print("Color Classification:")
    print("-" * 40)

    # Classify based on hue and saturation
    if median_sat < 50:
        color_name = "SILVER/WHITE (Low saturation)"
        likely_rating = "4★ or 5★ (lighting dependent)"
    elif 10 <= median_hue <= 30:
        if median_sat > 100:
            color_name = "GOLD/YELLOW (High saturation)"
            likely_rating = "5★"
        else:
            color_name = "BROWN/BRONZE (Medium saturation)"
            likely_rating = "3★"
    elif median_hue < 10 or median_hue > 170:
        color_name = "RED/ORANGE"
        likely_rating = "3★ or background"
    else:
        color_name = f"OTHER (Hue: {median_hue:.0f})"
        likely_rating = "Unknown"

    print(f"Dominant Color: {color_name}")
    print(f"Likely Rating:  {likely_rating}")
    print()

    # Also analyze mid-brightness pixels separately
    if len(mid_pixels_hsv) > 0:
        mid_hues = mid_pixels_hsv[:, 0]
        mid_sats = mid_pixels_hsv[:, 1]
        mid_vals = mid_pixels_hsv[:, 2]

        median_mid_hue = np.median(mid_hues)
        median_mid_sat = np.median(mid_sats)

        print("Mid-Brightness Pixels Analysis (Star Body):")
        print("-" * 40)
        print(f"Median Hue: {median_mid_hue:.1f}, Median Saturation: {median_mid_sat:.1f}")

        if median_mid_sat < 40:
            mid_color = "SILVER (Low sat)"
            mid_rating = "Likely 4★"
        elif 10 <= median_mid_hue <= 30:
            if median_mid_sat > 80:
                mid_color = "GOLD (High sat)"
                mid_rating = "Likely 5★"
            else:
                mid_color = "BROWN/BRONZE"
                mid_rating = "Likely 3★"
        else:
            mid_color = f"Other (H:{median_mid_hue:.0f})"
            mid_rating = "?"

        print(f"Mid-tone Color: {mid_color}")
        print(f"Mid-tone Rating: {mid_rating}")
        print()

    # Hue distribution histogram
    print("Hue Distribution (ranges):")
    print("-" * 40)

    hue_ranges = [
        (0, 10, "Red/Orange"),
        (10, 30, "Yellow/Gold/Brown"),
        (30, 80, "Green"),
        (80, 130, "Blue"),
        (130, 170, "Purple"),
        (170, 180, "Red/Pink")
    ]

    for low, high, name in hue_ranges:
        count = np.sum((hues >= low) & (hues < high))
        percentage = (count / len(hues)) * 100 if len(hues) > 0 else 0
        if percentage > 5:  # Only show significant ranges
            bar = '█' * int(percentage / 2)
            print(f"{name:20} ({low:3d}-{high:3d}): {percentage:5.1f}% {bar}")

    print()

    # Saturation distribution
    print("Saturation Distribution:")
    print("-" * 40)

    sat_ranges = [
        (0, 50, "Very Low (White/Gray/Silver)"),
        (50, 100, "Low (Desaturated)"),
        (100, 180, "Medium (Moderate color)"),
        (180, 255, "High (Vivid color)")
    ]

    for low, high, name in sat_ranges:
        count = np.sum((saturations >= low) & (saturations < high))
        percentage = (count / len(saturations)) * 100 if len(saturations) > 0 else 0
        if percentage > 5:
            bar = '█' * int(percentage / 2)
            print(f"{name:35} ({low:3d}-{high:3d}): {percentage:5.1f}% {bar}")

    print()
    print("="*60)


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Analyze color distribution in star region images"
    )
    parser.add_argument(
        "images",
        nargs="+",
        help="Path(s) to star region image(s)"
    )

    args = parser.parse_args()

    for image_path in args.images:
        if not Path(image_path).exists():
            print(f"Error: File not found: {image_path}")
            continue

        analyze_color_distribution(image_path)


if __name__ == "__main__":
    main()
