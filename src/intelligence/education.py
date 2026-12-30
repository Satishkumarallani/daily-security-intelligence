"""Original, illustrative healthcare IT exercises. No patient or customer data."""

from datetime import date
from typing import NamedTuple


class Lesson(NamedTuple):
    lead: str
    exercise: str
    question: str
    reference: str


# These are connections to the rule, not claims that a workflow proves compliance.
HIPAA_SECURITY_ANALYSIS = (
    "For regulated entities, the HIPAA Security Rule addresses risk analysis for electronic "
    "protected health information (45 CFR § 164.308(a)(1)(ii)(A))."
)
HIPAA_SECURITY_MANAGEMENT = (
    "For regulated entities, the HIPAA Security Rule addresses managing risks to electronic "
    "protected health information (45 CFR § 164.308(a)(1)(ii)(B))."
)


# Monday through Sunday. Each entry pairs a decision with a question a peer
# can answer without describing a real incident, their network or a patient.
TOPICS = (
    (
        "Change leadership",
        "#ITLeadership",
        (
            Lesson(
                "Two departments need the same test team tonight. One has an alternative slot tomorrow.",
                "Ask each owner to explain the effect of waiting and what would have to move. Give the shared team one confirmed order of work.",
                "Which factor would break a tie for you?",
                "NIST CSF 2.0 ID.RA-06 covers choosing, prioritizing and communicating responses to risk.",
            ),
            Lesson(
                "A temporary exception needs a way to end.",
                "Write the exit condition before the approval date. Give one person responsibility for checking it and a second person authority to escalate.",
                "What makes an exception worth renewing?",
                "NIST CSF 2.0 ID.RA-07 covers assessing and tracking changes and exceptions.",
            ),
            Lesson(
                "The change meeting ends in ten minutes. One decision is still open.",
                "Try a three-line update. Describe the risk of waiting, the risk of changing now and the decision you need by a specific time.",
                "Which line helps a leader decide fastest?",
                "NIST CSF 2.0 ID.RA-06 connects risk decisions with planning and communication.",
            ),
            Lesson(
                "An empty calendar slot can still be a busy time for a clinic.",
                "Ask the clinical lead what happens just before and after the proposed window. Include the time needed to validate the service.",
                "Who should have a say in the timing?",
                "NIST SP 800-53 Rev. 5 CM-3 covers configuration change control.",
            ),
            Lesson(
                "The person who approves a change may never use the application.",
                "Give the service owner and a frontline representative separate questions. Can we restore service? Can staff finish the task?",
                "What would you ask each person to confirm?",
                "NIST CSF 2.0 GV.RR-02 addresses the roles and authority behind cybersecurity decisions.",
            ),
            Lesson(
                "A long list of overdue changes can hide one decision that unlocks several of them.",
                "Group delays by the decision needed. A shared vendor dependency may deserve its own discussion with a deadline.",
                "How would you present that dependency to leadership?",
                "NIST CSF 2.0 GV.SC-07 addresses risk throughout a supplier relationship.",
            ),
            Lesson(
                "A pilot needs a stopping rule before the first change.",
                "Agree on one observable reason to pause, who can call the pause and how the next team will hear about it.",
                "What makes a stopping rule usable under pressure?",
                "NIST SP 800-53 Rev. 5 CM-3 covers decisions about controlled configuration changes.",
            ),
        ),
    ),
    (
        "Exposure and risk",
        "#VulnerabilityManagement",
        (
            Lesson(
                "A missing inventory record leaves a question open.",
                "Separate confirmed matches, confirmed exclusions and unknowns. Give the last group its own owner and next check.",
                "How should a dashboard show uncertainty?",
                HIPAA_SECURITY_ANALYSIS,
            ),
            Lesson(
                "A critical rating and evidence of exploitation answer different questions.",
                "Keep severity, evidence of exploitation and local exposure in separate columns. Record the source and time for each observation.",
                "Which column would you explain first to a service owner?",
                HIPAA_SECURITY_ANALYSIS,
            ),
            Lesson(
                "A device that missed the last check can disappear from a percentage.",
                "Compare the expected inventory with the reporting population. Give missing devices a separate count until someone can explain the gap.",
                "What would you put beside the headline percentage?",
                HIPAA_SECURITY_ANALYSIS,
            ),
            Lesson(
                "One software advisory can create very different decisions across departments.",
                "Compare the same version in training and in clinical use. Identify the exposure and the workflow that would be difficult to interrupt.",
                "What would change the order of work?",
                HIPAA_SECURITY_ANALYSIS,
            ),
            Lesson(
                "The age of an exception tells only part of its story.",
                "Check what changed since approval. A new use for the application or a change in access can alter the original decision.",
                "Which changes should trigger an early review?",
                HIPAA_SECURITY_MANAGEMENT,
            ),
            Lesson(
                "A risk register has room for a useful sentence about uncertainty.",
                "Describe what is known, which fact is still missing and who will check it. Give that check a deadline.",
                "How would you explain an incomplete assessment in plain language?",
                HIPAA_SECURITY_ANALYSIS,
            ),
            Lesson(
                "A fix can be available while the timing decision is still open.",
                "Distinguish vendor availability, local applicability and readiness for a change. Give each decision its own evidence.",
                "Which of those decisions needs the most coordination?",
                HIPAA_SECURITY_MANAGEMENT,
            ),
        ),
    ),
    (
        "Patch management",
        "#PatchManagement",
        (
            Lesson(
                "The maintenance window ends at 10. The only person who can validate the change leaves at 9:30.",
                "I’d plan backward from 9:30. Allow time to test the workflow and make a rollback decision, or arrange a qualified backup before starting.",
                "How do you account for reviewer availability when planning a change?",
                "ISO/IEC 27001:2022 A.8.32 covers change management.",
            ),
            Lesson(
                "Imagine a dashboard showing 98% patch compliance. What is in the other 2%?",
                "Sort the remaining items by service, age and reason for delay. One overdue dependency may deserve the first discussion.",
                "What would you want to know before accepting that result?",
                "CIS Controls v8.1 Safeguard 7.2 focuses on a documented remediation process.",
            ),
            Lesson(
                "Could a second team follow the plan if the change lead had to step away?",
                "Hand a fictional maintenance plan to a colleague. Ask them to find the validation task, the cutoff time and the next decision owner.",
                "Which detail is easiest to leave out of a maintenance plan?",
                "ISO/IEC 27001:2022 A.5.37 addresses documented operating procedures.",
            ),
            Lesson(
                "A patch report says “improved.” A reader still needs a baseline.",
                "Show the starting count, the current count and the time period. Flag any change in which devices qualified for the report.",
                "What makes two reporting periods comparable?",
                "CIS Controls v8.1 Safeguard 7.2 covers maintaining a remediation process.",
            ),
            Lesson(
                "An installation report and a follow-up check can disagree.",
                "Compare their timestamps and the versions each one measured. Keep the item open until the two observations make sense together.",
                "What evidence would you use to close the item?",
                "NIST SP 800-53 Rev. 5 SI-2 addresses remediation of software flaws.",
            ),
            Lesson(
                "A pilot made up entirely of IT staff can miss a clinical workflow.",
                "Choose a representative role and an approved test environment. Check whether a routine task still works under ordinary permissions.",
                "How would you choose a representative pilot?",
                "ISO/IEC 27001:2022 A.8.32 addresses how changes are managed.",
            ),
            Lesson(
                "A pending restart deserves its own line in a patch report.",
                "Track installation, any required restart and subsequent validation separately. Agree on the evidence needed to call the work complete.",
                "Which milestone should count toward completion?",
                "CIS Controls v8.1 Safeguard 7.7 addresses remediation of detected vulnerabilities.",
            ),
        ),
    ),
    (
        "Vendor and cloud decisions",
        "#CloudSecurity",
        (
            Lesson(
                "A vendor release date is only one date on a hospital change calendar.",
                "Separate availability from local testing and the first suitable maintenance window. Identify the decision that connects each pair.",
                "Which date is most useful to a clinical manager?",
                "ISO/IEC 27001:2022 A.5.22 covers reviewing and managing changes to supplier services.",
            ),
            Lesson(
                "A vendor says “next quarter.” The application owner needs a date.",
                "Set a date for the next update and name the contact. Keep the delivery estimate separate from that commitment.",
                "What makes an uncertain timeline useful?",
                "ISO/IEC 27001:2022 A.5.22 addresses oversight of supplier service changes.",
            ),
            Lesson(
                "A cloud service can recover before a local workflow does.",
                "Draw the handoff between the hosted service and the local application. Ask who checks that a test transaction reaches the other side.",
                "Where should the recovery clock stop?",
                "ISO/IEC 27001:2022 A.5.23 covers security when using cloud services.",
            ),
            Lesson(
                "A support contract can leave a surprisingly practical question unanswered.",
                "Map who confirms applicability, who schedules the change and who validates the result. Look for an empty space between suppliers.",
                "Which handoff deserves a clearer owner?",
                "ISO/IEC 27001:2022 A.5.19 addresses security in supplier relationships.",
            ),
            Lesson(
                "A retirement notice needs a decision date well before the support deadline.",
                "Work backward from the deadline. Include time for compatibility testing, a second attempt and a clinical review.",
                "Which milestone would you put on the leadership calendar?",
                "ISO/IEC 27001:2022 A.5.22 addresses changes to supplier services.",
            ),
            Lesson(
                "Two suppliers can each report success while the service between them still needs a check.",
                "Give the shared workflow one owner. Ask both suppliers what evidence they can provide for the same test transaction.",
                "How would you define acceptance across that boundary?",
                "ISO/IEC 27001:2022 A.5.22 covers monitoring and reviewing supplier services.",
            ),
            Lesson(
                "A cloud feature announcement creates a choice about whether to adopt it at all.",
                "Identify one measurable benefit for the people using the service and one condition that would justify delaying adoption.",
                "What would make a pilot worth the effort?",
                "ISO/IEC 27001:2022 A.5.23 addresses secure use of cloud services.",
            ),
        ),
    ),
    (
        "Clinical validation",
        "#HealthcareIT",
        (
            Lesson(
                "A new healthcare IT lead has three useful introductions to make.",
                "Meet the person who owns the service, someone who uses it and the person who can confirm recovery. Ask each what a successful change looks like.",
                "Whose perspective would you seek first?",
                "NIST CSF 2.0 GV.RR-02 covers cybersecurity responsibilities and decision authority.",
            ),
            Lesson(
                "The patch is installed. Can the clinical team finish its work?",
                "Write a handoff that names the task to verify, the role that confirms it and when the next update is due.",
                "What belongs in a good handoff?",
                "ISO/IEC 27001:2022 A.8.32 covers change management.",
            ),
            Lesson(
                "A successful sign-in is just the beginning of a workflow test.",
                "Pick an approved test record and follow it through the next step. Agree on what the next person should be able to see.",
                "How far should a validation check go?",
                "NIST CSF 2.0 ID.IM-02 connects security exercises to improvements.",
            ),
            Lesson(
                "A green status page can leave a growing queue out of view.",
                "In a rehearsal, compare the oldest waiting item with a new test item. Ask how the team would confirm the backlog had cleared.",
                "How would you report recovery while work is still waiting?",
                "ISO/IEC 27001:2022 A.5.30 covers technology readiness for business continuity.",
            ),
            Lesson(
                "The first person to notice a slow workflow may be the person using it.",
                "In a test setting, time a representative task before and after a change. Ask the user which delay would interrupt the next step.",
                "What would make a timing check meaningful?",
                "ISO/IEC 27001:2022 A.8.32 covers managing changes to information systems.",
            ),
            Lesson(
                "The last five minutes of a maintenance window are a poor time to find a missing reviewer.",
                "Confirm a primary and backup reviewer in advance. Give both the same acceptance criteria and an agreed way to report the result.",
                "What helps the backup reviewer step in confidently?",
                "NIST CSF 2.0 GV.RR-02 covers assigning and communicating security responsibilities.",
            ),
            Lesson(
                "The next shift needs to know what remains untested.",
                "Write down what passed, which task is still open and when it can be checked. Ask the incoming lead to confirm ownership.",
                "What makes a shift handoff easy to act on?",
                "ISO/IEC 27001:2022 A.5.37 covers documenting operating procedures.",
            ),
        ),
    ),
    (
        "Reading the evidence",
        "#CybersecurityResearch",
        (
            Lesson(
                "A headline about faster remediation needs a starting point.",
                "Check whether the clock starts at disclosure, detection or assignment. Compare two examples using the same starting event.",
                "Which starting point best answers a leader’s question?",
                "CIS Controls v8.1 Safeguard 7.2 addresses how teams organize remediation.",
            ),
            Lesson(
                "A promising study still needs a local question.",
                "Describe the study population, the outcome and one reason the result might differ in a hospital. Turn that limitation into a pilot question.",
                "What would you want to test locally?",
                "NIST CSF 2.0 ID.IM-01 covers learning from evaluations.",
            ),
            Lesson(
                "Could a colleague outside IT explain the main finding in one paragraph?",
                "Translate a public abstract into three sentences. Describe the problem, the finding and one limitation without adding a claim.",
                "Which term would you replace with plain language?",
                "NIST CSF 2.0 PR.AT-01 relates to general cybersecurity awareness and training.",
            ),
            Lesson(
                "An average can hide the cases that waited the longest.",
                "Compare a typical case with the oldest unresolved case. Ask whether one group or a shared dependency explains the delay.",
                "Which second measure would you show beside the average?",
                "NIST CSF 2.0 GV.OV-03 addresses reviewing cybersecurity performance.",
            ),
            Lesson(
                "A smaller backlog can mean several different things.",
                "Separate resolved findings from retired assets and changes in scope. Show how each contributed to the new total.",
                "What would make that improvement convincing?",
                "CIS Controls v8.1 Safeguard 7.7 concerns remediation of detected vulnerabilities.",
            ),
            Lesson(
                "A percentage is easier to interpret when the reader can see the counts.",
                "Compare nine of ten with nine hundred of a thousand. Discuss which unanswered questions matter before drawing conclusions.",
                "Which count would you put first in a briefing?",
                "NIST CSF 2.0 GV.OV-03 covers evaluating cybersecurity performance.",
            ),
            Lesson(
                "One successful pilot leaves a question about repeatability.",
                "List the conditions that made the pilot possible. Choose a different shift or workflow for a second controlled exercise.",
                "What would you keep constant for a fair comparison?",
                "NIST CSF 2.0 ID.IM-02 covers improvement through security tests and exercises.",
            ),
        ),
    ),
    (
        "Team development",
        "#ITLeadership",
        (
            Lesson(
                "An incident response exercise can begin with a single missed call.",
                "Imagine the first reviewer is unavailable. Have a new team member explain the next decision and who can make it.",
                "What makes a backup plan easy to follow?",
                "CIS Controls v8.1 Safeguard 17.7 covers incident response exercises.",
            ),
            Lesson(
                "Ask a new analyst to explain a change request without acronyms.",
                "Listen for the service involved, what could interrupt it and the decision needed. Rewrite the first unclear sentence together.",
                "Which phrase would you simplify first?",
                "CIS Controls v8.1 Safeguard 14.9 addresses security training tailored to a role.",
            ),
            Lesson(
                "A good rehearsal gives the newest team member a speaking role.",
                "Let the analyst ask for the missing evidence while a senior colleague plays the service owner. Compare the questions each person found useful.",
                "What would you want a new analyst to practice?",
                "CIS Controls v8.1 Safeguard 14.9 focuses on role-specific security skills.",
            ),
            Lesson(
                "A retrospective can start with one decision that went well.",
                "Identify the evidence that helped the team decide. Use it to teach the next shift how to make that call.",
                "Which part of a good decision can you teach?",
                "CIS Controls v8.1 Safeguard 14.9 connects security training to job responsibilities.",
            ),
            Lesson(
                "A checklist has to make sense to someone who did not write it.",
                "Give a colleague a fictional change and ask them to walk through the checklist. Revise the first step that needs a verbal explanation.",
                "How do you know a checklist is ready to use?",
                "CIS Controls v8.1 Safeguard 14.9 covers role-specific security training.",
            ),
            Lesson(
                "A clinical colleague and an engineer may define readiness differently.",
                "Ask both to describe a successful outcome in one sentence. Turn the difference into a shared acceptance check.",
                "Which question helps two teams agree on readiness?",
                "CIS Controls v8.1 Safeguard 14.9 addresses role-specific security skills.",
            ),
            Lesson(
                "An incident rehearsal is more useful when someone owns the next improvement.",
                "Choose one gap from a fictional exercise, assign a role and set a date to repeat the check. Compare both attempts.",
                "What would you change before the next rehearsal?",
                "CIS Controls v8.1 Safeguard 17.7 addresses incident response exercises.",
            ),
        ),
    ),
)

# Eight workflows and seven weeks of lessons rotate independently. Each
# pairing occurs once per 56 weeks, with no persistent state or remote inputs.
EXAMPLES = (
    ("a lab results viewer", "a reviewer can see the expected test result"),
    ("an imaging worklist", "a sample request reaches the correct queue"),
    ("a scheduling portal", "a clerk can retrieve a new test appointment"),
    ("a registration system", "a sample check-in appears on the expected list"),
    ("a referral system", "the receiving team can open a test referral"),
    (
        "a training clinic",
        "a new user can open a sample chart with standard permissions",
    ),
    ("a document viewer", "the correct version of a test form opens"),
    ("an outpatient portal", "a test message reaches the designated inbox"),
)


def daily_lesson(day: date):
    # The first editorial week starts on Wednesday, Dec 30, Chicago time.
    elapsed = (day - date(2026, 12, 30)).days
    theme, tag, lessons = TOPICS[day.weekday()]
    lesson = lessons[(elapsed // 7) % len(lessons)]
    service, result = EXAMPLES[(elapsed + 2) % len(EXAMPLES)]
    examples = (
        f"Consider a fictional change to {service}. The owner needs someone to confirm that {result} before signing off.",
        f"Imagine {service} in a training environment. A service owner can verify that {result}. The security team still needs separate evidence of exposure.",
        f"Take a fictional change to {service}. One acceptance check is whether {result}.",
        f"In a mock handoff for {service}, agree who will demonstrate that {result} after the change.",
        f"For a rehearsal with {service}, try this acceptance criterion. The check passes when {result}.",
        f"Take a fictional study of {service}. Measuring uptime answers a different question from checking whether {result}.",
        f"For a team exercise, use {service} in a test environment. Have a colleague show how they would verify that {result}.",
    )
    return theme, tag, lesson, examples[day.weekday()]


def educational_post(day: date) -> str:
    theme, tag, lesson, example = daily_lesson(day)
    return (
        f"{lesson.lead}\n\n{lesson.exercise}\n\n{example}\n\n"
        f"{lesson.reference}\n\n{lesson.question}\n\nCybersecurity practice in healthcare — {theme.lower()}\n"
        f"#HealthcareCybersecurity {tag}"
    )
