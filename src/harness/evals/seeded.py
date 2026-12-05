"""Run the harness CLI with the completion seed used by the recorded evaluations."""

from unittest.mock import patch

from apertus_harness.cli import main
from apertus_harness.client import Client


def seeded_main(argv=None):
    original = Client.chat

    def chat_with_seed(self, messages, budget, **kwargs):
        kwargs.setdefault("seed", 7)
        return original(self, messages, budget, **kwargs)

    with patch.object(Client, "chat", chat_with_seed):
        return main(argv)


if __name__ == "__main__":
    raise SystemExit(seeded_main())
