"""Crop all templates to their bottom half for more consistent detection."""

import cv2
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


def halve_template(image: np.ndarray) -> np.ndarray:
    """
    Crop image to bottom half.

    Args:
        image: Input image

    Returns:
        Bottom half of the image
    """
    height = image.shape[0]
    half_height = height // 2

    # Keep bottom half
    return image[half_height:, :]


def halve_all_templates():
    """Halve all templates in all star rating directories."""
    template_base = Path("templates")

    for rating in [0, 3, 4, 5]:
        template_dir = template_base / f"{rating}star"

        if not template_dir.exists():
            print(f"Warning: Template directory not found: {template_dir}")
            continue

        # Get all PNG files
        template_files = sorted(template_dir.glob("*.png"))

        if len(template_files) == 0:
            print(f"Warning: No templates found in {template_dir}")
            continue

        print(f"\n{'='*70}")
        print(f"Halving {rating}-star templates")
        print(f"{'='*70}\n")

        for template_path in template_files:
            # Load template
            image = cv2.imread(str(template_path))
            if image is None:
                print(f"Warning: Could not load {template_path}")
                continue

            original_height = image.shape[0]

            # Halve the template
            halved = halve_template(image)
            new_height = halved.shape[0]

            # Overwrite original
            cv2.imwrite(str(template_path), halved)

            print(f"  {template_path.name}: {original_height}px → {new_height}px")

        print(f"\n✓ Halved {len(template_files)} templates in {template_dir}")


def main():
    """Main entry point."""
    print(f"\n{'#'*70}")
    print("# HALVE ALL TEMPLATES (Keep Bottom Half)")
    print(f"{'#'*70}\n")

    print("This will crop all templates to their bottom half.")
    print("This operation will OVERWRITE the original templates.")
    print()

    response = input("Continue? (y/n): ")
    if response.lower() != 'y':
        print("Cancelled.")
        return

    halve_all_templates()

    print(f"\n{'#'*70}")
    print("# DONE!")
    print(f"{'#'*70}\n")
    print("Templates have been halved.")
    print("Next steps:")
    print("  1. Update config.yaml star_rectangles to use bottom half")
    print("  2. Run color analysis to get new thresholds")
    print()


if __name__ == "__main__":
    main()
