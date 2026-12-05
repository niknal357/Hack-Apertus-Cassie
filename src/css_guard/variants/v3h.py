"""v3 with the labels HEALTH / INSURANCE instead of MEDICAL / OK (same rules and examples)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("v3", Path(__file__).with_name("v3.py"))
_v3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_v3)

LABELS = ("HEALTH", "INSURANCE")
INPUT = _v3.build(*LABELS)
