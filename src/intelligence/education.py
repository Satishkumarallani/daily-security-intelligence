"""Evergreen lessons, independent of vendor data and model output."""

from datetime import date

LESSONS = (
    (
        "How long would a restore actually take?",
        "Pick one business application and restore its latest backup in an isolated environment. Start the timer when the recovery request arrives. Stop when the application owner can sign in and complete a routine task.",
        "Compare the elapsed time with your recovery time objective. Which step took the longest?",
    ),
    (
        "Who still needs administrator access?",
        "Review one privileged group with its owner. For each member, identify the task that requires elevated access and when that task last happened.",
        "For occasional tasks, consider time-limited access. Test the approval process during an on-call shift.",
    ),
    (
        "Could your team spot a missing log source?",
        "A quiet dashboard can mean the log collector stopped reporting. Pick a critical system, generate a harmless test event and trace it from the host to the monitoring console.",
        "Set an alert for unexpected silence and give it a named owner.",
    ),
    (
        "What happens when a certificate expires?",
        "Choose one customer-facing service. Trace its certificate from issuance through renewal to the load balancer that serves it.",
        "After renewal, check the certificate a client actually receives. A successful renewal job can still leave an old certificate in service.",
    ),
    (
        "How would you verify an urgent payment change?",
        "Imagine a supplier emails new bank details minutes before a payment deadline. A reply to the same thread could reach someone who controls that mailbox.",
        "Use a phone number already on file to confirm the change. Practice the process with a colleague before the next urgent request.",
    ),
    (
        "Can you prove a patch reached every server?",
        "Compare your deployment report with an independent inventory of running software. Look for machines that were offline during the maintenance window and hosts waiting for a restart.",
        "Assign each exception an owner and a date for a second check.",
    ),
    (
        "Can the incident team work without corporate email?",
        "Run a short tabletop exercise. Assume the email and chat services share an identity provider that is unavailable.",
        "Ask each participant how they would reach the incident lead and verify who joined the backup channel. Record any missing contacts in an approved offline directory.",
    ),
    (
        "Where does a departing employee still have access?",
        "Walk through a recent offboarding with the application owners. Check active sessions, personal access tokens and local accounts in tools outside single sign-on.",
        "Use the findings to add a verification step to the offboarding checklist.",
    ),
    (
        "Who owns the cloud resources in a test environment?",
        "Choose a development account and list resources without an owner or expiration date. Check dependencies with the team before scheduling cleanup.",
        "Add owner and expiry fields to the provisioning template so the next review starts with better evidence.",
    ),
    (
        "Can users report suspicious email in one step?",
        "Send a clearly labeled training message to a small volunteer group. Ask them to use the reporting button on both mobile and desktop.",
        "Follow the report to the security queue. How quickly does the sender receive confirmation?",
    ),
    (
        "What would happen if a service credential changed today?",
        "Pick a nonproduction service account. Map the jobs, applications and scheduled tasks that use it before testing a rotation.",
        "Check the next scheduled job as well as the running application. Infrequent jobs can hide a missed dependency for days.",
    ),
    (
        "How much data could a restore lose?",
        "In an isolated recovery test, compare the timestamp of the last recovered transaction with the simulated outage time. That gap is the potential data loss measured in time.",
        "Ask the business owner whether the gap meets the recovery point objective and how missing transactions would be reconciled.",
    ),
    (
        "Does a shared file still need a public link?",
        "Review the sharing settings on a completed project. Identify links that allow anyone with the URL to read the files and confirm the intended audience with the owner.",
        "Where practical, use named recipients and an expiration date for the next external review.",
    ),
    (
        "Which security alert deserves a rehearsal?",
        "Choose a frequent alert and ask a teammate to investigate a sanitized example using only the runbook. Note where they need extra permissions or context.",
        "Add the first missing query, contact or decision rule to the runbook while the exercise is fresh.",
    ),
)


def educational_post(day: date) -> str:
    question, exercise, takeaway = LESSONS[day.toordinal() % len(LESSONS)]
    return f"Cybersecurity practice\n\n{question}\n\n{exercise}\n\n{takeaway}\n\n#Cybersecurity #ITOperations"
