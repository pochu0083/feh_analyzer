# Templates Directory

This directory contains image templates used for star rating detection and screen validation.

## Structure

```
templates/
├── 0star/      # Unopened orb templates (one per hero position)
├── 3star/      # 3-star (bronze) templates
├── 4star/      # 4-star (silver) templates
├── 5star/      # 5-star (gold) templates
├── validation/ # Screen validation templates
└── old/        # Previous template versions (not used in detection)
```

## Star Rating Templates

Each star rating folder contains template images extracted from the dark info box region below each hero. These are used by the template matching engine (`TM_CCOEFF_NORMED`) at multiple scales to identify star ratings.

**Naming convention:** `<color>_template_hero<N>.png` (e.g. `gold_template_hero1.png`)

### Creating Templates

Use the extraction tool to create templates from a summoning result screenshot:

```bash
python -m src.cli extract-templates <image_path>
```

Instructions:
1. Click and drag to select a star region below a hero
2. Press **0**, **3**, **4**, or **5** to save as that star rating
3. Press **r** to reset selection, **q** to quit

**Tips:**
- Extract at least one template per star rating (more improves accuracy)
- Select the entire dark rectangle box, not just the star icons
- Use clear, unobstructed star regions for best results

## Validation Templates

The `validation/` folder contains templates of UI elements unique to the summoning result screen (e.g. the "Hero Check" button). These are used to verify that an input image is actually a summoning result screen before running detection.

### Creating Validation Templates

```bash
python -m src.cli define-validation <image_path>
```

This opens an interactive window where you select a UI element. The template image is saved to `validation/screen_template.png` and the region coordinates are written to `config.yaml`.

**Note:** If you use multiple devices with different aspect ratios (e.g. iPhone and iPad), you may need separate validation templates for each. All `.png` files in `validation/` are checked during validation.
