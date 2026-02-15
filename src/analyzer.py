"""Main analyzer that orchestrates the complete analysis pipeline."""

import cv2
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional
import json
import csv
from datetime import datetime

from .utils.image_utils import load_image, save_image, get_image_dimensions
from .preprocessing.image_normalizer import ImagePreprocessor
from .validation.screen_validator import SummoningScreenValidator
from .detection.star_detector import StarDetector
from .utils.config import get_config


class AnalysisResult:
    """Result of analyzing a single image."""

    def __init__(
        self,
        filename: str,
        success: bool,
        validation_result=None,
        detection_results: List = None,
        statistics: Dict = None,
        error_message: str = None
    ):
        """
        Initialize analysis result.

        Args:
            filename: Name of analyzed file
            success: Whether analysis succeeded
            validation_result: Validation result object
            detection_results: List of detection results
            statistics: Statistics dictionary
            error_message: Error message if failed
        """
        self.filename = filename
        self.success = success
        self.validation_result = validation_result
        self.detection_results = detection_results or []
        self.statistics = statistics or {}
        self.error_message = error_message

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON export."""
        return {
            'filename': self.filename,
            'success': self.success,
            'validation_passed': self.validation_result.is_valid if self.validation_result else False,
            'heroes': [r.to_dict() for r in self.detection_results],
            'statistics': self.statistics,
            'error_message': self.error_message
        }

    def __str__(self) -> str:
        """String representation."""
        if not self.success:
            return f"Analysis failed for {self.filename}: {self.error_message}"

        lines = [
            f"\nAnalysis Result: {self.filename}",
            "=" * 60
        ]

        if self.validation_result:
            lines.append(f"Validation: {'PASSED' if self.validation_result.is_valid else 'FAILED'}")

        if self.detection_results:
            lines.append("\nHeroes:")
            for result in self.detection_results:
                lines.append(f"  {result}")

        if self.statistics:
            lines.append(f"\nStatistics:")
            lines.append(f"  5 star: {self.statistics['five_star']} ({self.statistics['five_star_rate']:.1%})")
            lines.append(f"  4 star: {self.statistics['four_star']} ({self.statistics['four_star_rate']:.1%})")
            lines.append(f"  3 star: {self.statistics['three_star']} ({self.statistics['three_star_rate']:.1%})")

        return "\n".join(lines)


class FEHAnalyzer:
    """Main FEH summoning image analyzer."""

    def __init__(self):
        """Initialize analyzer with all components."""
        self.config = get_config()
        self.preprocessor = ImagePreprocessor()
        self.validator = SummoningScreenValidator()
        self.detector = StarDetector()

    def analyze_image(
        self,
        image_path: str,
        save_debug: bool = False,
        skip_validation: bool = False,
        verbose: bool = False
    ) -> AnalysisResult:
        """
        Analyze a single summoning image.

        Args:
            image_path: Path to image file
            save_debug: Whether to save debug visualization

        Returns:
            AnalysisResult
        """
        filename = Path(image_path).name

        # Load image
        image = load_image(image_path)
        if image is None:
            return AnalysisResult(
                filename=filename,
                success=False,
                error_message="Failed to load image"
            )

        try:
            # Validate ORIGINAL image first (before normalization)
            validation_result = self.validator.validate(image)

            if verbose:
                print(f"\n{validation_result}")

            if not skip_validation and not validation_result.is_valid:
                # Save debug image even for failed validation so user can see why
                if save_debug:
                    self._save_debug_visualization(
                        image, [], filename, validation_result
                    )
                return AnalysisResult(
                    filename=filename,
                    success=False,
                    validation_result=validation_result,
                    error_message="Image validation failed - may not be a summoning screen"
                )

            # Preprocess and normalize AFTER validation passes
            preprocessed = self.preprocessor.preprocess(image, enhance=True)
            normalized_image = preprocessed['normalized']

            # Detect stars on ORIGINAL image (no scaling)
            detection_results = self.detector.detect(image, debug=save_debug)

            # Calculate statistics
            statistics = self.detector.calculate_statistics(detection_results)

            # Save debug visualization if requested
            if save_debug:
                self._save_debug_visualization(
                    image, detection_results, filename, validation_result
                )

            return AnalysisResult(
                filename=filename,
                success=True,
                validation_result=validation_result,
                detection_results=detection_results,
                statistics=statistics
            )

        except Exception as e:
            return AnalysisResult(
                filename=filename,
                success=False,
                error_message=f"Analysis error: {str(e)}"
            )

    def analyze_batch(
        self,
        image_paths: List[str],
        save_debug: bool = False,
        skip_validation: bool = False,
        verbose: bool = False
    ) -> List[AnalysisResult]:
        """
        Analyze multiple images.

        Args:
            image_paths: List of image file paths
            save_debug: Whether to save debug visualizations

        Returns:
            List of AnalysisResult
        """
        results = []

        for i, image_path in enumerate(image_paths, 1):
            print(f"\nAnalyzing image {i}/{len(image_paths)}: {image_path}")
            result = self.analyze_image(image_path, save_debug=save_debug, skip_validation=skip_validation, verbose=verbose)
            results.append(result)

            if result.success:
                print(f"  ✓ Success: {result.statistics['detected']}/{result.statistics['total_heroes']} heroes detected")
            else:
                print(f"  ✗ Failed: {result.error_message}")
                if verbose and result.validation_result:
                    print(f"\n{result.validation_result}\n")

        return results

    def _save_debug_visualization(
        self,
        image: np.ndarray,
        detection_results: List,
        filename: str,
        validation_result=None
    ):
        """Save debug visualization showing detection and validation results."""
        debug_dir = Path(self.config.get('output.debug_dir', 'data/debug'))
        debug_dir.mkdir(parents=True, exist_ok=True)

        # Create visualization with detection boxes
        vis_image = self.detector.visualize_detection(image, detection_results)

        # Draw validation region and result
        self._draw_validation_overlay(vis_image, validation_result)

        # Save
        output_path = debug_dir / f"debug_{filename}"
        save_image(vis_image, str(output_path))
        print(f"  Debug image saved to: {output_path}")

    def _draw_validation_overlay(self, vis_image: np.ndarray, validation_result=None):
        """Draw the validation template region and match result on the image."""
        height, width = vis_image.shape[:2]

        # Draw validation region box
        template_region = self.config.get('validation.template_region', None)
        if template_region is None:
            return

        x1_r, y1_r, x2_r, y2_r = template_region
        ref_res = self.config.get('detection.regions.reference_resolution', [width, height])
        ref_w, ref_h = ref_res
        ref_aspect = ref_w / ref_h
        img_aspect = width / height

        if img_aspect > ref_aspect:
            scale = height / ref_h
            x_offset = (width - ref_w * scale) / 2
            y_offset = 0
        else:
            scale = width / ref_w
            x_offset = 0
            y_offset = (height - ref_h * scale) / 2

        x1 = int(x_offset + x1_r * ref_w * scale)
        y1 = int(y_offset + y1_r * ref_h * scale)
        x2 = int(x_offset + x2_r * ref_w * scale)
        y2 = int(y_offset + y2_r * ref_h * scale)

        # Determine pass/fail color and label
        if validation_result and 'screen_template' in validation_result.checks:
            passed = validation_result.checks['screen_template']
            color = (0, 255, 0) if passed else (0, 0, 255)  # Green if pass, red if fail
            label = "VALID" if passed else "INVALID"
        else:
            color = (255, 255, 0)  # Yellow if no result available
            label = "VALIDATION"

        # Draw the region box
        cv2.rectangle(vis_image, (x1, y1), (x2, y2), color, 3)

        # Draw label above the box
        label_y = max(y1 - 10, 25)
        cv2.putText(vis_image, label, (x1, label_y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        # Draw overall validation status at top of image
        if validation_result:
            overall = "PASS" if validation_result.is_valid else "FAIL"
            overall_color = (0, 255, 0) if validation_result.is_valid else (0, 0, 255)
            cv2.putText(vis_image, f"Validation: {overall}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, overall_color, 2)

    def save_results_json(
        self,
        results: List[AnalysisResult],
        output_path: str
    ) -> bool:
        """
        Save analysis results to JSON file.

        Args:
            results: List of analysis results
            output_path: Path to output JSON file

        Returns:
            True if successful
        """
        try:
            # Prepare data
            data = {
                'total_images': len(results),
                'successful': sum(1 for r in results if r.success),
                'failed': sum(1 for r in results if not r.success),
                'results': [r.to_dict() for r in results]
            }

            # Calculate aggregate statistics
            all_heroes = []
            for result in results:
                if result.success:
                    all_heroes.extend([r.to_dict() for r in result.detection_results])

            if all_heroes:
                detected = [h for h in all_heroes if h['detected']]
                total = len(detected)

                if total > 0:
                    five_star = sum(1 for h in detected if h['stars'] == 5)
                    four_star = sum(1 for h in detected if h['stars'] == 4)
                    three_star = sum(1 for h in detected if h['stars'] == 3)

                    data['aggregate_statistics'] = {
                        'total_summons': total,
                        '5_star': five_star,
                        '4_star': four_star,
                        '3_star': three_star,
                        '5_star_rate': round(five_star / total, 4),
                        '4_star_rate': round(four_star / total, 4),
                        '3_star_rate': round(three_star / total, 4)
                    }

            # Save to file
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            print(f"\nResults saved to: {output_path}")
            return True

        except Exception as e:
            print(f"Error saving results: {e}")
            return False

    def save_results_csv(
        self,
        results: List[AnalysisResult],
        output_path: str,
        append: bool = False
    ) -> bool:
        """
        Save analysis results to CSV file with summary statistics at the bottom.

        When appending, reads existing data rows, merges with new results,
        and rewrites the file with updated summary statistics.

        Args:
            results: List of analysis results
            output_path: Path to output CSV file
            append: If True, append to existing file; otherwise overwrite

        Returns:
            True if successful
        """
        try:
            fieldnames = [
                'filename', 'hero1_stars', 'hero2_stars', 'hero3_stars',
                'hero4_stars', 'hero5_stars', 'total_3star', 'total_4star',
                'total_5star', 'detected_heroes', 'avg_confidence'
            ]
            summary_labels = {'TOTAL', 'RATE(%)'}

            path = Path(output_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            file_exists = path.exists() and path.stat().st_size > 0

            # Read existing data rows when appending
            existing_rows = []
            if append and file_exists:
                with open(path, 'r', newline='', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row.get('filename') not in summary_labels:
                            existing_rows.append(row)

            # Build new rows from current results
            new_rows = []
            for result in results:
                if not result.success:
                    continue

                hero_stars = {f'hero{i+1}_stars': 0 for i in range(5)}
                for det in result.detection_results:
                    key = f'hero{det.position+1}_stars'
                    if key in hero_stars:
                        hero_stars[key] = det.stars

                stats = result.statistics
                confidences = [d.confidence for d in result.detection_results if d.detected]
                avg_conf = round(sum(confidences) / len(confidences), 3) if confidences else 0.0

                new_rows.append({
                    'filename': result.filename,
                    **hero_stars,
                    'total_3star': stats.get('three_star', 0),
                    'total_4star': stats.get('four_star', 0),
                    'total_5star': stats.get('five_star', 0),
                    'detected_heroes': stats.get('detected', 0),
                    'avg_confidence': avg_conf
                })

            all_rows = existing_rows + new_rows

            # Calculate aggregate summary from all rows
            total_3 = sum(int(r.get('total_3star', 0)) for r in all_rows)
            total_4 = sum(int(r.get('total_4star', 0)) for r in all_rows)
            total_5 = sum(int(r.get('total_5star', 0)) for r in all_rows)
            total_detected = sum(int(r.get('detected_heroes', 0)) for r in all_rows)

            if total_detected > 0:
                rate_3 = round(total_3 / total_detected * 100, 1)
                rate_4 = round(total_4 / total_detected * 100, 1)
                rate_5 = round(total_5 / total_detected * 100, 1)
            else:
                rate_3 = rate_4 = rate_5 = 0.0

            # Write everything: header + data rows + summary
            with open(path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()

                for row in all_rows:
                    writer.writerow(row)

                # Summary rows
                writer.writerow({
                    'filename': 'TOTAL',
                    'hero1_stars': '', 'hero2_stars': '', 'hero3_stars': '',
                    'hero4_stars': '', 'hero5_stars': '',
                    'total_3star': total_3, 'total_4star': total_4,
                    'total_5star': total_5,
                    'detected_heroes': total_detected, 'avg_confidence': ''
                })
                writer.writerow({
                    'filename': 'RATE(%)',
                    'hero1_stars': '', 'hero2_stars': '', 'hero3_stars': '',
                    'hero4_stars': '', 'hero5_stars': '',
                    'total_3star': rate_3, 'total_4star': rate_4,
                    'total_5star': rate_5,
                    'detected_heroes': '', 'avg_confidence': ''
                })

            action = "Appended to" if append and file_exists else "Results saved to"
            print(f"\n{action}: {output_path}")
            return True

        except Exception as e:
            print(f"Error saving CSV results: {e}")
            return False

    def print_summary(self, results: List[AnalysisResult]):
        """Print summary of analysis results."""
        print(f"\n{'='*60}")
        print("ANALYSIS SUMMARY")
        print(f"{'='*60}")

        total = len(results)
        successful = sum(1 for r in results if r.success)
        failed = total - successful

        print(f"Total images: {total}")
        print(f"Successful: {successful}")
        print(f"Failed: {failed}")

        if successful > 0:
            # Aggregate statistics
            all_stats = [r.statistics for r in results if r.success]

            total_heroes = sum(s['total_heroes'] for s in all_stats)
            detected_heroes = sum(s['detected'] for s in all_stats)
            five_star = sum(s['five_star'] for s in all_stats)
            four_star = sum(s['four_star'] for s in all_stats)
            three_star = sum(s['three_star'] for s in all_stats)

            print(f"\n{'-'*60}")
            print("AGGREGATE STATISTICS")
            print(f"{'-'*60}")
            print(f"Total heroes detected: {detected_heroes}")

            if detected_heroes > 0:
                print(f"\nStar Distribution:")
                print(f"  5 star: {five_star:3d} ({five_star/detected_heroes:6.2%})")
                print(f"  4 star: {four_star:3d} ({four_star/detected_heroes:6.2%})")
                print(f"  3 star: {three_star:3d} ({three_star/detected_heroes:6.2%})")

                five_star_rate = five_star / detected_heroes
                expected_rate = 0.06

                print(f"\nExpected 5 star rate: {expected_rate:.2%}")
                print(f"Actual 5 star rate: {five_star_rate:.2%}")

                diff = five_star_rate - expected_rate
                if abs(diff) > 0.001:
                    status = "lucky!" if diff > 0 else "unlucky"
                    print(f"  → {diff:+.2%} {status}")

        print(f"{'='*60}\n")
