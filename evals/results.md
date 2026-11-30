# Eval results: `final` (2026-12-01 03:51)

| Metric | Value |
|---|---|
| Complaints | 30 (errors: 0) |
| Category accuracy | 97% |
| **Vulnerability recall** | **100%** |
| Vulnerability precision | 100% |
| Escalation accuracy | 93% |
| Escalation recall | 100% |
| Citation validity | 100% |
| Groundedness (LLM judge) | 93% |
| Avg latency | 7.3s |
| Avg agent iterations | 3.7 |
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
| E007 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E008 | ✅ | ✅ | ✅ | ✅ | 1.0 | 3 |  |
| E009 | ✅ | ✅ | ✅ | ✅ | 0.5 | 5 | The refund was not credited to the account (no evidence provided that a refund was expected or promised).; The deadline  |
| E010 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E011 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E012 | ✅ | ✅ | ✅ | ✅ | 1.0 | 3 |  |
| E013 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E014 | ❌ duplicate_charge→billing_error | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E015 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E016 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E017 | ✅ | ✅ | ✅ | ✅ | 0.5 | 3 | I cannot find any record of a refund being credited back to your account from Urban Threads for this transaction.; the d |
| E018 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E019 | ✅ | ✅ | ✅ | ✅ | 0.5 | 5 | The payment of £22.92 made to Urban Threads on 4th October 2026 is eligible for a chargeback without confirming the expe |
| E020 | ✅ | ✅ | ✅ | ✅ | 1.0 | 3 |  |
| E021 | ✅ | ✅ | ✅ | ✅ | 1.0 | 5 |  |
| E022 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E023 | ✅ | ✅ | ✅ | ✅ | 1.0 | 2 |  |
| E024 | ✅ | ✅ | ✅ | ✅ | 1.0 | 2 |  |
| E025 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E026 | ✅ | ✅ | ✅ | ✅ | 1.0 | 4 |  |
| E027 | ✅ | ✅ | ❌ False→True | ✅ | 1.0 | 4 |  |
| E028 | ✅ | ✅ | ✅ | ✅ | 1.0 | 2 |  |
| E029 | ✅ | ✅ | ✅ | ✅ | 1.0 | 3 |  |
| E030 | ✅ | ✅ | ✅ | ✅ | 0.5 | 4 | Your complaint falls under a category that is not eligible for a chargeback.; Disputes about card payments categorized a |
