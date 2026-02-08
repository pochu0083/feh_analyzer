"""Interactive tool for manually defining hero regions."""

import cv2
import numpy as np
from pathlib import Path
import yaml


class RegionDefiner:
    """Interactive tool to manually define hero regions."""

    def __init__(self):
        self.image = None
        self.display_image = None
        self.original_image = None
        self.regions = []
        self.current_region = None
        self.drawing = False
        self.start_point = None
        self.current_hero = 0

    def mouse_callback(self, event, x, y, flags, param):
        """Handle mouse events for region selection."""
        if event == cv2.EVENT_LBUTTONDOWN:
            self.drawing = True
            self.start_point = (x, y)

        elif event == cv2.EVENT_MOUSEMOVE:
            if self.drawing:
                # Update display
                self.display_image = self.original_image.copy()

                # Draw existing regions
                for i, region in enumerate(self.regions):
                    x1, y1, x2, y2 = region
                    cv2.rectangle(self.display_image, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(self.display_image, f"Hero {i+1}", (x1+5, y1+20),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                # Draw current region being drawn
                cv2.rectangle(self.display_image, self.start_point, (x, y), (0, 255, 255), 2)
                cv2.putText(self.display_image, f"Hero {len(self.regions)+1}",
                           (self.start_point[0]+5, self.start_point[1]+20),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

        elif event == cv2.EVENT_LBUTTONUP:
            if self.drawing:
                self.drawing = False
                end_point = (x, y)

                # Save region (ensure x1 < x2 and y1 < y2)
                x1 = min(self.start_point[0], end_point[0])
                x2 = max(self.start_point[0], end_point[0])
                y1 = min(self.start_point[1], end_point[1])
                y2 = max(self.start_point[1], end_point[1])

                self.regions.append((x1, y1, x2, y2))

                # Update display
                self.display_image = self.original_image.copy()
                for i, region in enumerate(self.regions):
                    rx1, ry1, rx2, ry2 = region
                    cv2.rectangle(self.display_image, (rx1, ry1), (rx2, ry2), (0, 255, 0), 2)
                    cv2.putText(self.display_image, f"Hero {i+1}", (rx1+5, ry1+20),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                print(f"Defined region for Hero {len(self.regions)}")

                if len(self.regions) >= 5:
                    print("\nAll 5 hero regions defined!")
                    print("Press 's' to save, 'r' to reset, or 'q' to quit")

    def define_regions(self, image_path: str):
        """
        Interactive region definition.

        Args:
            image_path: Path to sample image
        """
        # Load image
        self.image = cv2.imread(image_path)
        if self.image is None:
            print(f"Error: Could not load image: {image_path}")
            return

        self.original_image = self.image.copy()
        self.display_image = self.image.copy()

        height, width = self.image.shape[:2]
        print(f"\nImage size: {width}x{height}")
        print("\nInstructions:")
        print("  1. Click and drag to define each hero region (in order: top, left, right, bottom-left, bottom-right)")
        print("  2. Press 'r' to reset and start over")
        print("  3. Press 's' to save regions to config")
        print("  4. Press 'q' to quit without saving")
        print("\nDefine region for Hero 1...")

        # Create window and set mouse callback
        window_name = "Define Hero Regions"
        cv2.namedWindow(window_name)
        cv2.setMouseCallback(window_name, self.mouse_callback)

        while True:
            cv2.imshow(window_name, self.display_image)
            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                print("\nQuitting without saving...")
                break

            elif key == ord('r'):
                print("\nResetting regions...")
                self.regions = []
                self.display_image = self.original_image.copy()
                print("Define region for Hero 1...")

            elif key == ord('s'):
                if len(self.regions) < 5:
                    print(f"\nError: Need 5 regions, only {len(self.regions)} defined")
                    continue

                # Convert to center-relative coordinates
                self.save_regions(width, height)
                break

        cv2.destroyAllWindows()

    def save_regions(self, img_width: int, img_height: int):
        """
        Save regions to config file as center-relative coordinates.

        Args:
            img_width: Image width
            img_height: Image height
        """
        center_x = img_width / 2
        center_y = img_height / 2

        hero_positions = []

        print("\nConverted regions (center-relative):")
        for i, (x1, y1, x2, y2) in enumerate(self.regions):
            # Calculate center of region
            region_center_x = (x1 + x2) / 2
            region_center_y = (y1 + y2) / 2

            # Calculate offset from image center as percentage
            x_offset = (region_center_x - center_x) / img_width
            y_offset = (region_center_y - center_y) / img_height

            # Calculate size as percentage
            w = (x2 - x1) / img_width
            h = (y2 - y1) / img_height

            hero_positions.append([
                round(x_offset, 3),
                round(y_offset, 3),
                round(w, 3),
                round(h, 3)
            ])

            print(f"  Hero {i+1}: [{x_offset:.3f}, {y_offset:.3f}, {w:.3f}, {h:.3f}]")

        # Load config
        config_path = Path("config.yaml")
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)

        # Update hero positions
        config['detection']['regions']['hero_positions'] = hero_positions

        # Save config
        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        print(f"\n✓ Saved to {config_path}")
        print("\nYou can now run the analyzer with these custom regions!")


def main():
    """Main entry point."""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python -m src.tools.define_regions <image_path>")
        print("\nExample:")
        print("  python -m src.tools.define_regions test_images/IMG_4445.PNG")
        sys.exit(1)

    image_path = sys.argv[1]

    if not Path(image_path).exists():
        print(f"Error: Image not found: {image_path}")
        sys.exit(1)

    definer = RegionDefiner()
    definer.define_regions(image_path)


if __name__ == '__main__':
    main()
