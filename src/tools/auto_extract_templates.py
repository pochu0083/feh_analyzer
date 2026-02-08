"""Automatically extract star templates from defined regions using reference templates."""

import cv2
import numpy as np
from pathlib import Path
import sys
import yaml

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.detection.region_detector import RegionDetector


class AutoTemplateExtractor:
    """Automatically extract and classify star templates from defined regions."""

    def __init__(self, gold_ref: str, silver_ref: str, bronze_ref: str, unopened_ref: str):
        """
        Initialize with reference templates.

        Args:
            gold_ref: Path to gold star reference template (5-star)
            silver_ref: Path to silver star reference template (4-star)
            bronze_ref: Path to bronze star reference template (3-star)
            unopened_ref: Path to unopened orb reference template (0-star)
        """
        # Load reference templates
        self.gold_template = cv2.imread(gold_ref)
        self.silver_template = cv2.imread(silver_ref)
        self.bronze_template = cv2.imread(bronze_ref)
        self.unopened_template = cv2.imread(unopened_ref)

        if any(t is None for t in [self.gold_template, self.silver_template,
                                     self.bronze_template, self.unopened_template]):
            raise ValueError("Failed to load one or more reference templates")

        self.region_detector = RegionDetector()

        # Template directories
        self.template_base = Path("templates")
        self.template_dirs = {
            0: self.template_base / "0star",
            3: self.template_base / "3star",
            4: self.template_base / "4star",
            5: self.template_base / "5star"
        }

        # Create directories
        for dir_path in self.template_dirs.values():
            dir_path.mkdir(parents=True, exist_ok=True)

    def extract_from_image(self, image_path: str):
        """
        Extract star templates from all 5 regions and classify them.

        Args:
            image_path: Path to summoning screenshot
        """
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            print(f"Error: Could not load image: {image_path}")
            return

        print(f"\n{'='*70}")
        print(f"Auto Template Extraction")
        print(f"{'='*70}")
        print(f"Image: {Path(image_path).name}")
        print(f"Using reference templates for classification")
        print()

        # Extract star regions
        star_regions = self.region_detector.extract_all_star_regions(image, num_heroes=5)

        if len(star_regions) == 0:
            print("Error: No star regions found. Please define regions first using:")
            print("  python -m src.tools.define_star_regions <image>")
            return

        # Process each region
        for i, region_data in enumerate(star_regions):
            star_image = region_data['star_image']
            position = region_data['position']

            print(f"Processing Hero {position + 1}...")

            # Classify the star region
            star_rating, confidence = self._classify_region(star_image)

            print(f"  Classified as: {star_rating}-star (confidence: {confidence:.3f})")

            # Save template
            self._save_template(star_image, star_rating, position)

        print(f"\n{'='*70}")
        print("✓ Template extraction complete!")
        print(f"Templates saved to: {self.template_base}")
        print()
        print("You can now run detection:")
        print(f"  python -m src.cli analyze \"{image_path}\" --debug")
        print(f"{'='*70}\n")

    def _classify_region(self, star_image: np.ndarray) -> tuple:
        """
        Classify star region by comparing with reference templates.

        Args:
            star_image: Star region image

        Returns:
            Tuple of (star_rating, confidence)
        """
        # Resize reference templates to match star_image size
        height, width = star_image.shape[:2]

        gold_resized = cv2.resize(self.gold_template, (width, height))
        silver_resized = cv2.resize(self.silver_template, (width, height))
        bronze_resized = cv2.resize(self.bronze_template, (width, height))
        unopened_resized = cv2.resize(self.unopened_template, (width, height))

        # Convert to grayscale for comparison
        gray_star = cv2.cvtColor(star_image, cv2.COLOR_BGR2GRAY)
        gray_gold = cv2.cvtColor(gold_resized, cv2.COLOR_BGR2GRAY)
        gray_silver = cv2.cvtColor(silver_resized, cv2.COLOR_BGR2GRAY)
        gray_bronze = cv2.cvtColor(bronze_resized, cv2.COLOR_BGR2GRAY)
        gray_unopened = cv2.cvtColor(unopened_resized, cv2.COLOR_BGR2GRAY)

        # Calculate similarity using template matching
        def calculate_similarity(img1, img2):
            # Use normalized cross-correlation
            result = cv2.matchTemplate(img1, img2, cv2.TM_CCOEFF_NORMED)
            return result[0, 0]

        # Compare with each reference
        gold_sim = calculate_similarity(gray_star, gray_gold)
        silver_sim = calculate_similarity(gray_star, gray_silver)
        bronze_sim = calculate_similarity(gray_star, gray_bronze)
        unopened_sim = calculate_similarity(gray_star, gray_unopened)

        # Find best match
        similarities = {
            5: gold_sim,
            4: silver_sim,
            3: bronze_sim,
            0: unopened_sim
        }

        best_rating = max(similarities, key=similarities.get)
        confidence = similarities[best_rating]

        return best_rating, confidence

    def _save_template(self, star_image: np.ndarray, star_rating: int, position: int):
        """
        Save star template to appropriate directory.

        Args:
            star_image: Star region image
            star_rating: 0, 3, 4, or 5
            position: Hero position (0-4)
        """
        # Get output directory
        output_dir = self.template_dirs[star_rating]

        # Generate filename
        timestamp = Path(sys.argv[1] if len(sys.argv) > 1 else "template").stem
        filename = f"{timestamp}_hero{position+1}.png"
        output_path = output_dir / filename

        # Save
        cv2.imwrite(str(output_path), star_image)
        print(f"  Saved to: {output_path}")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Automatically extract star templates from defined regions"
    )
    parser.add_argument(
        "image",
        help="Path to FEH summoning screenshot"
    )
    parser.add_argument(
        "--gold",
        default="gold_template.png",
        help="Path to gold star reference template (5-star)"
    )
    parser.add_argument(
        "--silver",
        default="silver_template.png",
        help="Path to silver star reference template (4-star)"
    )
    parser.add_argument(
        "--bronze",
        default="bronze_template.png",
        help="Path to bronze star reference template (3-star)"
    )
    parser.add_argument(
        "--unopened",
        default="unopened_template.png",
        help="Path to unopened orb reference template (0-star)"
    )

    args = parser.parse_args()

    # Check if image exists
    if not Path(args.image).exists():
        print(f"Error: Image file not found: {args.image}")
        sys.exit(1)

    # Check if reference templates exist
    for ref_name, ref_path in [("gold", args.gold), ("silver", args.silver),
                                  ("bronze", args.bronze), ("unopened", args.unopened)]:
        if not Path(ref_path).exists():
            print(f"Error: Reference template not found: {ref_path}")
            print(f"Please provide {ref_name} star reference template")
            sys.exit(1)

    # Extract templates
    try:
        extractor = AutoTemplateExtractor(
            gold_ref=args.gold,
            silver_ref=args.silver,
            bronze_ref=args.bronze,
            unopened_ref=args.unopened
        )
        extractor.extract_from_image(args.image)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
