"""Region extraction for hero portraits and star areas."""

import cv2
import numpy as np
from typing import List, Tuple, Dict

from ..utils.config import get_config


class RegionDetector:
    """Detects and extracts regions of interest (hero portraits and star areas)."""

    def __init__(self):
        """Initialize region detector with configuration."""
        self.config = get_config()
        self.star_height_ratio = self.config.get(
            'detection.regions.star_region_height_ratio', 0.18
        )
        self.margin = self.config.get('detection.regions.hero_region_margin', 0.02)

        # Load predefined star rectangle positions if available
        self.star_rectangles = self.config.get('detection.regions.star_rectangles', None)

    def extract_hero_regions(
        self,
        image: np.ndarray,
        num_heroes: int = 5
    ) -> List[Dict[str, any]]:
        """
        Extract hero portrait regions from image using position templates.

        Uses predefined circular layout positions from config.

        Args:
            image: Input image (normalized)
            num_heroes: Number of heroes to detect (usually 5)

        Returns:
            List of dictionaries containing:
                - 'bbox': (x, y, width, height) of hero region
                - 'image': Cropped hero image
                - 'position': Hero position (0-4)
        """
        height, width = image.shape[:2]

        # Get hero position templates from config
        position_templates = self.config.get('detection.regions.hero_positions', [])

        if not position_templates or len(position_templates) < num_heroes:
            # Fallback to old horizontal division if no templates
            return self._extract_hero_regions_horizontal(image, num_heroes)

        heroes = []

        # Calculate image center
        center_x = width / 2
        center_y = height / 2

        for i in range(min(num_heroes, len(position_templates))):
            # Get position template [x_offset, y_offset, width_ratio, height_ratio]
            # Offsets are relative to center (-0.5 to 0.5)
            x_offset, y_offset, w_ratio, h_ratio = position_templates[i]

            # Convert to absolute pixels
            w = int(width * w_ratio)
            h = int(height * h_ratio)

            # Calculate position from center with offset
            x = int(center_x + (width * x_offset) - w / 2)
            y = int(center_y + (height * y_offset) - h / 2)

            # Ensure coordinates are within image bounds
            x = max(0, min(x, width - w))
            y = max(0, min(y, height - h))

            # Extract hero region
            hero_img = image[y:y+h, x:x+w]

            heroes.append({
                'bbox': (x, y, w, h),
                'image': hero_img,
                'position': i
            })

        return heroes

    def _extract_hero_regions_horizontal(
        self,
        image: np.ndarray,
        num_heroes: int = 5
    ) -> List[Dict[str, any]]:
        """Fallback: Extract hero regions assuming horizontal arrangement."""
        height, width = image.shape[:2]

        hero_width = width // num_heroes
        margin_pixels = int(hero_width * self.margin)

        heroes = []

        for i in range(num_heroes):
            x = i * hero_width + margin_pixels
            w = hero_width - (2 * margin_pixels)
            y = 0
            h = height

            x = max(0, min(x, width - 1))
            w = min(w, width - x)

            hero_img = image[y:y+h, x:x+w]

            heroes.append({
                'bbox': (x, y, w, h),
                'image': hero_img,
                'position': i
            })

        return heroes

    def extract_star_region(self, hero_image: np.ndarray) -> Dict[str, any]:
        """
        Extract star rating region from hero portrait.

        Stars are typically in the bottom portion of the hero region.

        Args:
            hero_image: Cropped hero portrait image

        Returns:
            Dictionary containing:
                - 'bbox': (x, y, width, height) relative to hero image
                - 'image': Cropped star region
        """
        height, width = hero_image.shape[:2]

        # Star region is in the bottom portion
        star_height = int(height * self.star_height_ratio)
        star_y = height - star_height

        # Extract star region
        star_img = hero_image[star_y:, :]

        return {
            'bbox': (0, star_y, width, star_height),
            'image': star_img
        }

    def extract_all_star_regions(
        self,
        image: np.ndarray,
        num_heroes: int = 5
    ) -> List[Dict[str, any]]:
        """
        Extract star regions for all heroes in image.

        Args:
            image: Input image (normalized)
            num_heroes: Number of heroes to detect

        Returns:
            List of dictionaries containing:
                - 'position': Hero position (0-4)
                - 'hero_bbox': Bounding box of hero region
                - 'star_bbox': Bounding box of star region (absolute coordinates)
                - 'star_image': Cropped star region image
        """
        # Use predefined star rectangles if available
        if self.star_rectangles and len(self.star_rectangles) >= num_heroes:
            return self._extract_star_regions_direct(image, num_heroes)

        # Fallback to old method (extract from hero regions)
        heroes = self.extract_hero_regions(image, num_heroes)
        star_regions = []

        for hero in heroes:
            # Extract star region from this hero
            star_data = self.extract_star_region(hero['image'])

            # Convert star bbox to absolute coordinates
            hero_x, hero_y, hero_w, hero_h = hero['bbox']
            star_rel_x, star_rel_y, star_w, star_h = star_data['bbox']

            star_abs_x = hero_x + star_rel_x
            star_abs_y = hero_y + star_rel_y

            star_regions.append({
                'position': hero['position'],
                'hero_bbox': hero['bbox'],
                'star_bbox': (star_abs_x, star_abs_y, star_w, star_h),
                'star_image': star_data['image']
            })

        return star_regions

    def _extract_star_regions_direct(
        self,
        image: np.ndarray,
        num_heroes: int = 5
    ) -> List[Dict[str, any]]:
        """
        Extract star regions using predefined rectangle positions.
        Handles different aspect ratios by scaling based on reference resolution.

        Args:
            image: Input image
            num_heroes: Number of heroes to detect

        Returns:
            List of dictionaries with star region data
        """
        height, width = image.shape[:2]
        star_regions = []

        # Get reference resolution from config
        ref_resolution = self.config.get('detection.regions.reference_resolution', [750, 1334])
        ref_width, ref_height = ref_resolution
        ref_aspect = ref_width / ref_height
        img_aspect = width / height

        # Calculate scaling factors accounting for aspect ratio
        # If image is wider than reference, scale by height; if taller, scale by width
        if img_aspect > ref_aspect:
            # Image is wider - scale by height and center horizontally
            scale = height / ref_height
            scaled_width = ref_width * scale
            x_offset = (width - scaled_width) / 2
            y_offset = 0
        else:
            # Image is taller/same - scale by width and center vertically
            scale = width / ref_width
            scaled_height = ref_height * scale
            x_offset = 0
            y_offset = (height - scaled_height) / 2

        # Also get hero regions for hero_bbox
        heroes = self.extract_hero_regions(image, num_heroes)

        for i in range(min(num_heroes, len(self.star_rectangles))):
            # Get normalized coordinates [x1_ratio, y1_ratio, x2_ratio, y2_ratio]
            x1_ratio, y1_ratio, x2_ratio, y2_ratio = self.star_rectangles[i]

            # Convert to absolute pixels with aspect ratio correction
            x1 = int(x_offset + x1_ratio * ref_width * scale)
            y1 = int(y_offset + y1_ratio * ref_height * scale)
            x2 = int(x_offset + x2_ratio * ref_width * scale)
            y2 = int(y_offset + y2_ratio * ref_height * scale)

            # Calculate width and height
            w = x2 - x1
            h = y2 - y1

            # Ensure coordinates are within image bounds
            x1 = max(0, min(x1, width - 1))
            y1 = max(0, min(y1, height - 1))
            x2 = max(x1 + 1, min(x2, width))
            y2 = max(y1 + 1, min(y2, height))
            w = x2 - x1
            h = y2 - y1

            # Extract star region
            star_image = image[y1:y2, x1:x2]

            star_regions.append({
                'position': i,
                'hero_bbox': heroes[i]['bbox'] if i < len(heroes) else (x1, y1, w, h),
                'star_bbox': (x1, y1, w, h),
                'star_image': star_image
            })

        return star_regions

    def visualize_regions(
        self,
        image: np.ndarray,
        draw_heroes: bool = True,
        draw_stars: bool = True
    ) -> np.ndarray:
        """
        Create visualization of detected regions.

        Args:
            image: Input image
            draw_heroes: Whether to draw hero region boxes
            draw_stars: Whether to draw star region boxes

        Returns:
            Image with regions drawn
        """
        vis_image = image.copy()

        if draw_heroes:
            heroes = self.extract_hero_regions(image)
            for hero in heroes:
                x, y, w, h = hero['bbox']
                cv2.rectangle(vis_image, (x, y), (x+w, y+h), (255, 0, 0), 2)
                cv2.putText(
                    vis_image,
                    f"Hero {hero['position']+1}",
                    (x+10, y+30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 0, 0),
                    2
                )

        if draw_stars:
            star_regions = self.extract_all_star_regions(image)
            for star in star_regions:
                x, y, w, h = star['star_bbox']
                cv2.rectangle(vis_image, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(
                    vis_image,
                    "Stars",
                    (x+10, y-10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (0, 255, 0),
                    1
                )

        return vis_image
