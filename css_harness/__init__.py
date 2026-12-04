"""CSS voicebot harness: text in, checked sentences out. Implements css_contract (see CONTRACT.md).

    from css_harness import create_session
    session = create_session(config, deps)
"""

from .session import HarnessSession, create_session

__contract__ = "0.1"  # css_contract version this harness implements
__all__ = ["HarnessSession", "create_session", "__contract__"]
