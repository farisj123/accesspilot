# AccessPilot — Joiner, Mover, Leaver Automation

<p><img src="static/logo.svg" alt="AccessPilot logo" width="96" height="96"></p>

© 2026 Faris Ali Javed. All rights reserved.

AccessPilot helps companies give the right IT access on day one and remove it on the last day.

## Problem
Manual onboarding is slow and risky: new starters wait for accounts, movers keep old access, and leavers sometimes keep access they should no longer have.

## Solution
- **Joiner:** AI recommends least-privilege Active Directory / Microsoft 365 groups by department and role, with MFA and laptop checklist.
- **Mover:** removes old-department access before adding new access.
- **Leaver:** disable account first, revoke sessions, remove groups, recover assets, archive mailbox per policy.
- **AI risk scoring:** privileged access (Domain/Global Admin, payroll, finance approver) raises risk and requires IT Security approval.
- **Approvals:** line manager, HR and IT Security where risk requires it. Only IT admin/agent can approve/complete.
- **Audit trail:** every request and decision logged. Real statistics, in-app notifications, Brevo email updates to registered users.

## Tech
Python standard library only, SQLite, PBKDF2 password hashing, 30-day sessions, responsive mobile/desktop UI. Free Render instance: SQLite resets on redeploy (honest limit); production would use managed Postgres + real AD/Microsoft Graph integration.

## Demo
Manager: demo@accesspilot.app / DemoUser2026! · IT Admin: admin@accesspilot.app / DemoAdmin2026!

Live: https://accesspilot.onrender.com (after deploy verification)
GitHub: https://github.com/farisj123/accesspilot
