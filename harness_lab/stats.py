"""Small statistics for pass rates and paired comparisons (same style as harness/apertus_harness/evals.py)."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from statistics import median


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def newcombe_paired(a: int, b: int, c: int, d: int, z: float = 1.96) -> tuple[float, float]:
    """Newcombe (1998, method 10) interval for a paired difference p_y - p_x.
    a = both pass, b = only y passes, c = only x passes, d = both fail."""
    n = a + b + c + d
    if n == 0:
        return (0.0, 0.0)
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n, z)
    l2, u2 = wilson(a + c, n, z)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    phi = (a * d - b * c) / math.sqrt(den) if den else 0.0
    dlt = math.sqrt(max((p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2, 0))
    eps = math.sqrt(max((u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2, 0))
    diff = p1 - p2
    return (max(-1.0, diff - dlt), min(1.0, diff + eps))


def cluster_bootstrap_delta(pairs: list[tuple[str, bool, bool]], iters: int = 2000, seed: int = 0) -> tuple[float, float]:
    """95% CI of pass(y) - pass(x), resampling whole families (variants of one case move together)."""
    fam: dict[str, list[tuple[bool, bool]]] = defaultdict(list)
    for f, x, y in pairs:
        fam[f].append((x, y))
    keys = list(fam)
    if not keys:
        return (0.0, 0.0)
    rng = random.Random(seed)
    deltas = []
    for _ in range(iters):
        s = n = 0
        for _k in keys:
            for x, y in fam[rng.choice(keys)]:
                s += int(y) - int(x)
                n += 1
        deltas.append(s / n if n else 0.0)
    deltas.sort()
    return (deltas[int(0.025 * iters)], deltas[int(0.975 * iters) - 1])


def pct(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    xs = sorted(xs)
    i = min(len(xs) - 1, max(0, int(round(q * (len(xs) - 1)))))
    return xs[i]


def latency_summary(xs: list[float]) -> dict:
    return {"n": len(xs), "p50": median(xs) if xs else None, "p90": pct(xs, 0.9), "max": max(xs) if xs else None}
