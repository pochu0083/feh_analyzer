@echo off
REM FEH Analyzer - Extract star templates from an image
REM Usage: extract_templates.bat <image_path>

cd /d "%~dp0"
python -m src.tools.extract_templates %1
