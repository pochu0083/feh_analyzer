"""Screen validation to ensure image is a FEH summoning result."""

import cv2
import numpy as np
from typing import Dict, Tuple, List

from ..utils.image_utils import get_image_dimensions, get_aspect_ratio
from ..utils.config import get_config


class ValidationResult:
    """Result of screen validation with detailed check information."""

    def __init__(self):
        """Initialize validation result."""
        self.checks: Dict[str, bool] = {}
        self.messages: List[str] = []
        self.is_valid: bool = False
        self.confidence: float = 0.0

    def add_check(self, check_name: str, passed: bool, message: str = ""):
        """
        Add a validation check result.

        Args:
            check_name: Name of the check
            passed: Whether check passed
            message: Optional message with details
        """
        self.checks[check_name] = passed
        if message:
            self.messages.append(f"{check_name}: {message}")

    def calculate_validity(self, required_checks: int = 4):
        """
        Calculate overall validity based on passed checks.

        Args:
            required_checks: Minimum number of checks that must pass
        """
        passed_count = sum(1 for passed in self.checks.values() if passed)
        total_checks = len(self.checks)

        self.is_valid = passed_count >= required_checks
        self.confidence = passed_count / total_checks if total_checks > 0 else 0.0

    def __str__(self) -> str:
        """String representation of validation result."""
        status = "VALID" if self.is_valid else "INVALID"
        passed = sum(1 for v in self.checks.values() if v)
        total = len(self.checks)

        lines = [
            f"Validation: {status} ({passed}/{total} checks passed)",
            f"Confidence: {self.confidence:.2%}",
            "\nCheck Details:"
        ]

        for check_name, passed in self.checks.items():
            symbol = "✓" if passed else "✗"
            lines.append(f"  {symbol} {check_name}")

        if self.messages:
            lines.append("\nMessages:")
            for msg in self.messages:
                lines.append(f"  - {msg}")

        return "\n".join(lines)


class SummoningScreenValidator:
    """Validates that an image is a FEH summoning result screen."""

    def __init__(self):
        """Initialize validator with configuration."""
        self.config = get_config()

        # Get validation settings
        self.min_width, self.min_height = self.config.get(
            'validation.min_resolution', [720, 1280]
        )
        aspect_range = self.config.get('validation.aspect_ratio_range', [0.5, 0.6])
        self.min_aspect_ratio, self.max_aspect_ratio = aspect_range
        self.required_checks = self.config.get('validation.required_checks', 4)

    def validate(self, image: np.ndarray) -> ValidationResult:
        """
        Validate that image is a summoning screen.

        Args:
            image: Image to validate (normalized)

        Returns:
            ValidationResult with detailed check information
        """
        result = ValidationResult()

        # Run all validation checks
        self._check_resolution(image, result)
        self._check_aspect_ratio(image, result)
        self._check_color_signature(image, result)
        self._check_hero_regions(image, result)
        self._check_star_regions(image, result)

        # Calculate overall validity
        result.calculate_validity(self.required_checks)

        return result

    def _check_resolution(self, image: np.ndarray, result: ValidationResult):
        """Check if image meets minimum resolution requirements."""
        width, height = get_image_dimensions(image)

        passed = width >= self.min_width and height >= self.min_height
        message = f"Resolution {width}x{height}"

        if not passed:
            message += f" (min: {self.min_width}x{self.min_height})"

        result.add_check("resolution", passed, message)

    def _check_aspect_ratio(self, image: np.ndarray, result: ValidationResult):
        """Check if image has typical phone screen aspect ratio."""
        aspect_ratio = get_aspect_ratio(image)

        # Phone screens are typically portrait (width < height)
        # Aspect ratio should be between 0.5 (9:18) and 0.6 (9:15)
        passed = self.min_aspect_ratio <= aspect_ratio <= self.max_aspect_ratio

        message = f"Aspect ratio {aspect_ratio:.3f}"
        if not passed:
            message += f" (expected: {self.min_aspect_ratio:.2f}-{self.max_aspect_ratio:.2f})"

        result.add_check("aspect_ratio", passed, message)

    def _check_color_signature(self, image: np.ndarray, result: ValidationResult):
        """
        Check if image has characteristic color distribution of summoning screens.

        Summoning screens typically have:
        - Blue/purple tones from background
        - Gold/yellow from stars
        - Varied colors from hero portraits
        """
        # Convert to HSV for color analysis
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)

        # Calculate color histogram
        h_hist = cv2.calcHist([hsv], [0], None, [180], [0, 180])
        h_hist = h_hist.flatten() / h_hist.sum()  # Normalize

        # Check for blue/purple tones (hue 90-150) - typical summoning circle
        blue_purple_range = h_hist[90:150].sum()

        # Check for gold/yellow tones (hue 15-30) - stars
        gold_yellow_range = h_hist[15:30].sum()

        # Simple heuristic: should have some blue and some gold
        has_blue = blue_purple_range > 0.05  # At least 5% blue/purple
        has_gold = gold_yellow_range > 0.01  # At least 1% gold/yellow

        passed = has_blue or has_gold  # At least one should be present

        message = f"Blue: {blue_purple_range:.1%}, Gold: {gold_yellow_range:.1%}"
        result.add_check("color_signature", passed, message)

    def _check_hero_regions(self, image: np.ndarray, result: ValidationResult):
        """
        Check for presence of hero portrait regions.

        Summoning screens typically show 5 heroes (or sometimes 3-4 if not all summoned).
        """
        height, width = image.shape[:2]

        # Heroes are typically arranged horizontally
        # Each hero should occupy roughly width/5 of the screen
        # Use edge detection to find regions

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)

        # Look for vertical edges that might separate heroes
        # Sum edges along vertical axis
        vertical_profile = edges.sum(axis=0)

        # Find peaks that might indicate hero boundaries
        # This is a simplified check - just verify there's structure
        mean_intensity = vertical_profile.mean()
        peaks = vertical_profile > (mean_intensity * 1.5)

        # Should have some vertical structure
        structure_ratio = peaks.sum() / len(peaks)

        # More lenient range for different image qualities
        passed = 0.005 < structure_ratio < 0.95  # Some structure but not all edges

        message = f"Vertical structure: {structure_ratio:.1%}"
        result.add_check("hero_regions", passed, message)

    def _check_star_regions(self, image: np.ndarray, result: ValidationResult):
        """
        Check for presence of star regions (gold/yellow areas).

        Stars appear in middle portion below heroes.
        Bottom UI varies (different buttons/prompts), so check middle area.
        """
        height, width = image.shape[:2]

        # Check middle portion where heroes and stars are displayed
        # Skip very top (title bar) and very bottom (variable UI elements)
        middle_portion = image[int(height * 0.2):int(height * 0.75), :]

        # Convert to HSV and look for gold color
        hsv_middle = cv2.cvtColor(middle_portion, cv2.COLOR_BGR2HSV)

        # Create mask for gold/yellow colors (stars)
        gold_lower = np.array([15, 100, 100], dtype=np.uint8)
        gold_upper = np.array([30, 255, 255], dtype=np.uint8)
        gold_mask = cv2.inRange(hsv_middle, gold_lower, gold_upper)

        # Calculate percentage of gold pixels
        gold_ratio = gold_mask.sum() / (255 * gold_mask.size)

        # Very lenient - just needs SOME gold stars visible
        # Range: 0.01% to 25% of middle area (wide range for 1-5 heroes)
        passed = 0.0001 < gold_ratio < 0.25

        message = f"Gold in hero region: {gold_ratio:.2%}"
        result.add_check("star_regions", passed, message)


def validate_summoning_screen(image: np.ndarray) -> ValidationResult:
    """
    Convenience function to validate a summoning screen.

    Args:
        image: Image to validate

    Returns:
        ValidationResult
    """
    validator = SummoningScreenValidator()
    return validator.validate(image)
