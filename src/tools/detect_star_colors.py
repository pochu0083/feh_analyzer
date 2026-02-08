"""Detect specific star colors (gold, silver, bronze) in hero regions."""

import cv2
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.detection.region_detector import RegionDetector


def hex_to_rgb(hex_color):
    """Convert hex color to RGB tuple."""
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def create_color_mask(image, target_rgb, tolerance=30):
    """
    Create a mask for pixels matching the target color within tolerance.

    Args:
        image: Image in BGR format
        target_rgb: Target color as (R, G, B) tuple
        tolerance: Color matching tolerance (default 30)

    Returns:
        Binary mask where matching pixels are white
    """
    # Convert BGR to RGB
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    # Create bounds
    target = np.array(target_rgb)
    lower = np.clip(target - tolerance, 0, 255).astype(np.uint8)
    upper = np.clip(target + tolerance, 0, 255).astype(np.uint8)

    # Create mask
    mask = cv2.inRange(rgb_image, lower, upper)

    return mask


def analyze_star_colors(image_path: str, tolerance=30, save_debug=True):
    """
    Analyze gold, silver, and bronze star color ratios in each hero region.

    Args:
        image_path: Path to FEH summoning screenshot
        tolerance: Color matching tolerance
        save_debug: Save debug visualization
    """
    # Define target colors
    colors = {
        'Gold': '#f8e381',      # Gold stars (5-star)
        'Silver': '#b5c5cc',    # Silver stars (4-star)
        'Bronze': '#cf8453'     # Bronze stars (3-star)
    }

    # Convert to RGB
    color_rgb = {name: hex_to_rgb(hex_val) for name, hex_val in colors.items()}

    # Define visualization colors (BGR for OpenCV)
    vis_colors = {
        'Gold': (0, 215, 255),      # Yellow/gold
        'Silver': (220, 220, 220),  # Light gray
        'Bronze': (50, 130, 255)    # Orange
    }

    # Load image
    img = cv2.imread(image_path)
    if img is None:
        print(f"Error: Could not load {image_path}")
        return

    height, width = img.shape[:2]
    print(f"\n{'='*80}")
    print(f"Star Color Detection: {Path(image_path).name}")
    print(f"Image Size: {width}x{height}")
    print(f"Color Tolerance: ±{tolerance}")
    print(f"{'='*80}\n")

    # Extract star regions
    region_detector = RegionDetector()
    star_regions = region_detector.extract_all_star_regions(img, num_heroes=5)

    # Create debug visualization
    debug_img = img.copy()

    # Analyze each region
    results = []
    for i, region_data in enumerate(star_regions):
        star_image = region_data['star_image']
        position = region_data['position']
        bbox = region_data['star_bbox']
        x, y, w, h = bbox

        region_height, region_width = star_image.shape[:2]
        total_pixels = region_width * region_height

        print(f"Hero {position + 1} - Star Region ({region_width}x{region_height} pixels)")
        print("-" * 80)

        # Detect each color
        color_stats = {}
        for color_name, target_rgb in color_rgb.items():
            # Create mask for this color
            mask = create_color_mask(star_image, target_rgb, tolerance)

            # Count matching pixels
            matching_pixels = np.count_nonzero(mask)
            percentage = (matching_pixels / total_pixels) * 100

            color_stats[color_name] = {
                'pixels': matching_pixels,
                'percentage': percentage,
                'mask': mask
            }

            # Create visualization overlay
            # Highlight matching pixels on debug image
            region_roi = debug_img[y:y+h, x:x+w]
            overlay = region_roi.copy()

            # Color the matching pixels
            overlay[mask > 0] = vis_colors[color_name]

            # Blend with original (30% opacity)
            cv2.addWeighted(overlay, 0.3, region_roi, 0.7, 0, region_roi)

            # Print stats
            bar_length = int(percentage / 2) if percentage > 0 else 0
            bar = '█' * bar_length
            print(f"  {color_name:6} ({colors[color_name]}): {percentage:5.2f}%  {bar}")

        # Determine likely rating based on color percentages
        max_color = max(color_stats.items(), key=lambda x: x[1]['percentage'])
        likely_rating = {
            'Gold': '5★',
            'Silver': '4★',
            'Bronze': '3★'
        }.get(max_color[0], '?')

        if max_color[1]['percentage'] > 1.0:  # At least 1% coverage
            print(f"  → Likely Rating: {likely_rating} (based on {max_color[0]})")
        else:
            print(f"  → No clear star color detected")

        print()

        # Draw bbox on debug image
        cv2.rectangle(debug_img, (x, y), (x+w, y+h), (0, 255, 0), 2)
        cv2.putText(debug_img, f"Hero {position+1}", (x, y-5),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)

        results.append({
            'position': position + 1,
            'colors': color_stats,
            'likely_rating': likely_rating if max_color[1]['percentage'] > 1.0 else None
        })

    print("="*80)

    # Save debug image
    if save_debug:
        debug_dir = Path("data/debug")
        debug_dir.mkdir(parents=True, exist_ok=True)

        output_path = debug_dir / f"color_detection_{Path(image_path).stem}.png"
        cv2.imwrite(str(output_path), debug_img)
        print(f"\n✓ Debug image saved: {output_path}")

        # Also save individual color masks for each region
        for i, region_data in enumerate(star_regions):
            star_image = region_data['star_image']
            position = region_data['position']

            # Create combined mask visualization
            mask_vis = np.zeros_like(star_image)

            for color_name, target_rgb in color_rgb.items():
                mask = create_color_mask(star_image, target_rgb, tolerance)
                mask_vis[mask > 0] = vis_colors[color_name]

            mask_path = debug_dir / f"color_mask_hero{position+1}_{Path(image_path).stem}.png"
            cv2.imwrite(str(mask_path), mask_vis)

        print(f"✓ Individual color masks saved for each hero")

    return results


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Detect gold/silver/bronze star colors in FEH screenshots"
    )
    parser.add_argument(
        "image",
        help="Path to FEH summoning screenshot"
    )
    parser.add_argument(
        "--tolerance",
        type=int,
        default=30,
        help="Color matching tolerance (default: 30)"
    )
    parser.add_argument(
        "--no-debug",
        action="store_true",
        help="Don't save debug images"
    )

    args = parser.parse_args()

    if not Path(args.image).exists():
        print(f"Error: File not found: {args.image}")
        sys.exit(1)

    analyze_star_colors(args.image, tolerance=args.tolerance, save_debug=not args.no_debug)


if __name__ == "__main__":
    main()
