# FEH Summoning Analyzer

Analyze Fire Emblem Heroes summoning session screenshots to calculate your 5-star pull rates!

## Features

- 🎯 **Star Detection**: Automatically detects 3★, 4★, and 5★ heroes from screenshots
- 📊 **CSV Output with Statistics**: Results saved to CSV with TOTAL and RATE(%) summary rows
- 🔍 **Screen Validation**: Template-based validation ensures only summoning result screens are analyzed
- 📱 **Multi-Device Support**: HSV + RGB color detection works across iPhone and iPad screenshots
- 📂 **Append Mode**: Accumulate results across multiple scan sessions into one CSV
- 💾 **Session Tracking**: Track your summoning rates across named sessions (JSON)
- 🎨 **Debug Visualization**: See detection boxes, validation regions, and match results

## Installation

### Prerequisites

- Python 3.10 or higher
- pip

### Setup

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install the package (optional, for easier command access):
```bash
pip install -e .
```

## Quick Start

### 1. Extract Star Templates (First Time Only)

Before you can analyze images, you need to create star rating templates from sample images:

```bash
python -m src.tools.extract_templates your_summon_screenshot.png
```

**Instructions:**
- Click and drag to select the star region below a hero
- Press **3**, **4**, or **5** to save as that star rating template
- Extract at least one template for each rating (more is better!)
- Press **r** to reset selection, **q** to quit

**Tip:** Select templates from heroes with clear, unobstructed star ratings.

### 2. Analyze Your Summoning Screenshots

Analyze a single image:
```bash
python -m src.cli analyze summon.png
```

Analyze multiple images:
```bash
python -m src.cli analyze summon1.png summon2.png summon3.png
```

With debug visualization:
```bash
python -m src.cli analyze summon.png --debug
```

Save results to a specific CSV file:
```bash
python -m src.cli analyze *.png --output my_results.csv
```

Append results to the most recent CSV:
```bash
python -m src.cli analyze *.png --append
```

## Usage Examples

### Basic Analysis

```bash
# Analyze a single screenshot in current directory
python -m src.cli analyze my_summon.png

# Analyze image from a different path (use full path)
python -m src.cli analyze "C:\Users\YourName\Pictures\FEH\summon1.png"

# Analyze multiple images from different locations
python -m src.cli analyze "C:\Path1\summon1.png" "D:\Path2\summon2.png"
```

### Using the Batch Scripts (Windows)

For easier usage, you can use the provided batch scripts.

**In PowerShell**, prefix with `.\`:
```powershell
.\analyze.bat "C:\Users\YourName\Pictures\FEH\*.png"
.\analyze.bat "C:\Users\YourName\Pictures\FEH\*.png" --append
```

**In Command Prompt**:
```bash
analyze.bat "C:\Users\YourName\Pictures\FEH\summon1.png" "C:\Users\YourName\Pictures\FEH\summon2.png"
```

Output:
```
🔍 FEH Summoning Analyzer
============================================================

Analysis Result: my_summon.png
============================================================
Validation: PASSED

Heroes:
  Hero 1: 3★ (conf: 0.89)
  Hero 2: 4★ (conf: 0.92)
  Hero 3: 5★ (conf: 0.95)
  Hero 4: 3★ (conf: 0.88)
  Hero 5: 4★ (conf: 0.91)

Statistics:
  5★: 1 (20.0%)
  4★: 2 (40.0%)
  3★: 2 (40.0%)

✓ Analysis complete!
```

### Session Tracking

Track multiple summoning sessions over time:

```bash
# Create a new session
python -m src.cli session-create "March Legendary Banner"
# Output: Created session: <session-id>

# Add images to the session
python -m src.cli session-add <session-id> summon1.png summon2.png summon3.png

# View session statistics
python -m src.cli session-stats <session-id>

# View all sessions
python -m src.cli session-stats
```

### Check Configuration

```bash
python -m src.cli info
```

This shows:
- Configuration settings
- Number of templates loaded for each star rating
- Directory paths

## Project Structure

```
feh_analyzer/
├── src/                        # Source code
│   ├── cli.py                  # Command-line interface
│   ├── analyzer.py             # Main analysis orchestrator
│   ├── detection/              # Star detection modules
│   │   ├── star_detector.py    # Main detector
│   │   ├── template_matcher.py # Template matching
│   │   └── region_detector.py  # ROI extraction
│   ├── preprocessing/          # Image preprocessing
│   │   └── image_normalizer.py
│   ├── validation/             # Screen validation
│   │   └── screen_validator.py
│   ├── statistics/             # Statistics tracking
│   │   └── tracker.py
│   ├── tools/                  # Helper tools
│   │   ├── extract_templates.py
│   │   ├── define_star_regions.py
│   │   └── define_validation_region.py
│   └── utils/                  # Utilities
│       ├── config.py
│       └── image_utils.py
├── templates/                  # Star rating templates
│   ├── 0star/                  # Unopened orb templates
│   ├── 3star/
│   ├── 4star/
│   ├── 5star/
│   └── validation/             # Screen validation templates
├── data/                       # Generated data
│   ├── results/                # CSV output files
│   ├── sessions/               # Session JSON files
│   └── debug/                  # Debug images
├── config.yaml                 # Configuration
├── requirements.txt
└── README.md
```

## Configuration

Edit `config.yaml` to customize:

```yaml
detection:
  template_matching:
    threshold: 0.6            # Confidence threshold (0.0-1.0)
    scales: [0.6, 0.8, 1.0, 1.2, 1.5]  # Template scales to try
  color_ranges:
    gold_hsv_lower: [15, 100, 100]  # HSV lower bound for gold detection
    gold_hsv_upper: [30, 255, 255]  # HSV upper bound for gold detection
  regions:
    target_resolution: [1920, 1080]  # Processing resolution

validation:
  required_checks: 3          # Minimum heuristic checks to pass
  min_resolution: [400, 700]
  template_region: [...]      # Set by define-validation command
  template_threshold: 0.7     # Template match confidence threshold
```

## How It Works

### Detection Pipeline

1. **Image Loading**: Loads screenshot using OpenCV
2. **Validation**: Checks if image is a valid summoning result screen
   - Aspect ratio, resolution, color signature, edge structure checks
   - Template-based screen validation (hard requirement when configured)
3. **Preprocessing**: Resizes to standard resolution, applies CLAHE contrast enhancement
4. **Region Extraction**: Extracts 5 hero star regions using predefined coordinates
5. **Star Detection**: Dual-method detection (color + template matching)
6. **Statistics**: Calculates rates and saves to CSV

### Star Detection

The star detector uses two independent methods, then combines results:

- **Color detection**: Matches pixel colors against known gold/silver/bronze signatures using both RGB tolerance matching and HSV color space detection for cross-device robustness
- **Template matching**: Multi-scale template matching (`TM_CCOEFF_NORMED`) at scales 0.6-1.5x against extracted star rating templates
- **Combined logic**: Template results override color results when confidence is high; color results are used otherwise

## Troubleshooting

### No templates found

**Error:** `WARNING: No star templates found!`

**Solution:** Extract templates first using:
```bash
python -m src.tools.extract_templates sample_image.png
```

### Low detection accuracy

**Possible causes:**
1. **Poor quality screenshots**: Use high-resolution, clear images
2. **Insufficient templates**: Extract more template variants
3. **Different game version**: UI changes may require new templates

**Solutions:**
- Extract templates from your own screenshots
- Lower the detection threshold in `config.yaml`
- Use the `--debug` flag to see what's being detected

### Validation failed

**Error:** `Image validation failed - may not be a summoning screen`

**Cause:** Image doesn't match expected summoning screen characteristics, or screen template didn't match.

**Solutions:**
- Make sure image is actually a summoning result screen
- Check that the full screen is visible (not cropped)
- Use `--debug` to see the validation overlay on the debug image
- If using a different device (e.g. iPad vs iPhone), capture a device-specific validation template with `define-validation`
- Use `--skip-validation` to bypass validation temporarily

### Template extraction window not showing

**Cause:** GUI issues on some systems

**Solutions:**
- Make sure you have a display available
- Try running in a native terminal (not remote/SSH)
- Check that OpenCV highgui is working: `python -c "import cv2; print(cv2.__version__)"`

## CLI Commands Reference

### analyze
```bash
python -m src.cli analyze [OPTIONS] IMAGES...

Options:
  --debug              Save debug visualization images
  -o, --output PATH    Save results to a specific CSV file
  -a, --append         Append results to existing CSV instead of creating new file
  --skip-validation    Skip summoning screen validation
  -v, --verbose        Show detailed validation info
```

**Output behavior:**
- Default: creates `data/results/results_YYYYMMDD_HHMMSS.csv` per run
- `--append`: appends to the most recent CSV in `data/results/`
- `--output FILE`: writes to the specified path
- CSV includes TOTAL and RATE(%) summary rows at the bottom

### extract-templates
```bash
python -m src.cli extract-templates IMAGE

Interactive tool to extract star rating templates.
```

### define-validation
```bash
python -m src.cli define-validation IMAGE

Interactive tool to define a screen validation region and capture its template.
Select a UI element unique to the summoning result screen.
```

### session-create
```bash
python -m src.cli session-create [NAME]

Create a new summoning session.
```

### session-add
```bash
python -m src.cli session-add SESSION_ID IMAGES...

Add analyzed images to a session.
```

### session-stats
```bash
python -m src.cli session-stats [SESSION_ID]

View session statistics. Omit SESSION_ID to list all sessions.
```

### info
```bash
python -m src.cli info

Show configuration and template status.
```

## Working with Images in Different Locations

You don't need to copy your FEH screenshots to the project folder! The analyzer can work with images anywhere on your computer.

### Method 1: Direct Full Paths (Recommended)

```bash
cd "d:\MyWorks\AI\feh_analyzer"
python -m src.cli analyze "C:\Users\YourName\Downloads\Screenshot_20260208_123456.png"
```

### Method 2: Using Batch Scripts (Easiest on Windows)

```bash
# From ANY directory, run:
"d:\MyWorks\AI\feh_analyzer\analyze.bat" "C:\Your\Image\Path\summon.png"

# Or navigate to the project folder first:
cd "d:\MyWorks\AI\feh_analyzer"
analyze.bat "C:\Anywhere\summon1.png" "D:\Elsewhere\summon2.png"
```

### Method 3: Drag and Drop (Windows)

1. Open Command Prompt or PowerShell
2. Type: `cd "d:\MyWorks\AI\feh_analyzer"`
3. Type: `python -m src.cli analyze ` (with a trailing space)
4. Drag your image file(s) into the terminal window
5. Press Enter

### Method 4: Process an Entire Folder

```bash
# Analyze all PNG images in a folder
python -m src.cli analyze "C:\Users\YourName\Pictures\FEH Screenshots\*.png"
```

### Tips

- **Use quotes** around paths with spaces: `"C:\My Files\image.png"`
- **Backslashes work** on Windows: `C:\Path\To\Image.png`
- **Forward slashes also work**: `C:/Path/To/Image.png`
- **Save results** to any location:
  ```bash
  python -m src.cli analyze "C:\Images\*.png" --output "D:\Results\my_pulls.csv"
  ```

## Tips for Best Results

1. **Template Quality**: Extract templates from high-quality, clear screenshots
2. **Multiple Templates**: Extract 2-3 templates for each star rating for better accuracy
3. **Consistent Screenshots**: Use screenshots from the same game version
4. **Full Screen**: Ensure screenshots show the complete summoning screen
5. **Debug Mode**: Use `--debug` to verify detection is working correctly

## Example Workflow

```bash
# 1. Set up star templates (one time only)
python -m src.cli extract-templates first_summon.png
# Extract 3★, 4★, and 5★ templates

# 2. Set up screen validation template (one time only)
python -m src.cli define-validation first_summon.png
# Select a unique UI element (e.g. "Hero Check" button)

# 3. Check templates are loaded
python -m src.cli info

# 4. Analyze your summons (creates timestamped CSV)
python -m src.cli analyze march_*.png

# 5. Analyze more and append to the same CSV
python -m src.cli analyze more_summons_*.png --append

# 6. (Optional) Track in a named session
python -m src.cli session-create "March Legendary Banner"
python -m src.cli session-add <session-id> march_*.png
python -m src.cli session-stats <session-id>
```

## Output Format

### Console Output
- Hero-by-hero detection results with confidence
- Aggregate statistics with star distribution
- 5★ rate comparison with expected 6%

### CSV Output (primary)
Every analysis run produces a CSV file in `data/results/`:

```csv
filename,hero1_stars,hero2_stars,hero3_stars,hero4_stars,hero5_stars,total_3star,total_4star,total_5star,detected_heroes,avg_confidence
summon1.png,4,3,5,3,4,2,2,1,5,0.891
summon2.png,3,4,3,3,4,3,2,0,5,0.875
TOTAL,,,,,,5,4,1,10,
RATE(%),,,,,,50.0,40.0,10.0,,
```

## Contributing

Contributions are welcome! Areas for improvement:

- Support for different summoning modes (4-hero sessions, etc.)
- OCR fallback for low-confidence detections
- Web interface
- Hero name recognition
- Automatic screenshot monitoring

## License

MIT License - feel free to use and modify as needed.

## Acknowledgments

Built for the Fire Emblem Heroes community to track and analyze summoning luck!

---

**Note:** This tool is for personal use and statistics tracking. It does not interact with the game in any way, only analyzes screenshots.
