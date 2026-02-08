"""Configuration management for FEH Analyzer."""

import os
from pathlib import Path
from typing import Any, Dict
import yaml


class Config:
    """Configuration manager that loads and provides access to settings."""

    def __init__(self, config_path: str = None):
        """
        Initialize configuration from YAML file.

        Args:
            config_path: Path to config file. Defaults to config.yaml in project root.
        """
        if config_path is None:
            # Default to config.yaml in project root
            project_root = Path(__file__).parent.parent.parent
            config_path = project_root / "config.yaml"

        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self.load()

    def load(self):
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)

    def get(self, key_path: str, default=None) -> Any:
        """
        Get configuration value using dot notation.

        Args:
            key_path: Dot-separated path to config value (e.g., 'detection.template_matching.threshold')
            default: Default value if key not found

        Returns:
            Configuration value or default

        Examples:
            >>> config.get('detection.template_matching.threshold')
            0.75
            >>> config.get('detection.color_ranges.gold_hsv_lower')
            [15, 100, 100]
        """
        keys = key_path.split('.')
        value = self._config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default

        return value

    def get_all(self) -> Dict[str, Any]:
        """Get entire configuration dictionary."""
        return self._config.copy()

    @property
    def detection(self) -> Dict[str, Any]:
        """Get detection configuration."""
        return self._config.get('detection', {})

    @property
    def validation(self) -> Dict[str, Any]:
        """Get validation configuration."""
        return self._config.get('validation', {})

    @property
    def output(self) -> Dict[str, Any]:
        """Get output configuration."""
        return self._config.get('output', {})

    @property
    def templates(self) -> Dict[str, Any]:
        """Get templates configuration."""
        return self._config.get('templates', {})


# Global config instance
_config_instance: Config = None


def get_config(config_path: str = None) -> Config:
    """
    Get the global configuration instance.

    Args:
        config_path: Optional path to config file (only used on first call)

    Returns:
        Config instance
    """
    global _config_instance

    if _config_instance is None:
        _config_instance = Config(config_path)

    return _config_instance


def reload_config(config_path: str = None):
    """
    Reload configuration from file.

    Args:
        config_path: Optional new path to config file
    """
    global _config_instance

    if config_path:
        _config_instance = Config(config_path)
    elif _config_instance:
        _config_instance.load()
    else:
        _config_instance = Config()
