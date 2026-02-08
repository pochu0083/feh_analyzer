# FEH Summoning Analyzer

Analyze Fire Emblem Heroes summoning session screenshots to calculate your 5-star pull rates!

## Features

- 🎯 **Star Detection**: Automatically detects 3★, 4★, and 5★ heroes from screenshots
- 📊 **Statistics Tracking**: Track your summoning rates across multiple sessions
- 🔍 **Screen Validation**: Ensures only valid summoning screens are analyzed
- 📱 **Multi-Resolution Support**: Works with screenshots from different phone models
- 💾 **Data Export**: Save results as JSON for further analysis
- 🎨 **Debug Visualization**: See exactly what was detected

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

Save results to JSON:
```bash
python -m src.cli analyze *.png --output results.json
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

For easier usage, you can use the provided batch scripts:

```bash
# Extract templates from any image
extract_templates.bat "C:\Users\YourName\Pictures\FEH\summon1.png"

# Analyze images from any location
analyze.bat "C:\Users\YourName\Pictures\FEH\summon1.png" "C:\Users\YourName\Pictures\FEH\summon2.png"

# Or with wildcards
analyze.bat "C:\Users\YourName\Pictures\FEH\*.png"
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
│   │   └── extract_templates.py
│   └── utils/                  # Utilities
│       ├── config.py
│       └── image_utils.py
├── templates/                  # Star rating templates
│   ├── 3star/
│   ├── 4star/
│   └── 5star/
├── data/                       # Generated data
│   ├── sessions/               # Session JSON files
│   └── debug/                  # Debug images
├── tests/                      # Test suite
├── config.yaml                 # Configuration
├── requirements.txt
└── README.md
```

## Configuration

Edit `config.yaml` to customize:

```yaml
detection:
  template_matching:
    threshold: 0.75          # Confidence threshold (0.0-1.0)
    scales: [0.8, 1.0, 1.2]  # Template scales to try

  regions:
    star_region_height_ratio: 0.18  # Star region height
    target_resolution: [1920, 1080]  # Processing resolution

validation:
  required_checks: 4  # Minimum validation checks to pass (out of 5)
  min_resolution: [720, 1280]
```

## How It Works

### Detection Pipeline

1. **Image Loading**: Loads screenshot using OpenCV
2. **Normalization**: Resizes to standard resolution while preserving aspect ratio
3. **Validation**: Checks if image is a valid summoning screen
   - Aspect ratio check
   - Color signature analysis
   - UI element detection
4. **Region Extraction**: Divides screen into 5 hero regions
5. **Star Detection**: Uses template matching to identify star ratings
6. **Statistics**: Calculates rates and aggregates results

### Template Matching

The star detector uses **multi-scale template matching** with normalized cross-correlation:

- Extracts star region from bottom of each hero portrait
- Compares against templates at multiple scales (0.8x, 1.0x, 1.2x)
- Selects best match above confidence threshold
- Falls back to "not detected" if confidence too low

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

**Cause:** Image doesn't match expected summoning screen characteristics

**Solutions:**
- Make sure image is actually a summoning result screen
- Check that the full screen is visible (not cropped)
- Try with a different screenshot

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
  --debug        Save debug visualization images
  --output, -o   Save results to JSON file
```

### extract-templates
```bash
python -m src.tools.extract_templates IMAGE

Interactive tool to extract star rating templates.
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
python -m src.cli analyze "C:\Users\YourName\Pictures\FEH Screenshots\*.png" --output results.json
```

### Tips

- **Use quotes** around paths with spaces: `"C:\My Files\image.png"`
- **Backslashes work** on Windows: `C:\Path\To\Image.png`
- **Forward slashes also work**: `C:/Path/To/Image.png`
- **Save results** to the project folder or any location you want:
  ```bash
  python -m src.cli analyze "C:\Images\*.png" --output "D:\Results\my_pulls.json"
  ```

## Tips for Best Results

1. **Template Quality**: Extract templates from high-quality, clear screenshots
2. **Multiple Templates**: Extract 2-3 templates for each star rating for better accuracy
3. **Consistent Screenshots**: Use screenshots from the same game version
4. **Full Screen**: Ensure screenshots show the complete summoning screen
5. **Debug Mode**: Use `--debug` to verify detection is working correctly

## Example Workflow

```bash
# 1. Set up templates (one time only)
python -m src.tools.extract_templates first_summon.png
# Extract 3★, 4★, and 5★ templates

# 2. Check templates are loaded
python -m src.cli info

# 3. Analyze your summons
python -m src.cli analyze march_*.png --output march_results.json

# 4. (Optional) Track in a session
python -m src.cli session-create "March Legendary Banner"
python -m src.cli session-add <session-id> march_*.png
python -m src.cli session-stats <session-id>
```

## Output Format

### Console Output
- Hero-by-hero detection results
- Aggregate statistics
- 5★ rate comparison with expected 6%

### JSON Output
```json
{
  "total_images": 3,
  "successful": 3,
  "failed": 0,
  "results": [ ... ],
  "aggregate_statistics": {
    "total_summons": 15,
    "5_star": 1,
    "4_star": 5,
    "3_star": 9,
    "5_star_rate": 0.0667,
    "4_star_rate": 0.3333,
    "3_star_rate": 0.6000
  }
}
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
