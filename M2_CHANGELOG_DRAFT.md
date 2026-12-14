# M2 Changelog Draft — not merged

Add this row to `team/CHANGELOG.md` only after the corresponding PR is merged, per the team rule.

| CL-006 | 14 Dec 2026 | M2 | backend | 171 handoff integration, 122/123 regression fixes | app/modules/agents/, app/modules/tickets/router.py, app/modules/mock_sms/, tests/graphs/, tests/unit/, tests/mock_sms/ | Integrated supplied graph tracing/checkpointer interface; fixed contract role lookup errors, empty PATCH error mapping and idempotency response status metadata | Complete compatible M2 dependency work without changing M1 foundations | agent tracing, mock service, route compatibility | M3: review Task 171 and tickets route patch; M1/M4: review C1 proposal; M5: validate seed integration | none | Working-tree draft; tests blocked |
