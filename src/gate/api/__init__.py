"""ATABA Public Demo API Package."""
from gate.api.app import app, create_app
from gate.api.service import DemoService

__all__ = ["app", "create_app", "DemoService"]
