"""
Legacy setup.py shim for tools that do not yet support pyproject.toml.

All project metadata is defined in pyproject.toml; this file exists only
for backwards compatibility.
"""
from setuptools import setup

if __name__ == "__main__":
    setup()
