"""Template matching for star rating detection."""

import cv2
import numpy as np
from pathlib import Path
from typing import List, Tuple, Dict, Optional

from ..utils.config import get_config


class TemplateMatchResult:
    """Result of template matching."""

    def __init__(
        self,
        star_rating: int,
        confidence: float,
        location: Tuple[int, int] = None,
        scale: float = 1.0
    ):
        """
        Initialize match result.

        Args:
            star_rating: Detected star rating (0=unopened orb, 3, 4, or 5)
            confidence: Match confidence (0.0-1.0)
            location: (x, y) location of match
            scale: Scale at which match was found
        """
        self.star_rating = star_rating
        self.confidence = confidence
        self.location = location
        self.scale = scale

    def __repr__(self) -> str:
        """String representation."""
        return f"TemplateMatchResult(stars={self.star_rating}, confidence={self.confidence:.3f})"


class TemplateMatcher:
    """Performs template matching for star rating detection."""

    def __init__(self):
        """Initialize template matcher with configuration."""
        self.config = get_config()
        self.threshold = self.config.get('detection.template_matching.threshold', 0.75)
        self.scales = self.config.get('detection.template_matching.scales', [0.8, 1.0, 1.2])

        # Get matching method
        method_name = self.config.get('detection.template_matching.method', 'TM_CCOEFF_NORMED')
        self.method = getattr(cv2, method_name, cv2.TM_CCOEFF_NORMED)

        # Load templates
        self.templates = self._load_templates()

    def _load_templates(self) -> Dict[int, List[np.ndarray]]:
        """
        Load all star templates from template directories.

        Returns:
            Dictionary mapping star rating to list of template images
        """
        template_base = Path(self.config.get('templates.base_dir', 'templates'))

        templates = {
            0: [],  # Unopened orbs
            3: [],
            4: [],
            5: []
        }

        for rating in [0, 3, 4, 5]:
            template_dir = template_base / f"{rating}star"

            if not template_dir.exists():
                if rating != 0:  # Don't warn for missing 0-star (optional)
                    print(f"Warning: Template directory not found: {template_dir}")
                continue

            # Load all PNG files in directory
            for template_path in sorted(template_dir.glob("*.png")):
                template = cv2.imread(str(template_path))
                if template is not None:
                    templates[rating].append(template)

        # Print template counts
        for rating, tmpl_list in templates.items():
            if len(tmpl_list) > 0:
                if rating == 0:
                    print(f"Loaded {len(tmpl_list)} templates for unopened orbs")
                else:
                    print(f"Loaded {len(tmpl_list)} templates for {rating}-star")

        return templates

    def match(
        self,
        image: np.ndarray,
        star_ratings: List[int] = None
    ) -> Optional[TemplateMatchResult]:
        """
        Find best matching star rating in image.

        Args:
            image: Star region image to match against
            star_ratings: List of ratings to try (default: [0, 3, 4, 5])

        Returns:
            Best matching result, or None if no good match found
        """
        if star_ratings is None:
            star_ratings = [0, 3, 4, 5]

        best_result = None
        best_confidence = 0.0

        for rating in star_ratings:
            if rating not in self.templates or len(self.templates[rating]) == 0:
                continue

            # Try each template for this rating
            for template in self.templates[rating]:
                # Try multiple scales
                for scale in self.scales:
                    result = self._match_template(image, template, rating, scale)

                    if result and result.confidence > best_confidence:
                        best_confidence = result.confidence
                        best_result = result

        # Only return if confidence exceeds threshold
        if best_result and best_result.confidence >= self.threshold:
            return best_result

        return None

    def _match_template(
        self,
        image: np.ndarray,
        template: np.ndarray,
        rating: int,
        scale: float
    ) -> Optional[TemplateMatchResult]:
        """
        Match a single template against image at a specific scale.

        Args:
            image: Image to search in
            template: Template to search for
            rating: Star rating of this template
            scale: Scale to resize template

        Returns:
            Match result or None
        """
        # Scale template
        if scale != 1.0:
            new_width = int(template.shape[1] * scale)
            new_height = int(template.shape[0] * scale)

            if new_width < 10 or new_height < 10:
                return None

            template_scaled = cv2.resize(
                template,
                (new_width, new_height),
                interpolation=cv2.INTER_LANCZOS4
            )
        else:
            template_scaled = template

        # Check if template fits in image
        if (template_scaled.shape[0] > image.shape[0] or
            template_scaled.shape[1] > image.shape[1]):
            return None

        # Perform template matching
        try:
            result = cv2.matchTemplate(image, template_scaled, self.method)
            min_val, max_val, min_loc, max_loc = cv2.minMaxLoc(result)

            # For TM_CCOEFF_NORMED and TM_CCORR_NORMED, higher is better
            if self.method in [cv2.TM_CCOEFF_NORMED, cv2.TM_CCORR_NORMED]:
                confidence = max_val
                location = max_loc
            else:
                confidence = 1.0 - min_val
                location = min_loc

            return TemplateMatchResult(
                star_rating=rating,
                confidence=confidence,
                location=location,
                scale=scale
            )

        except cv2.error as e:
            print(f"Template matching error: {e}")
            return None

    def match_all_ratings(self, image: np.ndarray) -> Dict[int, TemplateMatchResult]:
        """
        Get match results for all star ratings (ignores threshold).

        Args:
            image: Star region image

        Returns:
            Dictionary mapping rating to best match result for that rating
        """
        results = {}

        for rating in [0, 3, 4, 5]:
            if rating not in self.templates or len(self.templates[rating]) == 0:
                continue

            best_result = None
            best_confidence = 0.0

            # Try each template for this rating
            for template in self.templates[rating]:
                # Try multiple scales
                for scale in self.scales:
                    result = self._match_template(image, template, rating, scale)

                    if result and result.confidence > best_confidence:
                        best_confidence = result.confidence
                        best_result = result

            # Add result regardless of threshold (caller will handle threshold)
            if best_result:
                results[rating] = best_result

        return results

    def count_stars(self, star_image: np.ndarray) -> Tuple[int, float]:
        """
        Determine number of stars in image using template matching.

        Args:
            star_image: Image containing star region

        Returns:
            Tuple of (star_count, confidence)
        """
        result = self.match(star_image)

        if result:
            return result.star_rating, result.confidence
        else:
            # No good match found
            return 0, 0.0

    def has_templates(self) -> bool:
        """Check if any templates are loaded."""
        return any(len(tmpl_list) > 0 for tmpl_list in self.templates.values())

    def get_template_count(self) -> Dict[int, int]:
        """Get count of templates for each rating."""
        return {
            rating: len(tmpl_list)
            for rating, tmpl_list in self.templates.items()
        }
