"""Interactive tool to define a validation region and capture its template for screen validation."""

import cv2
import numpy as np
from pathlib import Path
import sys
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


class ValidationRegionDefiner:
    """Interactive tool to define a validation region and save its template."""

    def __init__(self):
        self.window_name = "Define Validation Region"
        self.current_image = None
        self.display_image = None
        self.display_scale = 1.0
        self.roi_start = None
        self.roi_end = None
        self.drawing = False

    def define_from_image(self, image_path: str):
        """
        Load image and interactively define the validation region.

        Args:
            image_path: Path to a known-good summoning result screenshot
        """
        self.current_image = cv2.imread(image_path)
        if self.current_image is None:
            print(f"Error: Could not load image: {image_path}")
            return

        height, width = self.current_image.shape[:2]

        # Scale down for display if too large
        max_display_size = 1200
        if max(width, height) > max_display_size:
            self.display_scale = max_display_size / max(width, height)
            display_width = int(width * self.display_scale)
            display_height = int(height * self.display_scale)
            self.display_image = cv2.resize(
                self.current_image,
                (display_width, display_height),
                interpolation=cv2.INTER_AREA
            )
        else:
            self.display_image = self.current_image.copy()
            self.display_scale = 1.0

        print(f"\n{'='*70}")
        print(f"Validation Region Definition Tool")
        print(f"{'='*70}")
        print(f"Image: {Path(image_path).name} ({width}x{height})")
        print(f"\nSelect a UI element unique to the summoning result screen")
        print(f"(e.g. 'Hero Check' button, orb cost display, etc.)")
        print(f"\n  1. Click and drag to select the region")
        print(f"  2. Press ENTER to confirm and save")
        print(f"  3. Press 'r' to reset selection")
        print(f"  4. Press 'q' to quit without saving")
        print(f"{'='*70}\n")

        cv2.namedWindow(self.window_name)
        cv2.setMouseCallback(self.window_name, self._mouse_callback)

        while True:
            display = self.display_image.copy()

            # Draw current selection
            if self.roi_start and self.roi_end:
                cv2.rectangle(display, self.roi_start, self.roi_end, (0, 255, 0), 2)
                cv2.putText(
                    display, "Validation Region",
                    (self.roi_start[0], self.roi_start[1] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2
                )

            cv2.putText(
                display,
                "ENTER=save, r=reset, q=quit",
                (10, display.shape[0] - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1
            )

            cv2.imshow(self.window_name, display)
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                print("Quit without saving.")
                break
            elif key == ord('r'):
                self.roi_start = None
                self.roi_end = None
                print("Selection reset.")
            elif key == 13:  # Enter
                if self.roi_start and self.roi_end:
                    self._save(width, height)
                    break
                else:
                    print("No region selected. Click and drag first.")

        cv2.destroyAllWindows()

    def _mouse_callback(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.roi_start = (x, y)
            self.roi_end = None
            self.drawing = True
        elif event == cv2.EVENT_MOUSEMOVE and self.drawing:
            self.roi_end = (x, y)
        elif event == cv2.EVENT_LBUTTONUP:
            self.roi_end = (x, y)
            self.drawing = False

    def _save(self, img_width, img_height):
        """Save the template image and region coordinates to config."""
        # Convert display coords to original image coords
        x1 = int(min(self.roi_start[0], self.roi_end[0]) / self.display_scale)
        y1 = int(min(self.roi_start[1], self.roi_end[1]) / self.display_scale)
        x2 = int(max(self.roi_start[0], self.roi_end[0]) / self.display_scale)
        y2 = int(max(self.roi_start[1], self.roi_end[1]) / self.display_scale)

        # Clamp to image bounds
        x1 = max(0, x1)
        y1 = max(0, y1)
        x2 = min(img_width, x2)
        y2 = min(img_height, y2)

        # Save template image
        template = self.current_image[y1:y2, x1:x2]
        template_dir = Path("templates/validation")
        template_dir.mkdir(parents=True, exist_ok=True)
        template_path = template_dir / "screen_template.png"
        cv2.imwrite(str(template_path), template)
        print(f"\nTemplate saved to: {template_path} ({x2-x1}x{y2-y1})")

        # Normalize coordinates
        region = [
            round(x1 / img_width, 6),
            round(y1 / img_height, 6),
            round(x2 / img_width, 6),
            round(y2 / img_height, 6)
        ]

        # Update config.yaml
        config_path = Path("config.yaml")
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
        else:
            config = {}

        if 'validation' not in config:
            config['validation'] = {}
        config['validation']['template_region'] = region
        config['validation']['template_threshold'] = 0.7

        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        print(f"Region saved to config.yaml: {region}")
        print(f"\nValidation will now check this region on incoming screenshots.")


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="Define a validation region and capture its template"
    )
    parser.add_argument("image", help="Path to a known-good summoning result screenshot")
    args = parser.parse_args()

    if not Path(args.image).exists():
        print(f"Error: File not found: {args.image}")
        sys.exit(1)

    definer = ValidationRegionDefiner()
    definer.define_from_image(args.image)


if __name__ == "__main__":
    main()
