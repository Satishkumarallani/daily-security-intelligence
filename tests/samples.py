import json

from src.collectors import URLS
from src.intelligence.summarize import Choice, Plan

DATE = "Tue, 05 May 2026 16:30:00 +0000"


def rss(title, key, link, body):
    return f"""<rss><channel><item><guid>{key}</guid><title>{title}</title>
    <link>{link}</link><description><![CDATA[{body}]]></description><pubDate>{DATE}</pubDate>
    </item></channel></rss>""".encode()


def feeds():
    return {
        "Windows": rss(
            "CVE-2099-10001 Windows Server access control vulnerability",
            "CVE-2099-10001",
            "https://msrc.microsoft.com/update-guide/vulnerability/CVE-2099-10001",
            "Severity: Critical. Affected products: Windows Server. Affected versions: 10.0. CVSS Base Score: 9.1. Remediation: Install the update. Impact: Access control failure.",
        ),
        "Azure": rss(
            "Azure introduces regional disaster recovery testing for managed workloads",
            "990001",
            "https://azure.microsoft.com/updates?id=990001",
            "The preview allows administrators to test a recovery plan in an isolated network.",
        ),
        "AWS": rss(
            "Storage client update addresses a permissions issue",
            "abc",
            "https://aws.amazon.com/security/security-bulletins/rss/2026-999-aws/",
            "<b>Bulletin ID:</b> 2026-999-AWS. CVE-2099-10002. Severity: High.",
        ),
        "GCP": b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>GCP-2026-999</title>
    <updated>2026-05-05T13:45:00Z</updated><link href="https://docs.cloud.google.com/support/bulletins/index#gcp-2026-999"/>
    <content type="html"><![CDATA[<p>Published: 2026-05-05</p><table><tr><td><p>A container isolation issue affects workloads using shared nodes (CVE-2099-10003).</p></td><td>High</td></tr></table>]]></content></entry></feed>""",
        "VMware": json.dumps(
            dict(
                success=True,
                data=dict(
                    list=[
                        dict(
                            title="VMSA-2026-9999: VMware management console security update",
                            notificationUrl="https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/0/99999",
                            notificationId=99999,
                            published="05 May 2026",
                            updated="2026-05-05T10:00:00",
                            affectedCve="CVE-2099-10004",
                            severity="HIGH",
                        )
                    ]
                ),
            )
        ).encode(),
        "Nutanix": json.dumps(
            dict(
                id="securityAdvisories",
                content=dict(
                    body=[
                        dict(
                            title="Security Advisory #9999",
                            advisoryNumber="9999",
                            date="May 05, 2026",
                            summary="Hypervisor update addresses a service interruption risk",
                            criticality="High",
                            affectedVersions="Example 1.0",
                            href="https://download.nutanix.com/alerts/Security_Advisory_9999.pdf",
                        )
                    ]
                ),
            )
        ).encode(),
    }


class FakeWeb:
    def get(self, url, *args, **kwargs):
        return feeds()[next(n for n, v in URLS.items() if v == url)], url, ""

    def page(self, url, hosts):
        return (
            b"""<html><title>Azure Updates | Security Update Guide | Nutanix Support</title>
        2026-999-AWS CVE-2099-10002 VMSA-2026-9999 CVE-2099-10004
        <h2 id="gcp-2026-999"></h2><table><td>CVE-2099-10003</td></table></html>""",
            url,
        )


def plan(items, *args):
    actions = dict(
        Windows="access",
        Azure="cloud",
        AWS="patch",
        GCP="detect",
        VMware="exposure",
        Nutanix="continuity",
    )
    return Plan(
        sections=[
            Choice(index=i, action=actions[x.vendor], include_detail=False)
            for i, x in enumerate(items)
        ],
        leadership="risk",
    )
