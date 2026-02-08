"""Extract star templates from images where all heroes have the same star rating."""

import cv2
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.detection.region_detector import RegionDetector


def extract_templates(image_path: str, star_rating: int):
    """
    Extract star templates from all 5 regions and save to corresponding folder.

    Args:
        image_path: Path to screenshot where all heroes have same star rating
        star_rating: 0, 3, 4, or 5
    """
    # Load image
    image = cv2.imread(image_path)
    if image is None:
        print(f"Error: Could not load image: {image_path}")
        return

    # Extract star regions
    region_detector = RegionDetector()
    star_regions = region_detector.extract_all_star_regions(image, num_heroes=5)

    if len(star_regions) == 0:
        print("Error: No star regions found. Please define regions first using:")
        print("  python -m src.tools.define_star_regions <image>")
        return

    # Create output directory
    template_base = Path("templates")
    output_dir = template_base / f"{star_rating}star"
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate base filename from input image
    base_name = Path(image_path).stem

    print(f"\n{'='*70}")
    print(f"Extracting {star_rating}-star templates from {Path(image_path).name}")
    print(f"{'='*70}")

    # Save each region
    for i, region_data in enumerate(star_regions):
        star_image = region_data['star_image']
        position = region_data['position']

        # Generate filename
        filename = f"{base_name}_hero{position+1}.png"
        output_path = output_dir / filename

        # Save
        cv2.imwrite(str(output_path), star_image)
        print(f"  Hero {position+1}: Saved to {output_path}")

    print(f"\n✓ Extracted {len(star_regions)} templates to {output_dir}")
    print(f"{'='*70}\n")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Extract star templates from images with uniform star ratings"
    )
    parser.add_argument(
        "image",
        help="Path to screenshot where all heroes have the same star rating"
    )
    parser.add_argument(
        "rating",
        type=int,
        choices=[0, 3, 4, 5],
        help="Star rating (0=unopened, 3/4/5=stars)"
    )

    args = parser.parse_args()

    if not Path(args.image).exists():
        print(f"Error: Image file not found: {args.image}")
        sys.exit(1)

    extract_templates(args.image, args.rating)


if __name__ == "__main__":
    main()
