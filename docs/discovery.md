# Discovery note

## Users
- **NDR desk** (40 people, Gurugram, led by Fatima): works the failed deliveries.
- **Ops head** (Ritu): needs visibility, rescue numbers and cost per rescue.
- **COD customers**: reply in English, Hinglish, Hindi or Tamil.
- **Brands**: pay the RTO cost and object to any unapproved promise.

## Today's process
The desk calls customers from a spreadsheet. It reaches about 35%, usually after the courier has marked the shipment for return. Each RTO costs the brand ₹150-200.

## What fails (2,000 events in the pilot pack, all COD)
| Reason | Share | Agent goal |
|---|---|---|
| Customer not reachable | 38% | New slot |
| Address issue | 23% | Corrected address, landmark, serviceable pincode |
| Future delivery requested | 14% | New slot |
| Customer refused | 13% | Re-attempt, or RTO if they insist |
| COD not ready | 12% | Switch to prepaid, or new slot |

## Success metrics
| Metric | Definition | Now | Target |
|---|---|---|---|
| RTO rate (pilot brands) | RTO / shipped COD orders | 31% | below 24% in 4 weeks |
| Re-attempt success | Delivered / re-attempts scheduled | not given | above 70% |
| Time to resolve (median) | NDR to outcome written | not given | under 2 hours |
| Reach | Customers contacted / NDRs | about 35% by phone | all, within 30 minutes |
| Cost per rescue | LLM and messaging cost / rescued shipments | not given | ₹10 or less |

The RTO definition is my assumption and must be confirmed with Ritu.

## Scope
- Poll the TMS for NDRs (its webhook drops events).
- Web chat in four languages; re-attempt, address, prepaid and RTO outcomes.
- One reminder, then hand to the desk. STOP opts out.
- Ops console with timeline, takeover and metrics.

## Non-scope
- Real WhatsApp, voice calls, payment collection (the TMS sends the link).
- Refunds, discounts, free delivery.

## Rules
- Re-attempts: today to 3 days ahead (IST), never Sunday; morning, afternoon or evening.
- No phone numbers or addresses in third-party AI logs.

## Risks
| Risk | Mitigation |
|---|---|
| Double-booked re-attempt | Idempotency-Key on every write; one re-attempt per NDR in our database |
| Wrong date or address | Read back and confirm before writing |
| LLM makes a promise | Customer-facing text comes from approved templates |
| Personal data reaches the LLM | Mask before the call; test it |
| TMS down or slow | Backoff, then flag for the desk; never claim success |
| Customer never replies | One reminder, then desk queue |

## Open questions
- After an address correction, should a re-attempt also be booked?
- Are there quiet hours that override the 30-minute target?
- The opt-out endpoint is per shipment. Should we also block the phone number? (I would.)

## Scoping trade-offs
| Choice | Why | Cost |
|---|---|---|
| Rules instead of an LLM | Predictable, free, no data leaves | Unfamiliar wording goes to the desk |
| Web chat instead of WhatsApp | No business account needed in 5 days | No real delivery of messages |
| SQLite | Simple to run | Lost on restart on a free host |
| Polling only | The webhook drops events | Slower pickup; small batches due to the rate limit |

## Week 1 of a real rollout (one or two brands)
- Wrong or duplicate write-backs: target zero; check a daily sample by hand.
- Reply rate, and share resolved without the desk.
- Messages the agent did not understand: add the common ones.
- Re-attempts actually delivered (needs delivery status from the TMS).
- Opt-outs and abuse closes.
- TMS failures and time spent in "saving".
- Cost per rescue: ₹0 LLM here; measure WhatsApp fees and desk time.
