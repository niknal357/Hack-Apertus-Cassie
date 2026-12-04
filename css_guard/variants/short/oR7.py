import importlib.util; from pathlib import Path
_s = importlib.util.spec_from_file_location("parts", Path(__file__).with_name("parts.py")); P = importlib.util.module_from_spec(_s); _s.loader.exec_module(P)
OUTPUT = P.s_prompt(P.S_TRIM, P.S6 + [7])
