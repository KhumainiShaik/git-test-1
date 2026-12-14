"""Shared pytest setup."""
import os

if os.environ.get("SMTS_CONDITIONS"):
    from testing_support.conditions import install
    install()
