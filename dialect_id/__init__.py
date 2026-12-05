"""Swiss German dialect identification from the caller's voice (optional; the pipeline uses it with DIALECT_ID=1).

    from dialect_id import load
    did = load()                      # head from the manifest, phoneme recogniser from the Hugging Face cache
    call = did.call()                 # one per phone call
    d = call.add(did.score(wav16k).logprobs)   # after each final turn that speech-to-text heard as German
    d.dialect, d.switch, d.confidence          # "be", "auto", 0.84  or  None (keep the profile / setting)

    did = RemoteDialectID("http://100.x.y.z:8093")   # the same, scored by `python -m dialect_id serve` elsewhere

See README.md in this folder for the policy, the numbers and the licence of the training data.
"""
from .model import Classifier, DialectID, PhonemeNgramClassifier, TurnScore, load
from .policy import CODES, NO_DECISION, CallDialect, Decision, Policy
from .remote import RemoteDialectID

__all__ = ["CODES", "NO_DECISION", "CallDialect", "Classifier", "Decision", "DialectID", "PhonemeNgramClassifier",
           "Policy", "RemoteDialectID", "TurnScore", "load"]
