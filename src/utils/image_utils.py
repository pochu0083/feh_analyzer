"""Common image processing utilities."""

import cv2
import numpy as np
from pathlib import Path
from typing import Tuple, Optional
from PIL import Image


def load_image(image_path: str) -> Optional[np.ndarray]:
    """
    Load an image from file using OpenCV.

    Args:
        image_path: Path to image file

    Returns:
        Image as numpy array in BGR format, or None if loading fails
    """
    try:
        img = cv2.imread(str(image_path))
        if img is None:
            # Try with PIL as fallback
            pil_img = Image.open(image_path)
            img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
        return img
    except Exception as e:
        print(f"Error loading image {image_path}: {e}")
        return None


def save_image(image: np.ndarray, output_path: str) -> bool:
    """
    Save an image to file.

    Args:
        image: Image as numpy array
        output_path: Path to save image

    Returns:
        True if successful, False otherwise
    """
    try:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_path), image)
        return True
    except Exception as e:
        print(f"Error saving image to {output_path}: {e}")
        return False


def get_image_dimensions(image: np.ndarray) -> Tuple[int, int]:
    """
    Get image dimensions.

    Args:
        image: Image as numpy array

    Returns:
        Tuple of (width, height)
    """
    height, width = image.shape[:2]
    return width, height


def get_aspect_ratio(image: np.ndarray) -> float:
    """
    Calculate aspect ratio (width/height).

    Args:
        image: Image as numpy array

    Returns:
        Aspect ratio as float
    """
    width, height = get_image_dimensions(image)
    return width / height if height > 0 else 0.0


def resize_image(
    image: np.ndarray,
    target_width: int = None,
    target_height: int = None,
    maintain_aspect: bool = True,
    interpolation: int = cv2.INTER_LANCZOS4
) -> np.ndarray:
    """
    Resize image to target dimensions.

    Args:
        image: Image as numpy array
        target_width: Target width (if None, calculated from height)
        target_height: Target height (if None, calculated from width)
        maintain_aspect: Whether to maintain aspect ratio
        interpolation: OpenCV interpolation method

    Returns:
        Resized image
    """
    if target_width is None and target_height is None:
        return image

    height, width = image.shape[:2]
    aspect_ratio = width / height

    if maintain_aspect:
        if target_height and not target_width:
            target_width = int(target_height * aspect_ratio)
        elif target_width and not target_height:
            target_height = int(target_width / aspect_ratio)
        elif target_width and target_height:
            # Fit to match target aspect ratio
            target_aspect = target_width / target_height
            if aspect_ratio > target_aspect:
                # Image is wider, fit to width
                target_height = int(target_width / aspect_ratio)
            else:
                # Image is taller, fit to height
                target_width = int(target_height * aspect_ratio)

    return cv2.resize(image, (target_width, target_height), interpolation=interpolation)


def enhance_contrast(image: np.ndarray, clip_limit: float = 3.0, tile_size: int = 8) -> np.ndarray:
    """
    Enhance image contrast using CLAHE (Contrast Limited Adaptive Histogram Equalization).

    Args:
        image: Image as numpy array (BGR)
        clip_limit: Threshold for contrast limiting
        tile_size: Size of grid for histogram equalization

    Returns:
        Contrast-enhanced image
    """
    # Convert to LAB color space
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)

    # Apply CLAHE to L channel
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_size, tile_size))
    l_enhanced = clahe.apply(l)

    # Merge and convert back to BGR
    lab_enhanced = cv2.merge([l_enhanced, a, b])
    enhanced = cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2BGR)

    return enhanced


def convert_to_hsv(image: np.ndarray) -> np.ndarray:
    """
    Convert BGR image to HSV color space.

    Args:
        image: Image in BGR format

    Returns:
        Image in HSV format
    """
    return cv2.cvtColor(image, cv2.COLOR_BGR2HSV)


def create_color_mask(
    image_hsv: np.ndarray,
    lower_bound: Tuple[int, int, int],
    upper_bound: Tuple[int, int, int]
) -> np.ndarray:
    """
    Create a binary mask for a specific color range in HSV.

    Args:
        image_hsv: Image in HSV format
        lower_bound: Lower HSV bound (H, S, V)
        upper_bound: Upper HSV bound (H, S, V)

    Returns:
        Binary mask where pixels in range are white (255)
    """
    lower = np.array(lower_bound, dtype=np.uint8)
    upper = np.array(upper_bound, dtype=np.uint8)
    return cv2.inRange(image_hsv, lower, upper)


def draw_rectangle(
    image: np.ndarray,
    top_left: Tuple[int, int],
    bottom_right: Tuple[int, int],
    color: Tuple[int, int, int] = (0, 255, 0),
    thickness: int = 2
) -> np.ndarray:
    """
    Draw a rectangle on the image.

    Args:
        image: Image to draw on (will be copied)
        top_left: (x, y) of top-left corner
        bottom_right: (x, y) of bottom-right corner
        color: BGR color tuple
        thickness: Line thickness

    Returns:
        Image with rectangle drawn
    """
    img_copy = image.copy()
    cv2.rectangle(img_copy, top_left, bottom_right, color, thickness)
    return img_copy


def draw_text(
    image: np.ndarray,
    text: str,
    position: Tuple[int, int],
    color: Tuple[int, int, int] = (0, 255, 0),
    font_scale: float = 0.7,
    thickness: int = 2
) -> np.ndarray:
    """
    Draw text on the image.

    Args:
        image: Image to draw on (will be copied)
        text: Text to draw
        position: (x, y) position for text
        color: BGR color tuple
        font_scale: Font scale factor
        thickness: Text thickness

    Returns:
        Image with text drawn
    """
    img_copy = image.copy()
    cv2.putText(
        img_copy, text, position,
        cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness
    )
    return img_copy
