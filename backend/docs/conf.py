"""Sphinx configuration for Turnix Admin."""

from importlib.metadata import version as package_version

project = "Turnix Admin"
release = package_version("turnix-admin")
extensions = ["sphinx.ext.autodoc", "sphinx.ext.napoleon"]
autodoc_typehints = "description"
