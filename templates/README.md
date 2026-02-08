# Templates Directory

This directory contains star rating templates used for detection.

## Structure

- `3star/`: Templates for 3-star hero detection
- `4star/`: Templates for 4-star hero detection
- `5star/`: Templates for 5-star hero detection

## Creating Templates

Use the template extraction tool to create templates from your sample images:

```bash
python -m src.tools.extract_templates <image_path>
```

This will interactively guide you through selecting star regions and save them to the appropriate directories.
