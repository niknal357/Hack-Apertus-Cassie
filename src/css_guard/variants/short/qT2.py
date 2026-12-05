import importlib.util; from pathlib import Path
_s = importlib.util.spec_from_file_location("parts", Path(__file__).with_name("parts.py")); P = importlib.util.module_from_spec(_s); _s.loader.exec_module(P)
LABELS = ("HEALTH", "INSURANCE")
INPUT = P.q_prompt(P.Q_TIGHT.replace("safe or worth it", "safe, effective, better or worth it"))
