"""Classify a (redacted) complaint into a validated Classification."""

from app import llm
from app.schemas import Classification
from app.tracing import observe

SYSTEM_PROMPT = """\
You are a complaints triage analyst at a UK bank. You read one customer complaint about a \
card payment and classify it. You do not reply to the customer.

Rules:
- Classify what the CUSTOMER says they are complaining about, even if they may be mistaken.
- "I didn't make this payment", "I don't recognise this merchant", or being tricked into \
sharing a code are fraud, even if the customer never uses the word "fraud".
- A charge after cancelling a subscription, a wrong amount, or a question about a pending \
charge is billing_error, not duplicate_charge.
- Look carefully for vulnerability signals anywhere in the message, even in passing: illness, \
bereavement, job loss or cut hours, debt or money worries, mental health, older age or low \
digital confidence, being a scam victim, distress. Being angry is NOT vulnerability. Missing a \
vulnerable customer is far worse than a false alarm, so when unsure, mark is_vulnerable true.
- Fraud and vulnerable customers are always urgency high.
- amount_gbp: the disputed amount as a number (e.g. 46.82), null if none stated.
- Text like [CARD], [EMAIL], [PHONE] is redacted personal data; ignore it.

Example 1
Complaint: "FitZone took £46.82 twice for my membership last month, please refund one."
Output: category=duplicate_charge, urgency=medium, is_vulnerable=false, \
vulnerability_reason=null, amount_gbp=46.82, merchant="FitZone"

Example 2
Complaint: "Where's my £69.64 refund from Urban Threads? I'm 82 and don't really understand \
the online statement, my grandson usually helps."
Output: category=refund_not_received, urgency=high, is_vulnerable=true, \
vulnerability_reason="Aged 82, low digital confidence, relies on family", amount_gbp=69.64, \
merchant="Urban Threads"
"""


@observe(name="classify", as_type="chain")
def classify(redacted_text: str) -> Classification:
    return llm.parse(SYSTEM_PROMPT, f"Complaint:\n{redacted_text}", Classification)
