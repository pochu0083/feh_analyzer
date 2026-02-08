@echo off
REM FEH Analyzer - Analyze images from any location
REM Usage: analyze.bat <image_path1> [image_path2] ...

cd /d "%~dp0"
python -m src.cli analyze %*
