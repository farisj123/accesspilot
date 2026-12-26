"""AccessPilot AI engine. Copyright (c) 2026 Faris Ali Javed."""
DEPT_ACCESS={
 "it":["Active Directory: IT Support","Microsoft 365: E3","ServiceNow: Agent","VPN: IT","Intune: Helpdesk"],
 "nhs":["Active Directory: Clinical Systems","Microsoft 365: E3","EPR: Read/Write","Smartcard: Sponsored","VPN: Staff"],
 "finance":["Active Directory: Finance","Microsoft 365: E3","Finance System: Standard","VPN: Finance"],
 "hr":["Active Directory: HR","Microsoft 365: E3","HR System: Standard"],
 "sales":["Active Directory: Sales","Microsoft 365: E3","CRM: Standard","VPN: Sales"],
 "operations":["Active Directory: Operations","Microsoft 365: E3","Teams: Operations"],
}
PRIVILEGED=["domain admin","global admin","finance approver","payroll admin","database admin","security admin"]
def recommend(kind,dept,role,access_text=""):
    d=(dept or "operations").lower().strip()
    base=list(DEPT_ACCESS.get(d,DEPT_ACCESS["operations"]))
    text=f"{role} {access_text}".lower(); risk=18; reasons=["Least-privilege department template applied"]
    if any(x in text for x in PRIVILEGED): risk+=48; reasons.append("Privileged access requested — manager + security approval required")
    if "manager" in text or "lead" in text: risk+=14; reasons.append("Leadership role — approval limits checked"); base.append("Teams: Department Leads")
    if kind=="leaver": risk=max(risk,42); reasons.append("Leaver: disable first, remove groups, revoke sessions, recover assets"); base=["Disable AD account","Revoke Microsoft 365 sessions","Remove group memberships","Recover laptop/assets","Archive mailbox per policy"]
    if kind=="mover": risk+=12; reasons.append("Mover: remove old-department access before adding new access")
    if "contractor" in text or "temporary" in text: risk+=18; reasons.append("Time-limited account — expiry date required")
    level="High" if risk>=65 else "Medium" if risk>=38 else "Low"
    approvals=["Line manager"]+(["IT Security"] if risk>=55 else [])+(["HR"] if kind in ("joiner","leaver") else [])
    return {"access":base,"risk":min(risk,100),"risk_level":level,"reasons":reasons,"approvals":approvals,
            "explanation":f"{level} risk ({min(risk,100)}/100). "+"; ".join(reasons)+"."}
def tasks_for(kind,access):
    if kind=="joiner": return ["Verify identity & right-to-work record","Create Active Directory account"]+[f"Add {a}" for a in access]+["Enrol MFA","Issue laptop & welcome email"]
    if kind=="mover": return ["Confirm new role & start date","Remove old-department groups"]+[f"Add {a}" for a in access]+["Re-check MFA & licences"]
    return access+["Confirm manager sign-off","Close access record"]
