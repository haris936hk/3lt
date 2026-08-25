"""Idempotent client-approved configuration for the 3LT Janeway journal.

Run from ``src/`` inside the Janeway environment:

Dry run (default):
    python manage.py shell -c \
      "from themes.threelt.configure_journal import configure; configure()"

Apply:
    python manage.py shell -c \
      "from themes.threelt.configure_journal import configure; configure(apply=True)"

Apply on the production host, including the confirmed journal domain:
    python manage.py shell -c \
      "from themes.threelt.configure_journal import configure; configure(apply=True, configure_production_domain=True)"

This file intentionally excludes secrets, production infrastructure, uploaded
assets, staff identities that the client has not supplied, and unsupported
backend features. It is safe to rerun and targets only the journal code passed
to ``configure`` (``3lt`` by default).
"""

from contextlib import nullcontext

from django.contrib.contenttypes.models import ContentType
from django.db import transaction

from cms.models import NavigationItem, Page, SubmissionItem
from core.homepage_elements.popular import plugin_settings as popular_settings
from core.models import Contacts, HomepageElement
from cron.models import Reminder
from journal.models import Journal
from submission.models import Licence, Section, SubmissionConfiguration
from utils import setting_handler


MISSION = """
<p>3LT is a quarterly open-access, double-blind peer reviewed journal which seeks to publish quality research on English language, English language teaching and learning, English linguistics, Applied linguistics, Translation studies involving English, and English literature and comparative studies.</p>
<p>The journal has been established for the dissemination of knowledge in various aspects of English studies. 3LT welcomes research articles from academics, educators, language instructors, researchers, research students, teachers, trainers, and other practitioners on all aspects of English studies to publish high quality double peer-reviewed papers.</p>
""".strip()

PRODUCTION_DOMAIN = "www.3ltj.com"
PUBLISHER_NAME = "Awraaq Publisher"
PUBLISHER_URL = "https://alawraaq.com/"

PUBLICATION_CYCLE = """
<p>3LT publishes articles continuously after acceptance and production. Published articles are subsequently assigned to quarterly issues released in March, June, September, and December.</p>
""".strip()

PEER_REVIEW = """
<p>3LT uses double-anonymous peer review. The journal aims to make its preliminary decision within three days of submission. During preliminary screening, a submission is checked with iThenticate. If its similarity index exceeds 9%, excluding quotations and the bibliography, the manuscript is rejected without external review. A manuscript may also be declined before peer review when it is outside the journal's scope or is not ready for scholarly review.</p>
<p>Eligible manuscripts are assigned to an editor and reviewed by at least two independent experts. Reviewers are expected to submit their reports within 10 days. The broader review process may take up to 21 days because an invited reviewer may not respond and an alternative may need to be found. The normal process has one review round, although an editor may request an additional round when necessary. Authors cannot see active review details until the editor releases the decision and appropriate comments.</p>
<p>Editors and reviewers must have no conflict of interest with the authors, must not be from the same institution, and must not have co-published with the authors during the preceding two years. Reviewers should hold a PhD in a relevant field and have an appropriate publication record.</p>
<p>At publication, reviewer names and affiliations may be displayed only where the reviewer has consented and the journal has approved public disclosure. Reviewer ORCID identifiers are not displayed as part of the credit.</p>
""".strip()

SUBMISSION_CHECKLIST = """
<ol>
  <li>The submission has not previously been published and is not under consideration by another journal, unless an explanation is supplied in Comments to the Editor.</li>
  <li>The submission is provided as a Microsoft Word document. OpenOffice and RTF files are not accepted.</li>
  <li>The manuscript contains 5,500–9,500 words, uses APA 7th edition referencing, and includes DOI links where available or URLs where no DOI is available.</li>
  <li>The title does not exceed 15 words.</li>
  <li>The abstract contains 150–250 words in one paragraph and covers the purpose, methods, results, conclusions, and recommendations or future directions where applicable.</li>
  <li>Four to six keywords are provided in alphabetical order and separated by semicolons.</li>
  <li>The single manuscript file contains the title page, every author's affiliation and ORCID, corresponding-author contact details, abstract and keywords, main text, embedded figures and tables, declarations, references, and any appendices.</li>
  <li>The text is single-spaced, uses a 12-point font and italics rather than underlining except in URLs. Tables and figures use Arabic numbering and are embedded at the appropriate locations in the manuscript.</li>
  <li>Statements covering data availability, conflicts of interest, ethics approval where applicable, and funding are included.</li>
  <li>Either British or American English is used consistently; the two variants are not mixed in one manuscript.</li>
  <li>Authors do not need to apply the journal template until the manuscript has been accepted.</li>
</ol>
""".strip()

PUBLICATION_FEES = """
<p>There is no fee to submit a manuscript.</p>
<p>After acceptance, an article processing charge of USD 450 applies to cover publication costs including layout, copyediting, DOI assignment, and hosting. The APC is waived for papers submitted on or before 31 December 2027.</p>
<p>Articles are published online after acceptance and payment of any applicable APC. If an author requests a physical copy of the issue, an additional USD 100 is charged and one hard copy is sent by courier to the author's postal address.</p>
""".strip()

COPYRIGHT_NOTICE = """
<p>Authors retain copyright. Articles are published under the Creative Commons Attribution 4.0 International (CC BY 4.0) licence, which permits sharing and adaptation provided the original work is properly attributed.</p>
""".strip()

PRIVACY_POLICY = """
<p>Names and email addresses entered on the 3LT website for registration or submission will be used exclusively for the stated purposes of the journal and will not be made available for another purpose or to another party.</p>
<p>The journal may use optional site analytics only after the visitor has made an analytics-consent choice. Production analytics and cookie details must be completed when the analytics property is supplied.</p>
""".strip()

CONTACT_INFO = """
<p><strong>Primary journal contact:</strong> Dr. Mohammad Saleem<br>Email: <a href="mailto:contact@3ltj.com">contact@3ltj.com</a><br>Telephone: +966 55 415 4786<br>Department of English, Faculty of Science and Arts, King Abdulaziz University, Rabigh, Saudi Arabia<br>Postal address: Department of English, Faculty of Science and Arts, King Abdulaziz University, Rabigh 25732, Saudi Arabia</p>
<p><strong>Editorial office:</strong> Dr. Mohammad Saleem<br>Email: <a href="mailto:editor@3ltj.com">editor@3ltj.com</a><br>Telephone: +966 55 415 4786<br>Department of English, Faculty of Science and Arts, King Abdulaziz University, Rabigh<br>Postal address: Department of English, Faculty of Science and Arts, King Abdulaziz University, Rabigh 25732, Saudi Arabia</p>
""".strip()

UNRESOLVED = (
    "The online ISSN/e-ISSN is still pending, and no print ISSN has been supplied for the on-request hard-copy offering.",
    "The policy for withdrawing reviewer-credit consent after publication is not supplied.",
    "The iThenticate account owner, access, and operating procedure are not supplied.",
    "The SMTP provider, host, port, encryption mode, credentials, and monitoring owner are not supplied.",
    "ORCID production credentials and redirect URLs are not supplied.",
    "Google Analytics property ID is not supplied; analytics remains unloaded.",
    "Editor-in-Chief and Associate Editor 1 account/profile details require the requested client meeting.",
    "The final editorial-board structure, roster, profiles, and public display choices are incomplete.",
    "Corrections/retractions, data-sharing, and archiving policies remain outstanding.",
    "Incident-response ownership, emergency administrator access, and the staff MFA policy are not confirmed.",
    "Final production launch sign-off remains outstanding.",
)


class ConfigurationReport:
    def __init__(self, apply):
        self.apply = apply
        self.changes = []
        self.unchanged = []

    def set(self, label, current, desired, writer):
        if current == desired:
            self.unchanged.append(label)
            return
        self.changes.append((label, current, desired))
        if self.apply:
            writer()

    def print(self, journal):
        mode = "APPLY" if self.apply else "DRY RUN"
        print(f"3LT configuration {mode} for journal {journal.code!r}")
        print(f"Changes: {len(self.changes)}; already correct: {len(self.unchanged)}")
        for label, current, desired in self.changes:
            print(f"  CHANGE {label}: {current!r} -> {desired!r}")
        print("Unresolved or externally blocked:")
        for item in UNRESOLVED:
            print(f"  - {item}")


def _set_setting(report, journal, group, name, desired):
    current = setting_handler.get_setting(group, name, journal).processed_value
    report.set(
        f"setting {group}.{name}",
        current,
        desired,
        lambda: setting_handler.save_setting(group, name, journal, desired),
    )


def _set_model_field(report, obj, field, desired, label=None):
    current = getattr(obj, field)

    def writer():
        setattr(obj, field, desired)
        obj.save(update_fields=[field])

    report.set(label or f"{obj.__class__.__name__}.{field}", current, desired, writer)


def _ensure_submission_item(report, journal, title, setting_name, order):
    setting = setting_handler.get_setting("general", setting_name, journal).setting
    item = SubmissionItem.objects.filter(journal=journal, existing_setting=setting).first()
    desired = {"title": title, "order": order, "setting": setting_name}
    current = None if item is None else {"title": item.title, "order": item.order, "setting": item.existing_setting.name}

    def writer():
        SubmissionItem.objects.update_or_create(
            journal=journal,
            existing_setting=setting,
            defaults={"title": title, "order": order, "text": None},
        )

    report.set(f"submission item {title}", current, desired, writer)


def _configure_models(report, journal, configure_production_domain):
    content_type = ContentType.objects.get_for_model(journal)

    if configure_production_domain:
        _set_model_field(
            report,
            journal,
            "domain",
            PRODUCTION_DOMAIN,
            "production journal domain",
        )
        _set_model_field(
            report,
            journal,
            "is_secure",
            True,
            "production journal HTTPS",
        )

    for field, desired in {
        "display_issue_volume": True,
        "display_issue_number": True,
        "display_issue_year": True,
        "display_issue_title": False,
        "display_article_page_numbers": False,
        "display_article_number": True,
        "display_issue_doi": False,
        "disable_metrics_display": False,
        "enable_correspondence_authors": True,
    }.items():
        _set_model_field(report, journal, field, desired)

    section = Section.objects.filter(journal=journal, name="Article").first()
    section_current = None if section is None else {
        "reviewers": section.number_of_reviewers,
        "auto_assign": section.auto_assign_editors,
        "filterable": section.is_filterable,
        "public": section.public_submissions,
    }
    section_desired = {"reviewers": 2, "auto_assign": False, "filterable": False, "public": True}

    def save_section():
        obj, _ = Section.objects.get_or_create(journal=journal, name="Article")
        obj.plural = "Articles"
        obj.number_of_reviewers = 2
        obj.auto_assign_editors = False
        obj.is_filterable = False
        obj.public_submissions = True
        obj.save()

    report.set("Article section", section_current, section_desired, save_section)
    if report.apply:
        section = Section.objects.get(journal=journal, name="Article")

    licence = Licence.objects.filter(journal=journal, short_name="CC BY 4.0").first()
    licence_current = None if licence is None else {"name": licence.name, "url": licence.url, "available": licence.available_for_submission}
    licence_desired = {
        "name": "Creative Commons Attribution 4.0 International",
        "url": "https://creativecommons.org/licenses/by/4.0/",
        "available": True,
    }

    def save_licence():
        Licence.objects.update_or_create(
            journal=journal,
            short_name="CC BY 4.0",
            defaults={
                "name": licence_desired["name"],
                "url": licence_desired["url"],
                "text": COPYRIGHT_NOTICE,
                "order": 1,
                "available_for_submission": True,
            },
        )

    report.set("CC BY 4.0 licence", licence_current, licence_desired, save_licence)
    if report.apply:
        licence = Licence.objects.get(journal=journal, short_name="CC BY 4.0")

    config = SubmissionConfiguration.objects.filter(journal=journal).first()
    desired_config = {
        "publication_fees": True,
        "submission_check": True,
        "copyright_notice": True,
        "competing_interests": True,
        "comments_to_the_editor": True,
        "abstract": True,
        "language": False,
        "license": False,
        "keywords": True,
        "section": False,
        "funding": True,
        "figures_data": False,
        "default_language": "eng",
        "default_section_id": section.pk if section else None,
        "default_license_id": licence.pk if licence else None,
    }
    config_current = None
    if config:
        config_current = {key: getattr(config, key) for key in desired_config}

    def save_config():
        obj, _ = SubmissionConfiguration.objects.get_or_create(journal=journal)
        for key, value in desired_config.items():
            setattr(obj, key, value)
        obj.save()

    report.set("submission configuration", config_current, desired_config, save_config)

    contact = Contacts.objects.filter(content_type=content_type, object_id=journal.pk, email="contact@3ltj.com").first()
    contact_desired = {"name": "Dr. Mohammad Saleem", "email": "contact@3ltj.com", "role": "Primary Journal Contact", "sequence": 1}
    contact_current = None if contact is None else {key: getattr(contact, key) for key in contact_desired}

    def save_contact():
        Contacts.objects.update_or_create(
            content_type=content_type,
            object_id=journal.pk,
            email="contact@3ltj.com",
            defaults={"name": "Dr. Mohammad Saleem", "role": "Primary Journal Contact", "sequence": 1},
        )
        Contacts.objects.filter(content_type=content_type, object_id=journal.pk, email__endswith="@demo.invalid").delete()

    report.set("primary public contact", contact_current, contact_desired, save_contact)

    reminder = Reminder.objects.filter(journal=journal, type="accepted-review", run_type="before", days=3).first()
    reminder_desired = {
        "type": "accepted-review",
        "run_type": "before",
        "days": 3,
        "template_name": "accepted_review_reminder",
        "subject": "Review deadline reminder",
    }
    reminder_current = None if reminder is None else {key: getattr(reminder, key) for key in reminder_desired}

    def save_reminder():
        Reminder.objects.update_or_create(
            journal=journal,
            type="accepted-review",
            run_type="before",
            days=3,
            defaults={"template_name": "accepted_review_reminder", "subject": "Review deadline reminder"},
        )

    report.set("three-day accepted-review reminder", reminder_current, reminder_desired, save_reminder)

    privacy = Page.objects.filter(content_type=content_type, object_id=journal.pk, name="privacy").first()
    privacy_desired = {"display_name": "Privacy Policy", "content": PRIVACY_POLICY, "is_markdown": False}
    privacy_current = None if privacy is None else {key: getattr(privacy, key) for key in privacy_desired}

    def save_privacy():
        page, _ = Page.objects.update_or_create(
            content_type=content_type,
            object_id=journal.pk,
            name="privacy",
            defaults={"display_name": "Privacy Policy", "content": PRIVACY_POLICY, "is_markdown": False, "display_toc": False},
        )
        NavigationItem.objects.update_or_create(
            content_type=content_type,
            object_id=journal.pk,
            link_name="Privacy Policy",
            defaults={"link": f"{journal.code}/site/privacy", "page": page, "sequence": 90, "for_footer": True, "is_external": False},
        )

    report.set("privacy policy page and footer link", privacy_current, privacy_desired, save_privacy)

    for name, desired in {
        "About": False,
        "Carousel": False,
        "Featured Articles": False,
        "News": False,
        "Current Issue": True,
        "Popular Articles": True,
    }.items():
        element = HomepageElement.objects.filter(content_type=content_type, object_id=journal.pk, name=name).first()
        if element:
            _set_model_field(report, element, "active", desired, f"homepage element {name}")

    plugin = popular_settings.get_self()
    if plugin:
        for name, desired in {"most_popular": True, "num_most_popular": 5, "most_popular_time": "yearly"}.items():
            current = setting_handler.get_plugin_setting(plugin, name, journal).processed_value
            report.set(
                f"Popular Articles {name}",
                current,
                desired,
                lambda name=name, desired=desired: setting_handler.save_plugin_setting(plugin, name, desired, journal),
            )

    for title, setting_name, order in (
        ("About", "journal_description", 0),
        ("Peer Review", "peer_review_info", 2),
        ("Submission Checklist", "submission_checklist", 3),
        ("Publication Fees", "publication_fees", 4),
        ("Copyright Notice", "copyright_notice", 5),
        ("Publication Cycle", "publication_cycle", 6),
    ):
        _ensure_submission_item(report, journal, title, setting_name, order)


def configure(*, journal_code="3lt", apply=False, configure_production_domain=False):
    """Plan or apply the confirmed 3LT client configuration.

    ``configure_production_domain`` is deliberately opt-in so applying the
    configuration in a path-mode development install does not make the local
    ``/3lt/`` journal resolve only on the production hostname.
    """
    journal = Journal.objects.get(code=journal_code)
    report = ConfigurationReport(apply=apply)
    context = transaction.atomic() if apply else nullcontext()

    with context:
        for group, name, desired in (
            ("general", "journal_name", "3LT"),
            ("general", "journal_description", MISSION),
            ("general", "publisher_name", PUBLISHER_NAME),
            ("general", "publisher_url", PUBLISHER_URL),
            ("general", "journal_issn", ""),
            ("general", "print_issn", ""),
            ("general", "journal_theme", "threelt"),
            ("general", "journal_base_theme", "OLH"),
            ("general", "default_journal_language", "en"),
            ("general", "journal_languages", ["en"]),
            ("general", "switch_language", False),
            ("general", "main_contact", "Dr. Mohammad Saleem"),
            ("general", "contact_info", CONTACT_INFO),
            ("general", "publication_cycle", PUBLICATION_CYCLE),
            ("general", "peer_review_info", PEER_REVIEW),
            ("general", "submission_checklist", SUBMISSION_CHECKLIST),
            ("general", "abstract_required", True),
            ("general", "publication_fees", PUBLICATION_FEES),
            ("general", "copyright_notice", COPYRIGHT_NOTICE),
            ("general", "from_address", "editor@3ltj.com"),
            ("general", "replyto_address", "editor@3ltj.com"),
            ("general", "disable_journal_submission", False),
            ("general", "default_review_visibility", "double-blind"),
            ("general", "default_review_days", 10),
            ("general", "disable_reviewer_recommendation", False),
            ("general", "open_peer_review", True),
            ("general", "open_review_default_opt_in", False),
            ("general", "google_analytics_code", ""),
            ("general", "use_ga_four", True),
            ("general", "privacy_policy_url", ""),
            ("notifications", "send_reader_notifications", True),
            ("Identifiers", "use_crossref", False),
            ("Identifiers", "register_doi_at_acceptance", False),
            ("Identifiers", "register_issue_dois", False),
            ("article", "suppress_citations_metric", False),
            ("article", "display_date_submitted", True),
            ("article", "display_date_accepted", True),
        ):
            _set_setting(report, journal, group, name, desired)

        _configure_models(report, journal, configure_production_domain)

    report.print(journal)
    return report
