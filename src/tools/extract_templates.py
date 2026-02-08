"""Interactive tool to extract star rating templates from sample images."""

import cv2
import numpy as np
from pathlib import Path
import sys
from typing import List, Tuple, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.utils.image_utils import load_image, save_image
from src.utils.config import get_config


class TemplateExtractor:
    """Interactive tool for extracting star templates from images."""

    def __init__(self):
        """Initialize template extractor."""
        self.config = get_config()
        self.template_base = Path(self.config.get('templates.base_dir', 'templates'))
        self.current_image = None
        self.display_image = None
        self.roi_coords: List[Tuple[int, int]] = []
        self.window_name = "Template Extractor"

    def extract_from_image(self, image_path: str):
        """
        Extract templates from a single image interactively.

        Args:
            image_path: Path to image file
        """
        print(f"\n{'='*60}")
        print(f"Template Extraction Tool")
        print(f"{'='*60}")
        print(f"Loading image: {image_path}")

        # Load image
        self.current_image = load_image(image_path)
        if self.current_image is None:
            print(f"Error: Could not load image {image_path}")
            return

        height, width = self.current_image.shape[:2]
        print(f"Image size: {width}x{height}")

        # Resize for display if too large
        max_display_height = 900
        if height > max_display_height:
            scale = max_display_height / height
            display_width = int(width * scale)
            self.display_image = cv2.resize(
                self.current_image,
                (display_width, max_display_height),
                interpolation=cv2.INTER_LANCZOS4
            )
            self.display_scale = scale
        else:
            self.display_image = self.current_image.copy()
            self.display_scale = 1.0

        print(f"\nInstructions:")
        print(f"1. The image will be displayed in a window")
        print(f"2. Click and drag to select a star region")
        print(f"3. Press:")
        print(f"   - '0' to save as 0-star/unopened orb template")
        print(f"   - '3' to save as 3-star template")
        print(f"   - '4' to save as 4-star template")
        print(f"   - '5' to save as 5-star template")
        print(f"   - 'r' to reset selection")
        print(f"   - 'q' to quit")
        print(f"\nTip: Select the entire star region (all stars for that hero)")
        print(f"     For unopened orbs, select where stars would appear")
        print(f"{'='*60}\n")

        # Set up mouse callback
        cv2.namedWindow(self.window_name)
        cv2.setMouseCallback(self.window_name, self._mouse_callback)

        # Main loop
        while True:
            # Draw current selection
            display = self.display_image.copy()

            if len(self.roi_coords) == 2:
                x1, y1 = self.roi_coords[0]
                x2, y2 = self.roi_coords[1]
                cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 0), 2)

                # Add instructions overlay
                cv2.putText(
                    display,
                    "Press 0/3/4/5 to save, 'r' to reset, 'q' to quit",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 255, 0),
                    2
                )

            cv2.imshow(self.window_name, display)

            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                print("Quitting...")
                break
            elif key == ord('r'):
                print("Reset selection")
                self.roi_coords = []
            elif key == ord('0'):
                self._save_template(0)
            elif key == ord('3'):
                self._save_template(3)
            elif key == ord('4'):
                self._save_template(4)
            elif key == ord('5'):
                self._save_template(5)

        cv2.destroyAllWindows()

    def _mouse_callback(self, event, x, y, flags, param):
        """Handle mouse events for ROI selection."""
        if event == cv2.EVENT_LBUTTONDOWN:
            # Start selection
            self.roi_coords = [(x, y)]

        elif event == cv2.EVENT_LBUTTONUP:
            # End selection
            if len(self.roi_coords) == 1:
                self.roi_coords.append((x, y))
                print(f"Selected region: {self.roi_coords[0]} to {self.roi_coords[1]}")

    def _save_template(self, star_rating: int):
        """
        Save selected region as template.

        Args:
            star_rating: 0 (unopened orb), 3, 4, or 5
        """
        if len(self.roi_coords) != 2:
            print("Error: No region selected. Click and drag to select a region first.")
            return

        # Get coordinates in original image
        x1, y1 = self.roi_coords[0]
        x2, y2 = self.roi_coords[1]

        # Convert to original image coordinates
        x1 = int(x1 / self.display_scale)
        y1 = int(y1 / self.display_scale)
        x2 = int(x2 / self.display_scale)
        y2 = int(y2 / self.display_scale)

        # Ensure coordinates are in correct order
        x1, x2 = min(x1, x2), max(x1, x2)
        y1, y2 = min(y1, y2), max(y1, y2)

        # Extract ROI
        roi = self.current_image[y1:y2, x1:x2]

        if roi.size == 0:
            print("Error: Selected region is empty")
            return

        # Determine output directory
        subdir = f"{star_rating}star"
        output_dir = self.template_base / subdir
        output_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename
        existing_templates = list(output_dir.glob("template_*.png"))
        template_num = len(existing_templates) + 1
        output_path = output_dir / f"template_{template_num:02d}.png"

        # Save template
        if save_image(roi, str(output_path)):
            print(f"✓ Saved {star_rating}-star template to: {output_path}")
            print(f"  Size: {roi.shape[1]}x{roi.shape[0]}")

            # Reset selection for next template
            self.roi_coords = []
        else:
            print(f"✗ Failed to save template")


def main():
    """Main entry point for template extraction tool."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Extract star rating templates from FEH summoning screenshots"
    )
    parser.add_argument(
        "image",
        type=str,
        help="Path to summoning screenshot image"
    )

    args = parser.parse_args()

    if not Path(args.image).exists():
        print(f"Error: Image file not found: {args.image}")
        sys.exit(1)

    extractor = TemplateExtractor()
    extractor.extract_from_image(args.image)


if __name__ == "__main__":
    main()
