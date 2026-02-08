"""Image normalization and preprocessing for FEH screenshots."""

import cv2
import numpy as np
from typing import Tuple, Dict, Any

from ..utils.image_utils import (
    get_image_dimensions,
    get_aspect_ratio,
    resize_image,
    enhance_contrast,
    convert_to_hsv
)
from ..utils.config import get_config


class ImageNormalizer:
    """Normalizes images from different resolutions to standard size."""

    def __init__(self, target_resolution: Tuple[int, int] = None):
        """
        Initialize the image normalizer.

        Args:
            target_resolution: Target (width, height) for normalization.
                             If None, uses value from config (default: 1920x1080)
        """
        config = get_config()

        if target_resolution is None:
            target_resolution = tuple(config.get('detection.regions.target_resolution', [1920, 1080]))

        self.target_width, self.target_height = target_resolution
        self.target_aspect_ratio = self.target_width / self.target_height

    def normalize(self, image: np.ndarray, enhance: bool = True) -> Dict[str, Any]:
        """
        Normalize image to standard resolution while preserving aspect ratio.

        Args:
            image: Input image as numpy array
            enhance: Whether to apply contrast enhancement

        Returns:
            Dictionary containing:
                - 'normalized': Normalized image
                - 'original_size': Original (width, height)
                - 'normalized_size': New (width, height)
                - 'scale_factor': Scaling factor applied
                - 'enhanced': Contrast-enhanced version (if enhance=True)
                - 'hsv': HSV version of normalized image
        """
        original_width, original_height = get_image_dimensions(image)
        original_aspect = get_aspect_ratio(image)

        # Calculate target dimensions maintaining aspect ratio
        if original_aspect > self.target_aspect_ratio:
            # Image is wider, scale to target width
            new_width = self.target_width
            new_height = int(self.target_width / original_aspect)
        else:
            # Image is taller, scale to target height
            new_height = self.target_height
            new_width = int(self.target_height * original_aspect)

        # Resize image
        normalized = resize_image(
            image,
            target_width=new_width,
            target_height=new_height,
            maintain_aspect=True,
            interpolation=cv2.INTER_LANCZOS4
        )

        scale_factor = new_width / original_width

        result = {
            'normalized': normalized,
            'original_size': (original_width, original_height),
            'normalized_size': (new_width, new_height),
            'scale_factor': scale_factor,
        }

        # Optional contrast enhancement
        if enhance:
            result['enhanced'] = enhance_contrast(normalized)
        else:
            result['enhanced'] = normalized

        # Also provide HSV version for color-based detection
        result['hsv'] = convert_to_hsv(normalized)

        return result

    def denormalize_coordinates(
        self,
        coordinates: Tuple[int, int],
        scale_factor: float
    ) -> Tuple[int, int]:
        """
        Convert normalized coordinates back to original image coordinates.

        Args:
            coordinates: (x, y) in normalized image
            scale_factor: Scale factor from normalization

        Returns:
            (x, y) in original image coordinates
        """
        x, y = coordinates
        orig_x = int(x / scale_factor)
        orig_y = int(y / scale_factor)
        return orig_x, orig_y

    def denormalize_region(
        self,
        region: Tuple[int, int, int, int],
        scale_factor: float
    ) -> Tuple[int, int, int, int]:
        """
        Convert normalized region (bbox) back to original image coordinates.

        Args:
            region: (x, y, width, height) in normalized image
            scale_factor: Scale factor from normalization

        Returns:
            (x, y, width, height) in original image coordinates
        """
        x, y, w, h = region
        orig_x = int(x / scale_factor)
        orig_y = int(y / scale_factor)
        orig_w = int(w / scale_factor)
        orig_h = int(h / scale_factor)
        return orig_x, orig_y, orig_w, orig_h


class ImagePreprocessor:
    """Handles image preprocessing pipeline including normalization and enhancement."""

    def __init__(self):
        """Initialize preprocessor with configuration."""
        self.config = get_config()
        self.normalizer = ImageNormalizer()

    def preprocess(self, image: np.ndarray, enhance: bool = True) -> Dict[str, Any]:
        """
        Run full preprocessing pipeline on image.

        Args:
            image: Input image
            enhance: Whether to enhance contrast

        Returns:
            Dictionary with normalized and preprocessed versions
        """
        return self.normalizer.normalize(image, enhance=enhance)

    def prepare_for_detection(self, image: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Prepare image for star detection by creating multiple processed versions.

        Args:
            image: Input image (already normalized)

        Returns:
            Dictionary containing:
                - 'original': Original normalized image
                - 'enhanced': Contrast enhanced version
                - 'hsv': HSV color space version
                - 'gray': Grayscale version
                - 'edges': Edge-detected version
        """
        config = self.config

        # Enhance contrast
        enhanced = enhance_contrast(image)

        # Convert to different color spaces
        hsv = convert_to_hsv(enhanced)
        gray = cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY)

        # Edge detection
        edges = cv2.Canny(gray, 50, 150)

        return {
            'original': image,
            'enhanced': enhanced,
            'hsv': hsv,
            'gray': gray,
            'edges': edges,
        }

    def create_star_color_mask(self, image_hsv: np.ndarray) -> np.ndarray:
        """
        Create a binary mask highlighting gold/yellow star regions.

        Args:
            image_hsv: Image in HSV color space

        Returns:
            Binary mask with star regions highlighted
        """
        config = self.config

        # Get gold color range from config
        gold_lower = config.get('detection.color_ranges.gold_hsv_lower', [15, 100, 100])
        gold_upper = config.get('detection.color_ranges.gold_hsv_upper', [30, 255, 255])

        # Create mask
        lower = np.array(gold_lower, dtype=np.uint8)
        upper = np.array(gold_upper, dtype=np.uint8)
        mask = cv2.inRange(image_hsv, lower, upper)

        # Clean up mask with morphological operations
        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)

        return mask
