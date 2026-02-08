"""Interactive tool to define star region rectangles (dark info boxes) in FEH summoning images."""

import cv2
import numpy as np
from pathlib import Path
import sys
import yaml

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


class StarRegionDefiner:
    """Interactive tool to define star regions for the 5 hero positions."""

    def __init__(self):
        self.window_name = "Define Star Regions"
        self.current_image = None
        self.display_image = None
        self.display_scale = 1.0
        self.roi_coords = []
        self.star_regions = []  # List of 5 regions
        self.current_hero = 0
        self.hero_order = [1, 2, 3, 4, 5]  # Bottom right, Left, Top, Right, Bottom left
        self.hero_labels = {
            0: "Hero 1 (Bottom Right)",
            1: "Hero 2 (Left)",
            2: "Hero 3 (Top)",
            3: "Hero 4 (Right)",
            4: "Hero 5 (Bottom Left)"
        }

    def define_from_image(self, image_path: str):
        """
        Load image and interactively define star regions.

        Args:
            image_path: Path to sample summoning image
        """
        # Load image
        self.current_image = cv2.imread(image_path)
        if self.current_image is None:
            print(f"Error: Could not load image: {image_path}")
            return

        height, width = self.current_image.shape[:2]

        # Scale down for display if too large
        max_display_size = 1200
        if max(width, height) > max_display_size:
            scale = max_display_size / max(width, height)
            display_width = int(width * scale)
            display_height = int(height * scale)
            self.display_image = cv2.resize(
                self.current_image,
                (display_width, display_height),
                interpolation=cv2.INTER_AREA
            )
            self.display_scale = scale
        else:
            self.display_image = self.current_image.copy()
            self.display_scale = 1.0

        print(f"\n{'='*70}")
        print(f"Star Region Definition Tool")
        print(f"{'='*70}")
        print(f"Image: {Path(image_path).name} ({width}x{height})")
        print(f"\nInstructions:")
        print(f"  Define the dark rectangle regions where stars appear for each hero")
        print(f"  Order: Hero 1 (bottom right) → Hero 2 (left) → Hero 3 (top) →")
        print(f"         Hero 4 (right) → Hero 5 (bottom left)")
        print(f"\n  1. Click and drag to select the dark rectangle for current hero")
        print(f"  2. Press ENTER to confirm and move to next hero")
        print(f"  3. Press 'r' to reset current selection")
        print(f"  4. Press 'q' to quit")
        print(f"  5. After all 5 regions defined, they'll be saved to config")
        print(f"\nTip: Select the ENTIRE dark rectangle box, not just the stars")
        print(f"{'='*70}\n")

        # Set up mouse callback
        cv2.namedWindow(self.window_name)
        cv2.setMouseCallback(self.window_name, self._mouse_callback)

        # Main loop
        while True:
            display = self.display_image.copy()

            # Draw already defined regions
            for i, region in enumerate(self.star_regions):
                x1, y1, x2, y2 = region
                # Convert to display coordinates
                dx1 = int(x1 * self.display_scale)
                dy1 = int(y1 * self.display_scale)
                dx2 = int(x2 * self.display_scale)
                dy2 = int(y2 * self.display_scale)
                cv2.rectangle(display, (dx1, dy1), (dx2, dy2), (0, 255, 0), 2)
                cv2.putText(
                    display,
                    f"Hero {i+1}",
                    (dx1, dy1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    2
                )

            # Draw current selection
            if len(self.roi_coords) == 2:
                x1, y1 = self.roi_coords[0]
                x2, y2 = self.roi_coords[1]
                cv2.rectangle(display, (x1, y1), (x2, y2), (255, 255, 0), 2)

            # Show current hero being defined
            current_label = self.hero_labels[self.current_hero]
            cv2.putText(
                display,
                f"Defining: {current_label}",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 0),
                2
            )

            cv2.putText(
                display,
                "Press ENTER to confirm, 'r' to reset, 'q' to quit",
                (10, display.shape[0] - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 255),
                1
            )

            cv2.imshow(self.window_name, display)

            key = cv2.waitKey(1) & 0xFF

            if key == ord('q'):
                print("Quitting...")
                break
            elif key == ord('r'):
                print("Reset selection")
                self.roi_coords = []
            elif key == 13:  # Enter key
                if len(self.roi_coords) == 2:
                    self._save_current_region()
                    if self.current_hero >= 5:
                        print("\nAll 5 regions defined!")
                        self._save_to_config()
                        break
                else:
                    print("Error: No region selected. Click and drag to select first.")

        cv2.destroyAllWindows()

    def _mouse_callback(self, event, x, y, flags, param):
        """Handle mouse events for region selection."""
        if event == cv2.EVENT_LBUTTONDOWN:
            # Start new selection
            self.roi_coords = [(x, y)]
        elif event == cv2.EVENT_LBUTTONUP:
            # Finish selection
            if len(self.roi_coords) == 1:
                self.roi_coords.append((x, y))

                # Convert to original image coordinates
                x1_orig = int(self.roi_coords[0][0] / self.display_scale)
                y1_orig = int(self.roi_coords[0][1] / self.display_scale)
                x2_orig = int(self.roi_coords[1][0] / self.display_scale)
                y2_orig = int(self.roi_coords[1][1] / self.display_scale)

                # Ensure correct order (top-left to bottom-right)
                x1 = min(x1_orig, x2_orig)
                x2 = max(x1_orig, x2_orig)
                y1 = min(y1_orig, y2_orig)
                y2 = max(y1_orig, y2_orig)

                print(f"Selected region: ({x1}, {y1}) to ({x2}, {y2}) - size: {x2-x1}x{y2-y1}")

    def _save_current_region(self):
        """Save the currently selected region."""
        if len(self.roi_coords) != 2:
            return

        # Convert to original image coordinates
        x1_orig = int(self.roi_coords[0][0] / self.display_scale)
        y1_orig = int(self.roi_coords[0][1] / self.display_scale)
        x2_orig = int(self.roi_coords[1][0] / self.display_scale)
        y2_orig = int(self.roi_coords[1][1] / self.display_scale)

        # Ensure correct order
        x1 = min(x1_orig, x2_orig)
        x2 = max(x1_orig, x2_orig)
        y1 = min(y1_orig, y2_orig)
        y2 = max(y1_orig, y2_orig)

        # Store region as [x1, y1, x2, y2]
        self.star_regions.append([x1, y1, x2, y2])

        hero_label = self.hero_labels[self.current_hero]
        print(f"✓ {hero_label} region saved: ({x1}, {y1}, {x2}, {y2})")

        # Move to next hero
        self.current_hero += 1
        self.roi_coords = []

    def _save_to_config(self):
        """Save defined regions to config file."""
        config_path = Path("config.yaml")

        # Load existing config
        if config_path.exists():
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
        else:
            config = {}

        # Get image dimensions
        height, width = self.current_image.shape[:2]

        # Convert absolute pixel coordinates to normalized ratios
        # Format: [x1_ratio, y1_ratio, x2_ratio, y2_ratio]
        normalized_regions = []
        for region in self.star_regions:
            x1, y1, x2, y2 = region
            x1_ratio = x1 / width
            y1_ratio = y1 / height
            x2_ratio = x2 / width
            y2_ratio = y2 / height
            normalized_regions.append([x1_ratio, y1_ratio, x2_ratio, y2_ratio])

        # Update config
        if 'detection' not in config:
            config['detection'] = {}
        if 'regions' not in config['detection']:
            config['detection']['regions'] = {}

        config['detection']['regions']['star_rectangles'] = normalized_regions
        config['detection']['regions']['reference_resolution'] = [width, height]

        # Save config
        with open(config_path, 'w') as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        print(f"\n✓ Star regions saved to {config_path}")
        print(f"\nNormalized coordinates (for {width}x{height} resolution):")
        for i, region in enumerate(normalized_regions):
            print(f"  Hero {i+1}: [{region[0]:.4f}, {region[1]:.4f}, {region[2]:.4f}, {region[3]:.4f}]")
        print(f"\nYou can now use extract_templates.py to extract star templates")
        print(f"from these exact regions.")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Define star region rectangles (dark info boxes) in FEH summoning screenshots"
    )
    parser.add_argument(
        "image",
        help="Path to sample FEH summoning screenshot"
    )

    args = parser.parse_args()

    if not Path(args.image).exists():
        print(f"Error: File not found: {args.image}")
        sys.exit(1)

    definer = StarRegionDefiner()
    definer.define_from_image(args.image)


if __name__ == "__main__":
    main()
