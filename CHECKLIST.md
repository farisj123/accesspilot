# AccessPilot verification checklist
- [x] Local tests 3/3: AI risk (low joiner, high privileged, leaver disable), empty sign-in/forgot 400, already-registered 409, duplicate request 409, user approve blocked 403, admin approve+complete, stats
- [x] JS syntax OK
- [x] Live-test fixes: forgot inline confirmation, mobile nav/contrast, audit signed-out/admin privacy, completed/rejected state guard, pending=open stat and pending-first queue order
- [ ] Live retest: landing/stats, signup, already-registered, signin, forgot code delivery, joiner/mover/leaver requests, admin approve/complete, audit, notifications, mobile layout
- [x] GitHub upload verified (fixes commit 7b76fa8f4ed0cfa48ec771120c7d67c7844e5228)
- [ ] Render deploy: accesspilot.onrender.com is a different site (name taken), deploy under a Faris-specific service name
- [ ] LinkedIn post with presentation after live pass
Honest limits: simulated AD/M365 provisioning checklist (no real tenant connected); SQLite on free Render resets on redeploy.
