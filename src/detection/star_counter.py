"""Star detection using color and shape analysis."""

import cv2
import numpy as np
from typing import Optional, Tuple


class StarCounter:
    """Detects and counts stars using color and shape analysis."""

    def __init__(self):
        """Initialize star counter."""
        pass

    def detect_stars(self, star_image: np.ndarray) -> Tuple[Optional[int], float]:
        """
        Detect star rating by counting individual star blobs using connected components.

        Args:
            star_image: Star region image

        Returns:
            Tuple of (star_rating, confidence)
            star_rating: 3, 4, or 5 (or None if not detected)
            confidence: confidence score 0.0-1.0
        """
        height, width = star_image.shape[:2]

        # Convert to grayscale and use simple brightness threshold
        gray = cv2.cvtColor(star_image, cv2.COLOR_BGR2GRAY)

        # Select only the brightest pixels (top 30% brightness)
        threshold_value = np.percentile(gray, 70)  # Top 30% of pixels
        _, binary = cv2.threshold(gray, threshold_value, 255, cv2.THRESH_BINARY)

        # Use SMALL morphological operations to preserve separation between stars
        kernel_small = np.ones((3, 3), np.uint8)

        # Close small gaps WITHIN each star (not between stars!)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel_small, iterations=1)

        # Remove tiny noise
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel_small, iterations=1)

        # Analyze connected components (each bright blob)
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
            binary, connectivity=8
        )

        # Debug: print raw component count
        print(f"      Raw components: {num_labels-1}, mask coverage: {np.count_nonzero(binary)/(binary.size):.1%}")

        # Filter components by size and position
        valid_stars = []
        total_area = width * height
        min_area = total_area * 0.005  # Minimum 0.5% of image (more lenient)
        max_area = total_area * 0.35  # Maximum 35% of image

        for i in range(1, num_labels):  # Skip background (label 0)
            area = stats[i, cv2.CC_STAT_AREA]
            x = stats[i, cv2.CC_STAT_LEFT]
            y = stats[i, cv2.CC_STAT_TOP]
            w = stats[i, cv2.CC_STAT_WIDTH]
            h = stats[i, cv2.CC_STAT_HEIGHT]

            # Filter by area (very lenient)
            if min_area < area < max_area:
                aspect_ratio = w / h if h > 0 else 0
                # Stars can have various aspect ratios (more lenient)
                if 0.2 < aspect_ratio < 5.0:
                    valid_stars.append({
                        'area': area,
                        'centroid': centroids[i],
                        'x': x
                    })

        # Sort stars by x-position (left to right)
        valid_stars.sort(key=lambda s: s['x'])

        # Merge stars that are very close together (likely same star)
        merged_stars = []
        min_distance = width / 12  # Smaller distance - don't merge unless very close

        for star in valid_stars:
            # Check if this star is close to any already merged star
            is_duplicate = False
            for merged in merged_stars:
                distance = abs(star['centroid'][0] - merged['centroid'][0])
                if distance < min_distance:
                    is_duplicate = True
                    # Keep the larger star
                    if star['area'] > merged['area']:
                        merged_stars.remove(merged)
                        merged_stars.append(star)
                    break

            if not is_duplicate:
                merged_stars.append(star)

        num_stars = len(merged_stars)

        # Calculate confidence based on how clear the stars are
        if num_stars >= 3 and num_stars <= 5:
            # Higher confidence if stars are evenly spaced
            if num_stars > 1:
                positions = [s['x'] for s in merged_stars]
                gaps = [positions[i+1] - positions[i] for i in range(len(positions)-1)]
                avg_gap = np.mean(gaps)
                gap_variance = np.var(gaps) / (avg_gap ** 2) if avg_gap > 0 else 1
                spacing_confidence = max(0, 1 - gap_variance * 2)
            else:
                spacing_confidence = 0.5

            # Confidence based on blob clarity and spacing
            confidence = min(spacing_confidence + 0.3, 1.0)

            print(f"    Blob detection: {num_stars} stars (conf: {confidence:.3f})")

            return num_stars, confidence

        # Invalid star count
        print(f"    Blob detection: found {num_stars} blobs (invalid)")
        return None, 0.0

    def _count_stars_by_color(
        self,
        hsv_image: np.ndarray,
        color_lower: np.ndarray,
        color_upper: np.ndarray,
        name: str
    ) -> Tuple[int, float]:
        """
        Count star-shaped objects of a specific color.

        Args:
            hsv_image: Image in HSV color space
            color_lower: Lower HSV bound
            color_upper: Upper HSV bound
            name: Color name for debugging

        Returns:
            Tuple of (star_count, confidence_score)
        """
        # Create color mask
        mask = cv2.inRange(hsv_image, color_lower, color_upper)

        # Apply morphological operations to clean up noise
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

        # Find contours
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Filter contours that look like stars
        star_contours = []
        for contour in contours:
            area = cv2.contourArea(contour)
            # Stars should have reasonable size (not too small, not too large)
            if area > 50 and area < 5000:
                star_contours.append(contour)

        # Count stars
        star_count = len(star_contours)

        # Calculate confidence based on color coverage and count
        color_percentage = np.count_nonzero(mask) / mask.size

        # Confidence score: combination of color coverage and expected count
        if star_count >= 3:
            # Higher confidence if we found the expected number of stars
            confidence = min(0.5 + color_percentage * 5, 1.0)
        else:
            confidence = color_percentage * 2

        return star_count, confidence
