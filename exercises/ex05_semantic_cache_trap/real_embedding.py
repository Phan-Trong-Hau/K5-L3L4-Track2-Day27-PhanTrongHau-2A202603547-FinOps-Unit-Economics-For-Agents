"""Bài 5 (tuỳ chọn): đo semantic-cache trap với embedding thật của Gemini.

Cần biến môi trường GEMINI_API_KEY (không commit key vào repo).

    python ex05_semantic_cache_trap/real_embedding.py
"""

from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
from google import genai

from _loader import load_impl

trap = load_impl("ex05_semantic_cache_trap", "trap")
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])


@lru_cache(maxsize=None)
def get_embedding(text: str) -> np.ndarray:
    """Giống get_embedding trong semantic_cache.py (không import file đó vì nó chạy demo)."""
    response = client.models.embed_content(model="gemini-embedding-001", contents=text)
    return np.array(response.embeddings[0].values)


if __name__ == "__main__":
    pairs = trap.load_pairs()
    real = trap.score_pairs(pairs, embed_fn=get_embedding)
    tri = {(s["cached"], s["incoming"]): s["similarity"] for s in trap.score_pairs(pairs)}

    print(f"{'gemini':>6} | {'trigram':>7} | nhãn         | cặp")
    for s in sorted(real, key=lambda x: -x["similarity"]):
        tag = "cùng đáp án" if s["same_answer"] else "KHÁC đáp án"
        print(f"{s['similarity']:>6.3f} | {tri[(s['cached'], s['incoming'])]:>7.3f} | {tag:<12} | "
              f"{s['cached']}  ||  {s['incoming']}")

    for name, grp in (("near-miss", False), ("paraphrase", True)):
        sims = [s["similarity"] for s in real if s["same_answer"] is grp]
        print(f"\n{name}: min {min(sims):.3f}, mean {np.mean(sims):.3f}, max {max(sims):.3f}")

    print(f"\n{'ngưỡng':>6} | {'hits':>4} | {'false hits':>10} | {'false-hit rate':>14} | với entity guard")
    for th in (0.80, 0.85, 0.90, 0.95, 0.97):
        r = trap.evaluate_threshold(real, th)
        g = trap.evaluate_threshold(real, th, guard=trap.entity_guard)
        print(f"{th:>6.2f} | {r['hits']:>4} | {r['false_hits']:>10} | {r['false_hit_rate']:>14.0%} | "
              f"{g['hits']} hits, {g['false_hits']} false")
