
import importlib.util
from pathlib import Path
import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILE = PROJECT_ROOT / 'main.py'

spec = importlib.util.spec_from_file_location(
    "target_module",
    SOURCE_FILE
)

target = importlib.util.module_from_spec(spec)
spec.loader.exec_module(target)



def test_module_import():
    assert target is not None


