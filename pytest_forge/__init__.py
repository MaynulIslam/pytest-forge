"""
pytest-forge: Production-grade test automation framework
"""
__version__ = "1.0.0"
__author__ = "pytest-forge contributors"

from pytest_forge.core.runner import ForgeRunner
from pytest_forge.core.config import ForgeConfig

__all__ = ["ForgeRunner", "ForgeConfig"]
