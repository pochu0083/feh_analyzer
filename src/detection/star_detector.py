"""Main star detection module - orchestrates region extraction and template matching."""

import cv2
import numpy as np
from typing import List, Dict, Tuple, Optional

from .region_detector import RegionDetector
from .template_matcher import TemplateMatcher, TemplateMatchResult
from .star_counter import StarCounter
from ..preprocessing.image_normalizer import ImagePreprocessor
from ..utils.config import get_config


class HeroDetectionResult:
    """Result of star detection for a single hero."""

    def __init__(
        self,
        position: int,
        stars: int = 0,
        confidence: float = 0.0,
        bbox: Tuple[int, int, int, int] = None,
        star_bbox: Tuple[int, int, int, int] = None,
        color_percentages: Dict[str, float] = None,
        color_detection: Dict = None,
        template_detection: Dict = None
    ):
        """
        Initialize hero detection result.

        Args:
            position: Hero position (0-4)
            stars: Detected star rating (0 = no detection, 3/4/5 = detected)
            confidence: Detection confidence (0.0-1.0)
            bbox: Bounding box of hero region (x, y, w, h)
            star_bbox: Bounding box of star region (x, y, w, h)
            color_percentages: Dict with gold, silver, bronze percentages
            color_detection: Dict with color method result (stars, confidence)
            template_detection: Dict with template method result (stars, confidence)
        """
        self.position = position
        self.stars = stars
        self.confidence = confidence
        self.bbox = bbox
        self.star_bbox = star_bbox
        self.detected = stars > 0
        self.color_percentages = color_percentages or {}
        self.color_detection = color_detection or {}
        self.template_detection = template_detection or {}

    def __repr__(self) -> str:
        """String representation."""
        status = f"{self.stars} star" if self.detected else "Not detected"
        return f"Hero {self.position+1}: {status} (conf: {self.confidence:.2f})"

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        result = {
            'position': self.position,
            'stars': self.stars,
            'confidence': round(self.confidence, 3),
            'detected': self.detected
        }

        # Add detailed detection info if available
        if self.color_percentages:
            result['color_percentages'] = {
                'gold': round(self.color_percentages.get('gold', 0), 2),
                'silver': round(self.color_percentages.get('silver', 0), 2),
                'bronze': round(self.color_percentages.get('bronze', 0), 2)
            }

        if self.color_detection:
            result['color_detection'] = {
                'stars': self.color_detection.get('stars'),
                'confidence': round(self.color_detection.get('confidence', 0), 3)
            }

        if self.template_detection:
            result['template_detection'] = {
                'stars': self.template_detection.get('stars'),
                'confidence': round(self.template_detection.get('confidence', 0), 3)
            }

        return result


class StarDetector:
    """Main star detection coordinator."""

    def __init__(self):
        """Initialize star detector with all components."""
        self.config = get_config()
        self.region_detector = RegionDetector()
        self.template_matcher = TemplateMatcher()
        self.star_counter = StarCounter()
        self.preprocessor = ImagePreprocessor()

        # Check if templates are loaded
        if not self.template_matcher.has_templates():
            print("\nWARNING: No star templates found!")
            print("Please run the template extraction tool first:")
            print("  python -m src.tools.extract_templates <sample_image.png>")
            print()

    def detect(
        self,
        image: np.ndarray,
        num_heroes: int = 5,
        debug: bool = False
    ) -> List[HeroDetectionResult]:
        """
        Detect star ratings for all heroes in image.

        Args:
            image: Input image (should be normalized)
            num_heroes: Number of heroes to detect (usually 5)
            debug: Save debug images of star regions

        Returns:
            List of HeroDetectionResult for each hero
        """
        results = []

        # Extract star regions for all heroes
        star_regions = self.region_detector.extract_all_star_regions(image, num_heroes)

        # Extract hero regions to check for unopened orbs
        hero_regions = self.region_detector.extract_hero_regions(image, num_heroes)

        # Detect stars in each region
        for i, region_data in enumerate(star_regions):
            star_image = region_data['star_image']
            position = region_data['position']
            hero_image = hero_regions[i]['image']

            # Debug: save star region
            if debug:
                from pathlib import Path
                debug_dir = Path("data/debug/star_regions")
                debug_dir.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(debug_dir / f"star_region_{position}.png"), star_image)

            # Preprocess star region for better matching
            processed = self._preprocess_star_region(star_image)

            # Debug: save processed star region
            if debug:
                cv2.imwrite(str(debug_dir / f"star_region_{position}_processed.png"), processed)

            # Method 1: Color-based detection (primary)
            color_stars, color_confidence, color_percentages = self._detect_stars_by_color(star_image, position)

            # Method 2: Template matching (fallback) - get best match regardless of threshold
            template_result_all = self.template_matcher.match_all_ratings(processed)

            # Find best template match (even if below threshold)
            best_template_match = None
            best_template_conf = 0.0
            for rating, result in template_result_all.items():
                if result and result.confidence > best_template_conf:
                    best_template_conf = result.confidence
                    best_template_match = result

            # Only use template result if above threshold
            template_result = best_template_match if best_template_match and best_template_match.confidence > 0.60 else None

            # Combine results: prioritize high-confidence template, then color
            if best_template_match and best_template_match.confidence > 0.70:
                # Very high confidence template match - trust it over color
                # (Helps avoid blue orbs being detected as 4-star silver)
                match_result = best_template_match
            elif color_stars and color_confidence > 0.5:
                # High confidence color detection
                match_result = type('obj', (object,), {
                    'star_rating': color_stars,
                    'confidence': color_confidence
                })()
            elif template_result and template_result.confidence > 0.60:
                # Good template match (fallback)
                match_result = template_result
            elif color_stars:
                # Low confidence color detection, but still usable
                match_result = type('obj', (object,), {
                    'star_rating': color_stars,
                    'confidence': color_confidence
                })()
            else:
                # Don't use low confidence template matches
                match_result = None

            # Special check: if template strongly disagrees with color detection (safety check)
            # If color says 4-star but template strongly says 0-star, trust template
            # (Helps catch blue orbs and other edge cases)
            if match_result and match_result.star_rating == 4:
                if best_template_match and best_template_match.star_rating == 0 and best_template_conf > 0.70:
                    match_result = None  # Override to unopened

            # Debug output
            if debug:
                print(f"  Hero {position+1}:")
                print(f"    Color percentages: Gold={color_percentages['gold']:.2f}%, Silver={color_percentages['silver']:.2f}%, Bronze={color_percentages['bronze']:.2f}%")
                color_str = f"{color_stars} star ({color_confidence:.3f})" if color_stars else "None"
                # Show best template match even if below threshold
                if best_template_match:
                    template_str = f"{best_template_match.star_rating} star ({best_template_match.confidence:.3f})"
                    if best_template_match.confidence < 0.60:
                        template_str += " [below 0.60]"
                else:
                    template_str = "None"
                final_str = f"{match_result.star_rating} star ({match_result.confidence:.3f})" if match_result else "None"
                print(f"    Color: {color_str}, Template: {template_str} -> Final: {final_str}")

            # Prepare detection details for JSON output
            color_det = {
                'stars': color_stars,
                'confidence': color_confidence
            }
            template_det = {
                'stars': best_template_match.star_rating if best_template_match else None,
                'confidence': best_template_match.confidence if best_template_match else 0.0
            }

            # Check if this is an unopened orb based on template matching AND color
            # If both methods give low confidence (<0.30) AND orb colors detected, skip
            is_very_low_confidence = match_result is None or match_result.confidence < 0.30
            has_orb_colors = self._is_unopened_orb(hero_image, position)

            if is_very_low_confidence and has_orb_colors:
                # Skip unopened orbs
                if debug:
                    print(f"    -> Unopened orb (skipped)")

                result = HeroDetectionResult(
                    position=position,
                    stars=0,
                    confidence=0.0,
                    bbox=region_data['hero_bbox'],
                    star_bbox=region_data['star_bbox'],
                    color_percentages=color_percentages,
                    color_detection=color_det,
                    template_detection=template_det
                )
            else:
                # Hero detected (even if low confidence)
                # Debug: print match confidence
                if debug:
                    if match_result:
                        print(f"    -> Detected: {match_result.star_rating} star (conf: {match_result.confidence:.3f})")
                    else:
                        print(f"    -> No match above threshold")

                if match_result:
                    # Successful detection
                    result = HeroDetectionResult(
                        position=position,
                        stars=match_result.star_rating,
                        confidence=match_result.confidence,
                        bbox=region_data['hero_bbox'],
                        star_bbox=region_data['star_bbox'],
                        color_percentages=color_percentages,
                        color_detection=color_det,
                        template_detection=template_det
                    )
                else:
                    # No match found
                    result = HeroDetectionResult(
                        position=position,
                        stars=0,
                        confidence=0.0,
                        bbox=region_data['hero_bbox'],
                        star_bbox=region_data['star_bbox'],
                        color_percentages=color_percentages,
                        color_detection=color_det,
                        template_detection=template_det
                    )

            results.append(result)

        return results

    def _preprocess_star_region(self, star_image: np.ndarray) -> np.ndarray:
        """
        Preprocess star region for better template matching.

        Args:
            star_image: Raw star region image

        Returns:
            Preprocessed image
        """
        # Apply contrast enhancement
        processed = self.preprocessor.prepare_for_detection(star_image)

        # Use enhanced version for matching
        return processed['enhanced']

    def _detect_stars_by_color(self, star_image: np.ndarray, position: int = 0) -> Tuple[Optional[int], float, Dict[str, float]]:
        """
        Detect star rating using specific star color matching.

        Args:
            star_image: Star region image
            position: Hero position (0-4) for position-specific thresholds

        Returns:
            Tuple of (star_rating, confidence, color_percentages)
        """
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(star_image, cv2.COLOR_BGR2RGB)

        # Define target star colors (from user analysis)
        gold_rgb = np.array([248, 227, 129])    # #f8e381 - 5★
        silver_rgb = np.array([160, 187, 195])  # #a0bbc3 - 4★
        bronze_rgb = np.array([207, 132, 83])   # #cf8453 - 3★

        tolerance = 30

        # Create color masks
        def create_mask(target):
            lower = np.clip(target - tolerance, 0, 255).astype(np.uint8)
            upper = np.clip(target + tolerance, 0, 255).astype(np.uint8)
            return cv2.inRange(rgb_image, lower, upper)

        gold_mask = create_mask(gold_rgb)
        silver_mask = create_mask(silver_rgb)
        bronze_mask = create_mask(bronze_rgb)

        # Add HSV-based gold detection for cross-device robustness
        # RGB matching is too narrow for iPad/different screen color profiles
        hsv_image = cv2.cvtColor(star_image, cv2.COLOR_BGR2HSV)
        gold_hsv_lower = np.array(self.config.get('detection.color_ranges.gold_hsv_lower', [15, 100, 100]))
        gold_hsv_upper = np.array(self.config.get('detection.color_ranges.gold_hsv_upper', [30, 255, 255]))
        gold_mask_hsv = cv2.inRange(hsv_image, gold_hsv_lower, gold_hsv_upper)
        gold_mask = cv2.bitwise_or(gold_mask, gold_mask_hsv)

        # Calculate percentages
        total_pixels = star_image.shape[0] * star_image.shape[1]
        gold_pct = np.count_nonzero(gold_mask) / total_pixels
        silver_pct = np.count_nonzero(silver_mask) / total_pixels
        bronze_pct = np.count_nonzero(bronze_mask) / total_pixels

        # Store percentages for debug output
        color_percentages = {
            'gold': gold_pct * 100,
            'silver': silver_pct * 100,
            'bronze': bronze_pct * 100
        }

        # Position-specific silver thresholds (based on HALVED template analysis with #a0bbc3)
        # Background silver: [0.77%, 27.60%, 20.62%, 20.56%, 0.00%]
        # 4-star silver: [11.67%, 30.62%, 24.75%, 25.87%, 12.19%]
        position_silver_thresholds = {
            0: 0.0622,   # Hero 1: Midpoint 6.22%
            1: 0.2911,   # Hero 2: Midpoint 29.11%
            2: 0.2268,   # Hero 3: Midpoint 22.68% (Fixed: 4★ > background now!)
            3: 0.2322,   # Hero 4: Midpoint 23.22%
            4: 0.0610,   # Hero 5: Midpoint 6.10%
        }

        # Classification based on halved template analysis:
        # 5★: ≥1.5% gold (measured range: 1.27%-2.45%)
        # 3★: ≥2.2% bronze (measured range: 2.18%-2.74%)
        # 4★: position-specific silver thresholds
        # Unopened: None of the conditions match

        # Check 5-star first (gold is distinctive)
        gold_threshold = 0.015  # At least 1.5% gold
        if gold_pct >= gold_threshold:
            # Check if silver is overwhelmingly dominant (suggesting 4★ not 5★)
            if silver_pct > 0.30 and silver_pct > gold_pct * 10:
                # Silver is much more dominant, likely 4-star
                pass  # Fall through to 4-star check
            else:
                # Gold detected - this is a 5-star
                confidence = min(1.0, 0.5 + (gold_pct / 0.025) * 0.5)
                return 5, confidence, color_percentages

        # Check 3-star second (bronze is distinctive)
        bronze_threshold = 0.022  # At least 2.2% bronze
        if bronze_pct >= bronze_threshold:
            # Check if silver is overwhelmingly dominant (suggesting 4★ not 3★)
            if silver_pct > 0.40 and silver_pct > bronze_pct * 8:
                # Silver is much more dominant, likely 4-star
                pass  # Fall through to 4-star check
            else:
                # Bronze detected - this is a 3-star
                confidence = min(1.0, 0.5 + (bronze_pct / 0.028) * 0.5)
                return 3, confidence, color_percentages

        # Check 4-star last (silver with position-specific threshold)
        silver_threshold = position_silver_thresholds.get(position, 0.10)

        # Check if silver exceeds threshold (works for all heroes with halved templates)
        if silver_pct > silver_threshold:
            # Silver detected - this is a 4-star
            # Higher silver percentage = higher confidence (relative to threshold)
            excess = silver_pct - silver_threshold
            confidence = min(0.95, 0.70 + excess * 2)
            return 4, confidence, color_percentages

        # No clear star color detected - unopened orb
        return None, 0.0, color_percentages

    def _is_unopened_orb(self, star_image: np.ndarray, position: int = 0) -> bool:
        """
        Detect if the region contains an unopened orb (no hero).

        Args:
            star_image: Star region image
            position: Hero position (0-4)

        Returns:
            True if unopened orb, False if hero present
        """
        # Use color-based detection to check for star colors
        rating, confidence, color_percentages = self._detect_stars_by_color(star_image, position)

        # If no star colors detected, it's likely an unopened orb
        return rating is None

    def visualize_detection(
        self,
        image: np.ndarray,
        results: List[HeroDetectionResult],
        show_confidence: bool = True
    ) -> np.ndarray:
        """
        Create visualization of detection results.

        Args:
            image: Original image
            results: Detection results
            show_confidence: Whether to show confidence values

        Returns:
            Image with detection results drawn
        """
        vis_image = image.copy()

        for result in results:
            if result.star_bbox is None:
                continue

            x, y, w, h = result.star_bbox

            # Choose color based on star rating
            if result.detected:
                if result.stars == 5:
                    # Gold for 5-star
                    color = (0, 215, 255)  # BGR: Yellow/Gold
                elif result.stars == 4:
                    # Blue for 4-star
                    color = (255, 150, 50)  # BGR: Light Blue
                elif result.stars == 3:
                    # Orange for 3-star
                    color = (0, 140, 255)  # BGR: Orange
                else:
                    # Green for other
                    color = (0, 255, 0)
            else:
                # Red for no detection / unopened orb
                color = (0, 0, 255)

            # Draw star region box
            cv2.rectangle(vis_image, (x, y), (x+w, y+h), color, 2)

            # Draw hero label and star rating
            hero_label = f"Hero {result.position + 1}"

            if result.detected:
                star_text = f"{result.stars} star"
                if show_confidence:
                    star_text += f" ({result.confidence:.2f})"

                # Position hero label above the box
                label_y = max(y - 25, 35)
                cv2.putText(
                    vis_image,
                    hero_label,
                    (x, label_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    2
                )

                # Position star rating below hero label
                text_y = max(y - 10, 50)
                cv2.putText(
                    vis_image,
                    star_text,
                    (x, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    2
                )
            else:
                # Draw hero label and "Orb" for unopened orbs
                label_y = max(y - 10, 20)
                cv2.putText(
                    vis_image,
                    f"{hero_label}: Orb",
                    (x, label_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    2
                )

        return vis_image

    def calculate_statistics(
        self,
        results: List[HeroDetectionResult]
    ) -> Dict[str, any]:
        """
        Calculate statistics from detection results.

        Args:
            results: List of detection results

        Returns:
            Dictionary with statistics
        """
        total = len(results)
        detected = sum(1 for r in results if r.detected)
        not_detected = total - detected

        # Count each star rating
        three_star = sum(1 for r in results if r.stars == 3)
        four_star = sum(1 for r in results if r.stars == 4)
        five_star = sum(1 for r in results if r.stars == 5)

        # Calculate rates (only for detected heroes)
        if detected > 0:
            three_star_rate = three_star / detected
            four_star_rate = four_star / detected
            five_star_rate = five_star / detected
        else:
            three_star_rate = 0.0
            four_star_rate = 0.0
            five_star_rate = 0.0

        # Average confidence
        confidences = [r.confidence for r in results if r.detected]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        return {
            'total_heroes': total,
            'detected': detected,
            'not_detected': not_detected,
            'three_star': three_star,
            'four_star': four_star,
            'five_star': five_star,
            'three_star_rate': round(three_star_rate, 3),
            'four_star_rate': round(four_star_rate, 3),
            'five_star_rate': round(five_star_rate, 3),
            'avg_confidence': round(avg_confidence, 3)
        }

    def format_results(self, results: List[HeroDetectionResult]) -> str:
        """
        Format detection results as a readable string.

        Args:
            results: Detection results

        Returns:
            Formatted string
        """
        lines = ["Detection Results:", "=" * 50]

        for result in results:
            lines.append(str(result))

        lines.append("=" * 50)

        # Add statistics
        stats = self.calculate_statistics(results)

        lines.append(f"\nStatistics:")
        lines.append(f"  Total heroes: {stats['total_heroes']}")
        lines.append(f"  Detected: {stats['detected']}")
        lines.append(f"  Not detected: {stats['not_detected']}")
        lines.append(f"\nStar Distribution:")
        lines.append(f"  5 star: {stats['five_star']} ({stats['five_star_rate']:.1%})")
        lines.append(f"  4 star: {stats['four_star']} ({stats['four_star_rate']:.1%})")
        lines.append(f"  3 star: {stats['three_star']} ({stats['three_star_rate']:.1%})")
        lines.append(f"\nAverage Confidence: {stats['avg_confidence']:.2%}")

        return "\n".join(lines)
