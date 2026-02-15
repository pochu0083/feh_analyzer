# FEH Analyzer - Specification

## Purpose

FEH Analyzer is a Python application that analyzes Fire Emblem Heroes (FEH) summoning screenshots to automatically detect hero star ratings (3, 4, 5) and calculate summoning statistics. It uses a dual-method detection approach combining color-based analysis with template matching for reliable star rating identification.

The tool is designed for players who want to track their summoning results over time, calculate pull rates, and compare against expected rates.

---

## Project Structure

```
feh_analyzer/
├── config.yaml                     # Detection, validation, and output settings
├── analyze.bat                     # Windows entry point for analysis
├── extract_templates.bat           # Windows entry point for template extraction
├── setup.py                        # Package setup
├── requirements.txt                # Dependencies
├── data/
│   ├── results/                    # CSV output files
│   ├── sessions/                   # Session tracking JSON files
│   └── debug/                      # Debug visualization images
├── templates/
│   ├── 0star/                      # Unopened orb templates
│   ├── 3star/                      # 3-star templates
│   ├── 4star/                      # 4-star templates
│   ├── 5star/                      # 5-star templates
│   └── validation/                 # Screen validation templates (*.png)
└── src/
    ├── cli.py                      # CLI commands (Click)
    ├── analyzer.py                 # Main analysis orchestrator
    ├── detection/
    │   ├── star_detector.py        # Detection coordinator
    │   ├── template_matcher.py     # Template matching engine
    │   ├── region_detector.py      # Hero/star region extraction
    │   └── star_counter.py         # Blob-based detection (alternative)
    ├── preprocessing/
    │   └── image_normalizer.py     # Image resizing and enhancement
    ├── validation/
    │   └── screen_validator.py     # Summoning screen validation
    ├── statistics/
    │   └── tracker.py              # Session tracking and statistics
    ├── utils/
    │   ├── config.py               # YAML configuration loader
    │   └── image_utils.py          # Image I/O and processing helpers
    └── tools/
        ├── extract_templates.py    # Interactive template extraction GUI
        ├── batch_extract_templates.py
        ├── auto_extract_templates.py
        ├── define_regions.py       # Hero region definition GUI
        ├── define_star_regions.py  # Star region definition GUI
        └── define_validation_region.py  # Validation region/template definition GUI
```

---

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| opencv-python | >= 4.8.0 | Image processing, template matching |
| numpy | >= 1.24.0 | Array operations |
| Pillow | >= 10.0.0 | Image loading fallback |
| click | >= 8.1.0 | CLI framework |
| PyYAML | >= 6.0 | Configuration parsing |

---

## CLI Commands

Entry point: `python -m src.cli` or via `analyze.bat` / `extract_templates.bat`.

### `analyze`

Analyze one or more summoning screenshots.

```
analyze <IMAGES...> [OPTIONS]

Arguments:
  IMAGES              Image path(s), supports wildcards (*.png)

Options:
  --debug             Save debug visualizations to data/debug/
  -o, --output PATH   Save results to a specific CSV file
  -a, --append        Append results to existing CSV instead of creating new file
  --skip-validation   Skip summoning screen validation
  -v, --verbose       Show detailed validation information
```

**Output behavior:**
- Default: creates `data/results/results_YYYYMMDD_HHMMSS.csv` (unique per run)
- `--append` without `--output`: appends to the most recent `results_*.csv` in `data/results/` (creates new timestamped file if none exist)
- `--output FILE`: writes to the specified path
- `--output FILE --append`: appends to the specified path

**CSV format:** One row per image with TOTAL and RATE(%) summary rows at the bottom. When appending, existing data rows are preserved, old summary rows are stripped, and new summary rows are recalculated from all data.

### `extract-templates`

Interactive GUI for extracting star rating templates from a screenshot.

```
extract-templates <IMAGE>
```

Controls: click-drag to select region, press 0/3/4/5 to save as that rating, `r` to reset, `q` to quit.

### `session-create`

Create a named summoning session for tracking results over time.

```
session-create [NAME]
```

Returns a session UUID for use with `session-add`.

### `session-add`

Analyze images and add results to an existing session.

```
session-add <SESSION_ID> <IMAGES...>
```

### `session-stats`

View statistics for a specific session or list all sessions.

```
session-stats [SESSION_ID]
```

### `define-validation`

Interactive GUI to define a screen validation region and capture its template.

```
define-validation <IMAGE>
```

Select a UI element unique to the summoning result screen (e.g. "Hero Check" button). The selected region is saved as a template image to `templates/validation/` and its normalized coordinates are written to `config.yaml`.

### `info`

Show configuration settings, loaded template counts, and directory paths.

---

## Analysis Pipeline

The pipeline runs for each input image in the following order:

### 1. Load Image

`src/utils/image_utils.py` - `load_image()`

Reads the image file using OpenCV (`cv2.imread`), with a PIL fallback for formats OpenCV cannot handle. Returns the image as a BGR numpy array.

### 2. Validate Screen

`src/validation/screen_validator.py` - `SummoningScreenValidator.validate()`

Runs up to 6 checks against the original (unprocessed) image. At least 3 must pass (configurable via `validation.required_checks`).

| Check | Criteria |
|-------|----------|
| **resolution** | Minimum 400x700 pixels |
| **aspect_ratio** | Width/height ratio between 0.45 and 0.65 (portrait) |
| **color_signature** | Contains blue/purple background tones AND gold/yellow star tones |
| **hero_regions** | Vertical edge structure detected (Canny edge detection) |
| **star_regions** | Gold-colored pixels found in the middle portion (20-75% height) |
| **screen_template** | Template match against validation templates (hard requirement) |

The `screen_template` check runs when templates exist in `templates/validation/`. It is a **hard requirement** - if it fails, the image is rejected regardless of how many other checks pass. It searches a configured region first, then falls back to the full image, at scales 0.4-2.5x. Multiple templates are supported (all `.png` files in the directory).

Can be skipped with `--skip-validation`.

### 3. Preprocess

`src/preprocessing/image_normalizer.py` - `ImagePreprocessor.preprocess()`

- Resizes to target resolution (1920x1080) maintaining aspect ratio
- Applies CLAHE contrast enhancement (clip_limit=3.0, tile_size=8x8)
- Produces HSV color space version

### 4. Extract Regions

`src/detection/region_detector.py` - `RegionDetector`

Extracts 5 hero regions and their star sub-regions from the image.

**Primary method** (when `star_rectangles` are defined in config): Uses predefined normalized coordinates scaled to the image dimensions relative to the reference resolution (750x1334).

**Fallback method** (when no star_rectangles): Uses `hero_positions` (center-relative circular layout) to extract hero regions, then takes the bottom 25% of each as the star region.

### 5. Detect Stars

`src/detection/star_detector.py` - `StarDetector.detect()`

For each of the 5 hero positions, two detection methods run independently, then their results are combined.

#### 5a. Color-Based Detection

Classifies the star region by matching pixel colors against known star color signatures.

**Target colors (RGB with tolerance +/-30):**

| Rating | Color | RGB | Threshold |
|--------|-------|-----|-----------|
| 5-star | Gold | (248, 227, 129) | >= 1.5% of pixels |
| 4-star | Silver | (160, 187, 195) | Position-specific (6-29%) |
| 3-star | Bronze | (207, 132, 83) | >= 2.2% of pixels |

**HSV gold detection (cross-device robustness):** In addition to RGB matching, gold pixels are also detected using HSV color space with configurable bounds (default H:15-30, S:100-255, V:100-255). The RGB and HSV gold masks are combined with `bitwise_or`. This ensures reliable gold detection across different devices (e.g. iPad screens where RGB values differ from iPhone).

4-star silver thresholds vary by hero position to account for different background interference: `[6.22%, 29.11%, 22.68%, 23.22%, 6.10%]` for positions 1-5.

Confidence is calculated as: `0.5 + (matched_percentage / expected_percentage) * 0.5`, capped at 1.0.

#### 5b. Template Matching

`src/detection/template_matcher.py` - `TemplateMatcher.match_all_ratings()`

Matches the star region against all loaded templates at multiple scales.

- **Method:** `cv2.matchTemplate` with `TM_CCOEFF_NORMED` (normalized cross-correlation)
- **Scales:** 0.6, 0.8, 1.0, 1.2, 1.5
- **Threshold:** 0.60 minimum confidence
- Returns the best match per rating across all templates and scales.

#### 5c. Combined Decision Logic

Results from both methods are merged with the following priority:

1. Template confidence > 0.70 - use template result (overrides color)
2. Color confidence > 0.50 - use color result
3. Template confidence > 0.60 - use template result as fallback
4. Color detected at any confidence - use color result
5. Neither method detected - mark as unopened/not detected

**Safety check:** If color detection says 4-star but template strongly matches unopened (>0.70), the hero is overridden to unopened. This prevents blue orbs from being misclassified as 4-star silver.

### 6. Calculate Statistics

`StarDetector.calculate_statistics()`

Aggregates per-image: total heroes, detected count, per-star counts, star rates, and average confidence.

### 7. Save Results

Results are always saved to CSV. Debug visualizations are optionally saved when `--debug` is used.

---

## Output Formats

### CSV (primary output)

One row per analyzed image, plus two summary rows at the bottom. Columns:

```
filename, hero1_stars, hero2_stars, hero3_stars, hero4_stars, hero5_stars,
total_3star, total_4star, total_5star, detected_heroes, avg_confidence
```

Star values: 0 = not detected/unopened, 3/4/5 = detected rating.

**Summary rows** (always at the bottom):
- `TOTAL` row: sum of `total_3star`, `total_4star`, `total_5star`, and `detected_heroes` across all data rows
- `RATE(%)` row: appearance percentage of each star rating (`total_Nstar / detected_heroes * 100`)

When appending (`--append`), existing data rows are preserved, old TOTAL/RATE rows are stripped, and new summary rows are recalculated from all data.

### JSON (session tracking)

Session files stored in `data/sessions/<uuid>.json`:

```json
{
  "session_id": "uuid",
  "name": "Session Name",
  "created_at": "ISO timestamp",
  "images": [
    {
      "filename": "image.png",
      "resolution": "750x1334",
      "timestamp": "ISO timestamp",
      "validation_passed": true,
      "heroes": [
        {
          "position": 0,
          "stars": 5,
          "confidence": 0.93,
          "detected": true,
          "color_percentages": { "gold": 2.15, "silver": 0.12, "bronze": 0.05 },
          "color_detection": { "stars": 5, "confidence": 0.87 },
          "template_detection": { "stars": 5, "confidence": 0.92 }
        }
      ]
    }
  ],
  "statistics": {
    "total_summons": 50,
    "5_star": 3, "4_star": 12, "3_star": 35,
    "5_star_rate": 0.06, "4_star_rate": 0.24, "3_star_rate": 0.70
  }
}
```

### Debug Visualizations

Saved to `data/debug/debug_<filename>.png` when `--debug` is used. Shows the original image with:
- Bounding boxes and labels drawn over detected star regions. Color coding: yellow = 5-star, blue = 4-star, orange = 3-star, red = unopened.
- Validation template region box (green = valid, red = invalid, yellow = no template configured).
- Overall validation status text ("Validation: PASS" or "Validation: FAIL") at the top of the image.

Debug images are also saved for images that fail validation, so the user can see why validation was rejected.

---

## Configuration Reference

File: `config.yaml`

### detection.template_matching

| Key | Default | Description |
|-----|---------|-------------|
| threshold | 0.6 | Minimum template match confidence |
| scales | [0.6, 0.8, 1.0, 1.2, 1.5] | Scale factors to try during matching |
| method | TM_CCOEFF_NORMED | OpenCV template matching method |

### detection.color_ranges

| Key | Default | Description |
|-----|---------|-------------|
| gold_hsv_lower | [15, 100, 100] | HSV lower bound for gold detection |
| gold_hsv_upper | [30, 255, 255] | HSV upper bound for gold detection |

### detection.regions

| Key | Default | Description |
|-----|---------|-------------|
| star_region_height_ratio | 0.25 | Star region as fraction of hero region height |
| hero_region_margin | 0.02 | Margin around hero regions |
| target_resolution | [1920, 1080] | Normalization target |
| hero_positions | [...] | 5 center-relative position templates |
| star_rectangles | [...] | 5 normalized star region coordinates |
| reference_resolution | [750, 1334] | Reference for coordinate scaling |

### validation

| Key | Default | Description |
|-----|---------|-------------|
| required_checks | 3 | Minimum heuristic checks that must pass |
| min_resolution | [400, 700] | Minimum image dimensions |
| aspect_ratio_range | [0.45, 0.65] | Accepted portrait aspect ratio range |
| template_region | null | Normalized [x1, y1, x2, y2] region for template search (set by `define-validation`) |
| template_threshold | 0.7 | Minimum template match confidence for screen_template check |

### output

| Key | Default | Description |
|-----|---------|-------------|
| default_format | json | Default output format |
| confidence_threshold | 0.7 | Confidence threshold for reporting |
| data_dir | data | Base output directory |
| sessions_dir | data/sessions | Session storage directory |
| debug_dir | data/debug | Debug image directory |

### templates

| Key | Default | Description |
|-----|---------|-------------|
| base_dir | templates | Template base directory |
| subdirs.zero_star | 0star | Unopened orb template subdirectory |
| subdirs.three_star | 3star | 3-star template subdirectory |
| subdirs.four_star | 4star | 4-star template subdirectory |
| subdirs.five_star | 5star | 5-star template subdirectory |

---

## Module Reference

### src/analyzer.py

**Class `AnalysisResult`** - Encapsulates the result of analyzing a single image.

| Method | Returns | Description |
|--------|---------|-------------|
| `to_dict()` | Dict | JSON-serializable dictionary |

**Class `FEHAnalyzer`** - Main orchestrator. Initializes all pipeline components on construction.

| Method | Parameters | Returns | Description |
|--------|-----------|---------|-------------|
| `analyze_image` | image_path, save_debug=False, skip_validation=False, verbose=False | AnalysisResult | Full pipeline for one image |
| `analyze_batch` | image_paths, save_debug, skip_validation, verbose | List[AnalysisResult] | Process multiple images sequentially |
| `save_results_csv` | results, output_path, append=False | bool | Save/append results to CSV with TOTAL/RATE(%) summary |
| `save_results_json` | results, output_path | bool | Save results to JSON |
| `print_summary` | results | None | Print aggregate statistics to console |
| `_draw_validation_overlay` | vis_image, validation_result | None | Draw validation region box and status on debug image |

### src/detection/star_detector.py

**Class `HeroDetectionResult`** - Result for a single hero position.

| Attribute | Type | Description |
|-----------|------|-------------|
| position | int | Hero position (0-4) |
| stars | int | Detected rating (0/3/4/5) |
| confidence | float | Detection confidence (0.0-1.0) |
| detected | bool | Whether a star rating was detected |
| color_percentages | Dict | Gold/silver/bronze pixel percentages |
| color_detection | Dict | Color method result (stars, confidence) |
| template_detection | Dict | Template method result (stars, confidence) |

**Class `StarDetector`** - Coordinates dual-method star detection.

| Method | Parameters | Returns | Description |
|--------|-----------|---------|-------------|
| `detect` | image, num_heroes=5, debug=False | List[HeroDetectionResult] | Run full detection pipeline |
| `calculate_statistics` | results | Dict | Compute aggregate statistics |
| `visualize_detection` | image, results, show_confidence=True | np.ndarray | Draw detection overlay |

### src/detection/template_matcher.py

**Class `TemplateMatcher`** - Multi-scale template matching engine.

| Method | Parameters | Returns | Description |
|--------|-----------|---------|-------------|
| `match` | image, star_ratings=[0,3,4,5] | TemplateMatchResult or None | Best match above threshold |
| `match_all_ratings` | image | Dict[int, TemplateMatchResult] | Best match per rating (no threshold) |
| `has_templates` | | bool | Whether any templates are loaded |
| `get_template_count` | | Dict[int, int] | Template count per rating |

### src/detection/region_detector.py

**Class `RegionDetector`** - Extracts hero and star regions from screenshots.

| Method | Parameters | Returns | Description |
|--------|-----------|---------|-------------|
| `extract_hero_regions` | image, num_heroes=5 | List[Dict] | Extract hero bounding boxes and crops |
| `extract_star_region` | hero_image | Dict | Extract star sub-region from hero crop |
| `extract_all_star_regions` | image, num_heroes=5 | List[Dict] | Extract all star regions (direct or fallback) |
| `visualize_regions` | image, draw_heroes, draw_stars | np.ndarray | Debug visualization |

### src/validation/screen_validator.py

**Class `SummoningScreenValidator`** - Validates input images.

Loads all `.png` templates from `templates/validation/` on init. When templates are present, the `screen_template` check acts as a hard requirement.

| Method | Parameters | Returns | Description |
|--------|-----------|---------|-------------|
| `validate` | image | ValidationResult | Run all validation checks (up to 6) |

**Class `ValidationResult`** - Validation outcome.

| Attribute | Type | Description |
|-----------|------|-------------|
| checks | Dict[str, bool] | Individual check pass/fail |
| is_valid | bool | Overall validity |
| confidence | float | Proportion of checks passed |

### src/preprocessing/image_normalizer.py

**Class `ImagePreprocessor`** - Image normalization and enhancement.

| Method | Parameters | Returns | Description |
|--------|-----------|---------|-------------|
| `preprocess` | image, enhance=True | Dict | Normalize, enhance, and produce variants |
| `prepare_for_detection` | image | Dict | Produce original, enhanced, HSV, grayscale, edges |

### src/statistics/tracker.py

**Class `SessionTracker`** - Multi-session tracking with persistent JSON storage.

| Method | Parameters | Returns | Description |
|--------|-----------|---------|-------------|
| `create_session` | name=None | str | Create session, return UUID |
| `add_image_results` | session_id, filename, results, resolution, validation_passed | None | Add image to session |
| `get_session` | session_id | Dict or None | Load session data |
| `list_sessions` | | List[Dict] | List all sessions (newest first) |

### src/utils/config.py

**Class `Config`** - YAML configuration with dot-notation access.

| Method | Parameters | Returns | Description |
|--------|-----------|---------|-------------|
| `get` | key_path, default=None | any | Access nested value (e.g. `"detection.template_matching.threshold"`) |
| `get_all` | | Dict | Full configuration dictionary |

**Functions:** `get_config()` returns the singleton instance. `reload_config()` forces a reload.

### src/utils/image_utils.py

| Function | Parameters | Returns | Description |
|----------|-----------|---------|-------------|
| `load_image` | image_path | np.ndarray or None | Load image (OpenCV + PIL fallback) |
| `save_image` | image, output_path | bool | Save image, creating directories |
| `resize_image` | image, target_width, target_height, maintain_aspect | np.ndarray | Resize with optional aspect preservation |
| `enhance_contrast` | image, clip_limit=3.0, tile_size=8 | np.ndarray | CLAHE contrast enhancement |
| `convert_to_hsv` | image | np.ndarray | BGR to HSV conversion |
| `create_color_mask` | image_hsv, lower, upper | np.ndarray | Binary mask for HSV range |

### src/tools/extract_templates.py

**Class `TemplateExtractor`** - Interactive GUI for manual template extraction.

| Method | Parameters | Description |
|--------|-----------|-------------|
| `extract_from_image` | image_path | Opens OpenCV window for click-drag selection |

### src/tools/define_star_regions.py

**Class `StarRegionDefiner`** - Interactive GUI for defining star region coordinates.

| Method | Parameters | Description |
|--------|-----------|-------------|
| `define_from_image` | image_path | Define 5 star regions, saves normalized coordinates to config.yaml |

### src/tools/define_validation_region.py

**Class `ValidationRegionDefiner`** - Interactive GUI for defining a screen validation region.

| Method | Parameters | Description |
|--------|-----------|-------------|
| `define_from_image` | image_path | Select a UI element, saves template to `templates/validation/` and region to config.yaml |
