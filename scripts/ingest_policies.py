"""Chunk + embed all policy docs into Chroma.  Run: python scripts/ingest_policies.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.rag import build_index, search_policy

if __name__ == "__main__":
    n = build_index()
    print(f"Indexed {n} policy chunks.\n")
    for q in ["charged twice for the same thing",
              "I didn't make this payment",
              "my husband died and I can't cope with the bills"]:
        print(f"Q: {q}")
        for r in search_policy(q, k=3):
            print(f"   {r['score']:.3f}  {r['id']}")
        print()
