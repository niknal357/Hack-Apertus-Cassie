"""CSS voicebot harness: text in, checked sentences out. Implements css_contract (see CONTRACT.md).
Apertus 70B writes the answers; code calculates, checks every sentence and builds the screen cards (see README.md).

    from css_harness import create_session
    session = create_session(config, deps)
"""

from .session import HarnessSession, create_session

CONTRACT_VERSION = "0.1.4"  # css_contract version this harness implements
__contract__ = CONTRACT_VERSION
__all__ = ["HarnessSession", "create_session", "CONTRACT_VERSION", "__contract__"]
