"""Command-line interface for FEH Analyzer."""

import click
from pathlib import Path
import sys
import glob
from datetime import datetime

from .analyzer import FEHAnalyzer
from .utils.config import get_config
from .statistics.tracker import SessionTracker, format_statistics


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """
    FEH Analyzer - Analyze Fire Emblem Heroes summoning screenshots.

    Extract star ratings from summoning images and track your pull rates.
    """
    pass


@cli.command()
@click.argument('images', nargs=-1, type=str, required=True)
@click.option('--debug', is_flag=True, help='Save debug visualizations')
@click.option('--output', '-o', type=click.Path(), help='Save results to a specific CSV file')
@click.option('--append', '-a', is_flag=True, help='Append results to existing CSV instead of creating new file')
@click.option('--skip-validation', is_flag=True, help='Skip screen validation (analyze anyway)')
@click.option('--verbose', '-v', is_flag=True, help='Show detailed validation info')
def analyze(images, debug, output, append, skip_validation, verbose):
    """
    Analyze one or more summoning screenshots.

    IMAGES: Path(s) to image file(s) to analyze (supports wildcards)

    Results are saved to CSV files. By default each run creates a new
    timestamped file in data/results/. Use --append to accumulate results
    across multiple runs.

    Examples:
        feh-analyzer analyze summon.png
        feh-analyzer analyze *.png --output my_results.csv
        feh-analyzer analyze *.png --append
        feh-analyzer analyze *.png --output my_results.csv --append
    """
    click.echo(f"\n🔍 FEH Summoning Analyzer")
    click.echo(f"{'='*60}\n")

    # Expand wildcards and validate paths
    image_paths = []
    for pattern in images:
        # Handle wildcards
        if '*' in pattern or '?' in pattern:
            matched_files = glob.glob(pattern)
            if not matched_files:
                click.echo(f"Warning: No files match pattern: {pattern}", err=True)
            else:
                image_paths.extend(matched_files)
        else:
            # Regular file path
            if not Path(pattern).exists():
                click.echo(f"Error: File not found: {pattern}", err=True)
                sys.exit(1)
            image_paths.append(pattern)

    # Check if any valid images found
    if not image_paths:
        click.echo("Error: No valid image files found.", err=True)
        sys.exit(1)

    click.echo(f"Found {len(image_paths)} image(s) to analyze\n")

    # Initialize analyzer
    analyzer = FEHAnalyzer()

    # Analyze
    if len(image_paths) == 1:
        result = analyzer.analyze_image(image_paths[0], save_debug=debug, skip_validation=skip_validation, verbose=verbose)

        if result.success:
            click.echo(result)
            click.echo(f"\n✓ Analysis complete!")
        else:
            click.echo(f"✗ Analysis failed: {result.error_message}", err=True)
            if verbose and result.validation_result:
                click.echo(f"\n{result.validation_result}")
            sys.exit(1)

        results = [result]
    else:
        results = analyzer.analyze_batch(image_paths, save_debug=debug, skip_validation=skip_validation, verbose=verbose)
        analyzer.print_summary(results)

    # Determine output CSV path
    results_dir = Path('data/results')
    if output:
        csv_path = output
    elif append:
        # Find the most recent CSV in data/results/ to append to
        existing = sorted(results_dir.glob('results_*.csv'), key=lambda p: p.stat().st_mtime, reverse=True) if results_dir.exists() else []
        if existing:
            csv_path = str(existing[0])
        else:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            csv_path = str(results_dir / f'results_{timestamp}.csv')
    else:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        csv_path = str(results_dir / f'results_{timestamp}.csv')

    # Save results to CSV
    analyzer.save_results_csv(results, csv_path, append=append)


@cli.command()
@click.argument('image', type=str)
def extract_templates(image):
    """
    Extract star rating templates from a sample image.

    IMAGE: Path to a FEH summoning screenshot with clear star ratings

    This interactive tool lets you select star regions to create templates
    for detection. You should extract templates for 3, 4, and 5 star ratings.

    Instructions:
        1. Click and drag to select a star region
        2. Press '3', '4', or '5' to save as that star rating
        3. Press 'r' to reset selection
        4. Press 'q' to quit
    """
    from .tools.extract_templates import TemplateExtractor

    click.echo(f"\n🎯 Template Extraction Tool")
    click.echo(f"{'='*60}\n")

    # Validate image exists
    if not Path(image).exists():
        click.echo(f"Error: Image file not found: {image}", err=True)
        sys.exit(1)

    extractor = TemplateExtractor()
    extractor.extract_from_image(image)

    click.echo("\n✓ Template extraction complete!")


@cli.command()
@click.argument('image', type=str)
def define_validation(image):
    """
    Define a validation region to identify summoning result screens.

    IMAGE: Path to a known-good summoning result screenshot

    Opens an interactive window to select a UI element unique to the
    result screen (e.g. 'Hero Check' button). The selected region is
    saved as a template for validating future screenshots.
    """
    from .tools.define_validation_region import ValidationRegionDefiner

    if not Path(image).exists():
        click.echo(f"Error: Image file not found: {image}", err=True)
        sys.exit(1)

    definer = ValidationRegionDefiner()
    definer.define_from_image(image)


@cli.command()
@click.argument('name', required=False)
def session_create(name):
    """
    Create a new summoning session for tracking multiple summons.

    NAME: Optional name for the session
    """
    tracker = SessionTracker()

    session_id = tracker.create_session(name)

    click.echo(f"\n✓ Created session: {session_id}")
    if name:
        click.echo(f"  Name: {name}")

    click.echo(f"\nUse this session ID to add images:")
    click.echo(f"  feh-analyzer session-add {session_id} image1.png image2.png")


@cli.command()
@click.argument('session_id')
@click.argument('images', nargs=-1, type=str, required=True)
def session_add(session_id, images):
    """
    Add analysis results to an existing session.

    SESSION_ID: The session ID to add to
    IMAGES: Image file(s) to analyze and add (supports wildcards)
    """
    tracker = SessionTracker()

    # Verify session exists
    session = tracker.get_session(session_id)
    if session is None:
        click.echo(f"✗ Session not found: {session_id}", err=True)
        sys.exit(1)

    # Expand wildcards
    image_paths = []
    for pattern in images:
        if '*' in pattern or '?' in pattern:
            matched = glob.glob(pattern)
            if matched:
                image_paths.extend(matched)
        else:
            if Path(pattern).exists():
                image_paths.append(pattern)
            else:
                click.echo(f"Warning: File not found: {pattern}")

    if not image_paths:
        click.echo("Error: No valid image files found.", err=True)
        sys.exit(1)

    # Analyze images
    analyzer = FEHAnalyzer()

    for image_path in image_paths:
        click.echo(f"\nAnalyzing: {image_path}")

        result = analyzer.analyze_image(image_path)

        if result.success:
            # Add to session
            width, height = get_image_dimensions(result)
            resolution = f"{width}x{height}"

            tracker.add_image_results(
                session_id,
                result.filename,
                [r.to_dict() for r in result.detection_results],
                resolution,
                result.validation_result.is_valid
            )

            click.echo(f"  ✓ Added to session")
        else:
            click.echo(f"  ✗ Failed: {result.error_message}")

    # Show updated statistics
    session = tracker.get_session(session_id)
    click.echo(f"\n{format_statistics(session['statistics'])}")


@cli.command()
@click.argument('session_id', required=False)
def session_stats(session_id):
    """
    View statistics for a session or all sessions.

    SESSION_ID: Session ID to view (optional - shows all if not provided)
    """
    tracker = SessionTracker()

    if session_id:
        # Show specific session
        session = tracker.get_session(session_id)

        if session is None:
            click.echo(f"✗ Session not found: {session_id}", err=True)
            sys.exit(1)

        click.echo(f"\nSession: {session['name']}")
        click.echo(f"ID: {session['session_id']}")
        click.echo(f"Created: {session['created_at']}")
        click.echo(f"Images: {len(session['images'])}\n")

        click.echo(format_statistics(session['statistics']))

    else:
        # List all sessions
        sessions = tracker.list_sessions()

        if not sessions:
            click.echo("No sessions found.")
            return

        click.echo(f"\n📊 All Sessions")
        click.echo(f"{'='*60}\n")

        for session in sessions:
            click.echo(f"ID: {session['session_id']}")
            click.echo(f"Name: {session['name']}")
            click.echo(f"Created: {session['created_at']}")
            click.echo(f"Total Summons: {session['total_summons']}")
            click.echo(f"5★ Heroes: {session['five_star_count']}")
            click.echo()


@cli.command()
def info():
    """Show configuration and status information."""
    config = get_config()

    click.echo(f"\n📋 FEH Analyzer Information")
    click.echo(f"{'='*60}\n")

    # Configuration
    click.echo(f"Configuration:")
    click.echo(f"  Detection threshold: {config.get('detection.template_matching.threshold')}")
    click.echo(f"  Target resolution: {config.get('detection.regions.target_resolution')}")

    # Templates
    from .detection.template_matcher import TemplateMatcher
    matcher = TemplateMatcher()
    template_counts = matcher.get_template_count()

    click.echo(f"\nTemplates:")
    for rating, count in sorted(template_counts.items()):
        status = "✓" if count > 0 else "✗"
        click.echo(f"  {status} {rating}★: {count} template(s)")

    if not matcher.has_templates():
        click.echo(f"\n⚠️  No templates found!")
        click.echo(f"   Run: feh-analyzer extract-templates <image.png>")

    # Paths
    template_dir = Path(config.get('templates.base_dir', 'templates'))
    data_dir = Path(config.get('output.data_dir', 'data'))

    click.echo(f"\nDirectories:")
    click.echo(f"  Templates: {template_dir.absolute()}")
    click.echo(f"  Data: {data_dir.absolute()}")

    click.echo()


def get_image_dimensions(result):
    """Helper to get image dimensions from result (placeholder)."""
    # This is a simplified version - in real implementation would extract from image
    return 1920, 1080


if __name__ == '__main__':
    cli()
