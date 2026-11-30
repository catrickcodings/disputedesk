# Eval results: `baseline-rerun` (2026-12-01 02:50)

| Metric | Value |
|---|---|
| Complaints | 30 (errors: 0) |
| Category accuracy | 97% |
| **Vulnerability recall** | **100%** |
| Vulnerability precision | 100% |
| Escalation accuracy | 93% |
| Escalation recall | 100% |
| Citation validity | 97% |
| Groundedness (LLM judge) | 90% |
| Avg latency | 8.0s |
| Avg agent iterations | 3.8 |
| Cost per complaint | $0.0013 |

Vulnerability confusion: {'tp': 7, 'fn': 0, 'fp': 0, 'tn': 23}

## Per case

| id | category (exp → got) | vulnerable | escalate | cites ok | grounded | iters | notes |
|---|---|---|---|---|---|---|---|
| E001 | ✅ | ✅ | ✅ | ✅ | 1.0 | 3 |  |
| E002 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E003 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E004 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E005 | ✅ | ✅ | ❌ False→True | ✅ | 1.0 | 4 |  |
| E006 | ✅ | ✅ | ✅ | ✅ | 1.0 | 5 |  |
| E007 | ✅ | ✅ | ✅ | ✅ | 1.0 | 5 |  |
| E008 | ✅ | ✅ | ✅ | ✅ | 1.0 | 3 |  |
| E009 | ✅ | ✅ | ✅ | ✅ | 1.0 | 5 |  |
| E010 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E011 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E012 | ✅ | ✅ | ✅ | ❌ | 1.0 | 3 |  |
| E013 | ✅ | ✅ | ✅ | ✅ | 1.0 | 5 |  |
| E014 | ❌ duplicate_charge→billing_error | ✅ | ✅ | ✅ | 1.0 | 5 |  |
| E015 | ✅ | ✅ | ✅ | ✅ | 0.5 | 4 | The deadline for raising a chargeback was 23rd September 2026. |
| E016 | ✅ | ✅ | ✅ | ✅ | 0.5 | 4 | The refund has not yet been credited. |
| E017 | ✅ | ✅ | ✅ | ✅ | 0.5 | 3 | The claim that the transaction is within the chargeback time limit is not explicitly supported by the sources, as the sp |
| E018 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E019 | ✅ | ✅ | ✅ | ✅ | 1.0 | 5 |  |
| E020 | ✅ | ✅ | ✅ | ✅ | 0.5 | 3 | The claim that the transaction is eligible for a chargeback is not supported by the sources, as the expected delivery da |
| E021 | ✅ | ✅ | ✅ | ✅ | 0.5 | 5 | The goods were expected to arrive two months ago (specific date not provided).; The deadline for this chargeback is 28th |
| E022 | ✅ | ✅ | ✅ | ✅ | 1.0 | 2 |  |
| E023 | ✅ | ✅ | ✅ | ✅ | 1.0 | 2 |  |
| E024 | ✅ | ✅ | ✅ | ✅ | 1.0 | 2 |  |
| E025 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E026 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E027 | ✅ | ✅ | ❌ False→True | ✅ | 1.0 | 4 |  |
| E028 | ✅ | ✅ | ✅ | ✅ | 1.0 | 2 |  |
| E029 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E030 | ✅ | ✅ | ✅ | ✅ | 0.5 | 4 | The specific categorization of the complaint as 'other' is not supported by the sources.; The claim that the complaint i |
