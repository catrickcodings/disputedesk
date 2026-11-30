# Eval history (one row per run)

| when | tag | category acc | vuln recall | escalation acc | citation valid | grounded | latency | $/complaint |
|---|---|---|---|---|---|---|---|---|
| 2026-12-01 02:42 | baseline | 97% | 100% | 93% | 97% | 90% | 10.3s | $0.0014 |
| 2026-12-01 02:46 | citation-prompt | 93% | 100% | 87% | 90% | 89% | 7.6s | $0.0012 |

> **citation-prompt → reverted.** Added a stricter citation rule with an example id to the agent prompt. Citation validity fell 97% → 90%. Hypothesis: the example id in the prompt was imitated instead of copying tool output. Also noticed run-to-run noise at temperature 0 (E029 category flipped with no classifier change), so ±1 case (≈3%) differences are within noise on 30 cases.
| 2026-12-01 02:50 | baseline-rerun | 97% | 100% | 93% | 97% | 90% | 8.0s | $0.0013 |
| 2026-12-01 03:51 | final | 97% | 100% | 93% | 100% | 93% | 7.3s | $0.0013 |
