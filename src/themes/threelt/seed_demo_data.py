"""Repeatable local-only demonstration data for visually testing the 3LT sub-theme.

Run inside Janeway with:
    python manage.py shell -c "exec(open('themes/threelt/seed_demo_data.py').read())"

Records are keyed by stable demo codes/emails/titles so rerunning updates rather
than duplicates them. This script is not imported by the application.
"""

from datetime import datetime, timedelta
from io import BytesIO

from django.contrib.contenttypes.models import ContentType
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from core import files as core_files
from core.models import Account, Contacts, EditorialGroup, EditorialGroupMember, Galley, HomepageElement
from core.homepage_elements.popular import plugin_settings as popular_settings
from identifiers.models import Identifier
from journal.models import ArticleOrdering, Issue, IssueType, Journal
from metrics.models import ArticleAccess, HistoricArticleAccess
from submission.models import (
    Article,
    FrozenAuthor,
    Keyword,
    KeywordArticle,
    Licence,
    Section,
    STAGE_PUBLISHED,
)
from utils import setting_handler


MISSION = (
    "<p>3LT is a quarterly open-access, double-blind peer reviewed journal which seeks to publish quality "
    "research on English language, English language teaching and learning, English linguistics, Applied "
    "linguistics, Translation studies involving English, and English literature and comparative studies.</p>"
    "<p>The journal has been established for the dissemination of knowledge in various aspects of English "
    "studies. 3LT welcomes research articles from academics, educators, language instructors, researchers, "
    "research students, teachers, trainers, and other practitioners on all aspects of English studies.</p>"
)

AUTHORS = [
    ("Aminu", "S.", "Bello", "aminu.bello@demo.invalid", "0000-0002-1825-0097", "Department of English", "Sokoto State University"),
    ("Grace", "O.", "Adeyemi", "grace.adeyemi@demo.invalid", "0000-0001-5109-3700", "Department of English and Literary Studies", "University of Ibadan"),
    ("Hauwa", "Y.", "Mohammed", "hauwa.mohammed@demo.invalid", "0000-0002-1694-233X", "Department of Languages", "Usmanu Danfodiyo University"),
    ("Joseph", "B.", "Lartey", "joseph.lartey@demo.invalid", "0000-0003-1419-2405", "Department of Linguistics", "University of Ghana"),
    ("Zainab", "A.", "Musa", "zainab.musa@demo.invalid", "", "Department of English", "Bayero University Kano"),
    ("Tunde", "K.", "Olawale", "tunde.olawale@demo.invalid", "0000-0002-9079-593X", "Department of Arts Education", "University of Lagos"),
]

EDITORIAL = [
    ("Editor-in-Chief", 1, "Abdullah", "", "Alfaifi", "abdullah.alfaifi@demo.invalid", "0000-0002-6517-1445", "Faculty of Education", "Sokoto State University", "Provides scholarly leadership for the journal and has final responsibility for editorial decisions."),
    ("Associate Editors", 1, "Maryam", "A.", "Usman", "maryam.usman@demo.invalid", "0000-0001-7644-6878", "Department of English", "Sokoto State University", "Coordinates peer review in language teaching and applied linguistics."),
    ("Associate Editors", 2, "Ibrahim", "L.", "Garba", "ibrahim.garba@demo.invalid", "0000-0003-3212-9012", "Department of English", "Sokoto State University", "Coordinates peer review in literature, translation, and comparative studies."),
]

CURRENT_ARTICLES = [
    ("Metadiscourse Markers in Nigerian Undergraduate Argumentative Writing: A Corpus-Based Analysis", [0, 1, 2], ["Metadiscourse", "Academic writing", "Corpus linguistics", "Hedging", "Nigerian English"]),
    ("Teacher Written Feedback and Revision Uptake in University ESL Classrooms", [3, 4], ["Written feedback", "ESL", "Revision", "Higher education"]),
    ("Translanguaging Practices in Multilingual Secondary-School English Lessons", [2, 5], ["Translanguaging", "Multilingualism", "English teaching"]),
    ("Reading Achebe Across Languages: Translation, Voice, and Cultural Memory", [1], ["Literary translation", "Cultural memory", "African literature"]),
    ("Digital Storytelling and Learner Engagement in English for Academic Purposes", [4, 0], ["Digital storytelling", "EAP", "Learner engagement"]),
    ("Pragmatic Competence in Requests Produced by Advanced Learners of English", [5, 3], ["Pragmatics", "Requests", "Second-language acquisition"]),
    ("Vocabulary Learning Strategies Among First-Year University Students", [2], ["Vocabulary", "Learning strategies", "Undergraduate students"]),
    ("Representations of Place in Contemporary West African Anglophone Poetry", [1, 4], ["Poetry", "Place", "West African literature"]),
]

PAST_ARTICLES = [
    "Task-Based Language Teaching in Large Undergraduate Classes",
    "Gender and Narrative Perspective in Contemporary African Fiction",
    "English-Medium Instruction and Student Participation",
    "Corpus Evidence for Emerging Nigerian English Collocations",
    "Assessment Literacy Among Pre-Service English Teachers",
    "Reframing the Postcolonial Bildungsroman",
    "Mobile-Assisted Pronunciation Practice in Teacher Education",
    "Code-Switching and Classroom Identity",
    "Translating Humour in Hausa-English Screen Subtitles",
]

ABSTRACTS = [
    "This study investigates the distribution and rhetorical function of metadiscourse markers in argumentative essays written by undergraduate students of English in four Nigerian universities. A corpus of 480 essays was compiled and annotated using an adapted interpersonal model of metadiscourse.",
    "This article reports a mixed-methods study of language teaching and learning in West African higher education. Classroom evidence is combined with participant accounts to identify patterns, constraints, and implications for curriculum and professional practice.",
    "Drawing on close analysis and contextual evidence, this study examines how language, identity, and institutional expectations shape meaning. The findings extend current debates in English studies and identify directions for further comparative research.",
]


def aware(year, month, day):
    return timezone.make_aware(datetime(year, month, day, 10, 0))


def demo_account(first, middle, last, email, orcid, department, institution, biography=""):
    account, _ = Account.objects.get_or_create(
        email=email,
        defaults={"username": email, "first_name": first, "middle_name": middle, "last_name": last},
    )
    account.username = email
    account.first_name = first
    account.middle_name = middle
    account.last_name = last
    account.orcid = orcid or None
    account.department = department
    account.institution = institution
    account.biography = biography or (
        f"<p>{first} {last} researches language, literature, and education in African university contexts.</p>"
    )
    account.enable_public_profile = True
    account.is_active = True
    if not account.password:
        account.set_unusable_password()
    account.save()
    return account


def minimal_pdf(title):
    """Return a small valid one-page PDF without external libraries."""
    safe = title.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")[:80]
    stream = f"BT /F1 16 Tf 54 760 Td (3LT demonstration article) Tj 0 -30 Td /F1 10 Tf ({safe}) Tj ET".encode("latin-1", "replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    output = BytesIO()
    output.write(b"%PDF-1.4\n")
    offsets = [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(output.tell())
        output.write(f"{number} 0 obj\n".encode())
        output.write(obj + b"\nendobj\n")
    xref = output.tell()
    output.write(f"xref\n0 {len(objects) + 1}\n".encode())
    output.write(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.write(f"{offset:010d} 00000 n \n".encode())
    output.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return output.getvalue()


def ensure_galleys(article, owner, include_html=False):
    pdf = article.galley_set.filter(label="PDF", public=True).first()
    if not pdf:
        pdf_file = core_files.save_file_to_article(
            ContentFile(minimal_pdf(article.title), name=f"3lt-demo-{article.pk}.pdf"),
            article,
            owner,
            label="PDF",
            description="Local demonstration PDF",
            is_galley=True,
        )
        pdf = Galley.objects.create(article=article, file=pdf_file, public=True, label="PDF", type="pdf", sequence=2)
    if include_html and not article.galley_set.filter(label="HTML", public=True).exists():
        body = f"""<!doctype html><html><body>
        <h2>Introduction</h2><p>{ABSTRACTS[0]}</p>
        <h2>Method</h2><p>The study combines corpus evidence, close analysis, and participant perspectives. Materials were coded independently and disagreements were resolved through discussion.</p>
        <h2>Results and discussion</h2><p>The analysis shows systematic differences across contexts while also identifying shared rhetorical and pedagogical patterns. These findings demonstrate the value of locally grounded evidence.</p>
        <h2>Conclusion</h2><p>The article recommends explicit instruction, transparent assessment criteria, and further longitudinal research across institutions.</p>
        <h2>References</h2><p>Hyland, K. (2019). <em>Metadiscourse: Exploring interaction in writing</em>. Bloomsbury.</p>
        </body></html>"""
        html_file = core_files.save_file_to_article(
            ContentFile(body.encode(), name=f"3lt-demo-{article.pk}.html"),
            article,
            owner,
            label="HTML",
            description="Local demonstration full text",
            is_galley=True,
        )
        html = Galley.objects.create(article=article, file=html_file, public=True, label="HTML", type="html", sequence=1)
        article.render_galley = html
        article.save(update_fields=["render_galley"])


@transaction.atomic
def seed():
    journal = Journal.objects.get(code="3lt")
    owner = Account.objects.filter(is_superuser=True).first() or Account.objects.first()
    section = Section.objects.get(journal=journal, name="Article")
    issue_type = IssueType.objects.get(journal=journal, code="issue")
    licence = Licence.objects.filter(short_name="CC BY 4.0").first()

    journal.description = MISSION
    journal.disable_metrics_display = False
    journal.display_article_number = True
    journal.save()
    setting_handler.save_setting("general", "journal_description", journal, MISSION)
    setting_handler.save_setting("general", "publisher_name", journal, "Sokoto State University Press")
    setting_handler.save_setting("article", "display_date_submitted", journal, True)
    setting_handler.save_setting("article", "display_date_accepted", journal, True)
    journal.submissionconfiguration.default_license = licence
    journal.submissionconfiguration.default_language = "eng"
    journal.submissionconfiguration.default_section = section
    journal.submissionconfiguration.save()

    ct = ContentType.objects.get_for_model(journal)
    HomepageElement.objects.filter(content_type=ct, object_id=journal.pk, name="Featured Articles").update(active=False)
    HomepageElement.objects.filter(content_type=ct, object_id=journal.pk, name="Current Issue").update(active=True)
    HomepageElement.objects.filter(content_type=ct, object_id=journal.pk, name="Popular Articles").update(active=True)
    popular_plugin = popular_settings.get_self()
    if popular_plugin:
        setting_handler.save_plugin_setting(popular_plugin, "most_popular", True, journal)
        setting_handler.save_plugin_setting(popular_plugin, "num_most_popular", 5, journal)
        setting_handler.save_plugin_setting(popular_plugin, "most_popular_time", "yearly", journal)

    author_accounts = [demo_account(*values) for values in AUTHORS]

    EditorialGroupMember.objects.filter(group__journal=journal, user__email__endswith="@demo.invalid").delete()
    for group_name in ("Editor-in-Chief", "Associate Editors"):
        group, _ = EditorialGroup.objects.get_or_create(
            journal=journal,
            name=group_name,
            defaults={"sequence": 1 if group_name == "Editor-in-Chief" else 2, "display_profile_images": False},
        )
        group.sequence = 1 if group_name == "Editor-in-Chief" else 2
        group.display_profile_images = False
        group.save()
    for group_name, sequence, first, middle, last, email, orcid, department, institution, bio in EDITORIAL:
        user = demo_account(first, middle, last, email, orcid, department, institution, bio)
        group = EditorialGroup.objects.get(journal=journal, name=group_name)
        EditorialGroupMember.objects.update_or_create(group=group, user=user, defaults={"sequence": sequence, "statement": bio})

    Contacts.objects.update_or_create(
        content_type=ct,
        object_id=journal.pk,
        email="editorial.office@demo.invalid",
        defaults={"name": "Dr. Abdullah Alfaifi", "role": "Editor-in-Chief", "sequence": 1},
    )

    issue_specs = [
        (7, "4", "3lt-demo-v7n4", aware(2025, 12, 12), "Language, Literature, and Learning"),
        (7, "3", "3lt-demo-v7n3", aware(2025, 9, 15), ""),
        (7, "2", "3lt-demo-v7n2", aware(2025, 6, 16), ""),
        (7, "1", "3lt-demo-v7n1", aware(2025, 3, 17), ""),
    ]
    issues = []
    for order, (volume, number, code, date, title) in enumerate(issue_specs):
        issue, _ = Issue.objects.update_or_create(
            journal=journal,
            code=code,
            defaults={
                "volume": volume, "issue": number, "issue_title": title, "date": date,
                "order": order, "issue_type": issue_type,
                "issue_description": "<p>A quarterly issue of research in English studies.</p>",
            },
        )
        issue.update_display_title(save=True)
        issues.append(issue)
    journal.current_issue = issues[0]
    journal.save(update_fields=["current_issue"])

    page = 241
    created_articles = []
    for index, (title, author_indexes, words) in enumerate(CURRENT_ARTICLES, 1):
        published = issues[0].date + timedelta(hours=index)
        article, _ = Article.objects.update_or_create(
            journal=journal,
            title=title,
            defaults={
                "owner": owner, "abstract": f"<p>{ABSTRACTS[index % len(ABSTRACTS)]}</p>",
                "language": "eng", "section": section, "license": licence,
                "date_submitted": published - timedelta(days=190),
                "date_accepted": published - timedelta(days=43), "date_published": published,
                "first_page": page, "last_page": page + 17 + index, "total_pages": 18 + index,
                "article_number": 740 + index, "stage": STAGE_PUBLISHED, "peer_reviewed": True,
                "primary_issue": issues[0], "competing_interests": "<p>The authors declare no competing interests.</p>",
            },
        )
        article.authors.set([author_accounts[i] for i in author_indexes])
        article.correspondence_author = author_accounts[author_indexes[0]]
        article.save(update_fields=["correspondence_author"])
        FrozenAuthor.objects.filter(article=article).delete()
        for order, author_index in enumerate(author_indexes, 1):
            account = author_accounts[author_index]
            FrozenAuthor.objects.create(
                article=article, author=account, first_name=account.first_name, middle_name=account.middle_name,
                last_name=account.last_name, institution=account.institution, department=account.department,
                frozen_email=account.email, frozen_orcid=account.orcid or "", order=order, display_email=order == 1,
            )
        KeywordArticle.objects.filter(article=article).delete()
        for word_order, word in enumerate(words, 1):
            keyword, _ = Keyword.objects.get_or_create(word=word)
            KeywordArticle.objects.create(article=article, keyword=keyword, order=word_order)
        issues[0].articles.add(article)
        ArticleOrdering.objects.update_or_create(article=article, issue=issues[0], section=section, defaults={"order": index})
        ensure_galleys(article, owner, include_html=index == 1)
        HistoricArticleAccess.objects.update_or_create(article=article, defaults={"views": 180 + index * 47, "downloads": 70 + index * 21})
        ArticleAccess.objects.filter(article=article, identifier__startswith="3lt-demo-").delete()
        for event in range(5 + (9 - index) * 3):
            ArticleAccess.objects.create(article=article, type="view", identifier=f"3lt-demo-view-{index}-{event}", accessed=timezone.now() - timedelta(days=event % 25))
        for event in range(2 + (9 - index)):
            ArticleAccess.objects.create(article=article, type="download", identifier=f"3lt-demo-download-{index}-{event}", galley_type="pdf", accessed=timezone.now() - timedelta(days=event % 20))
        created_articles.append(article)
        page += 24

    past_index = 0
    for issue_offset, issue in enumerate(issues[1:], 1):
        for order in range(1, 4):
            title = PAST_ARTICLES[past_index]
            past_index += 1
            published = issue.date + timedelta(hours=order)
            article, _ = Article.objects.update_or_create(
                journal=journal,
                title=title,
                defaults={
                    "owner": owner, "abstract": f"<p>{ABSTRACTS[(past_index + 1) % len(ABSTRACTS)]}</p>",
                    "language": "eng", "section": section, "license": licence,
                    "date_submitted": published - timedelta(days=170), "date_accepted": published - timedelta(days=35),
                    "date_published": published, "first_page": 1 + (order - 1) * 22, "last_page": order * 22,
                    "total_pages": 22, "article_number": 700 + issue_offset * 10 + order,
                    "stage": STAGE_PUBLISHED, "peer_reviewed": True, "primary_issue": issue,
                },
            )
            account = author_accounts[(past_index + order) % len(author_accounts)]
            article.authors.set([account])
            article.correspondence_author = account
            article.save(update_fields=["correspondence_author"])
            FrozenAuthor.objects.filter(article=article).delete()
            FrozenAuthor.objects.create(
                article=article, author=account, first_name=account.first_name, middle_name=account.middle_name,
                last_name=account.last_name, institution=account.institution, department=account.department,
                frozen_email=account.email, frozen_orcid=account.orcid or "", order=1, display_email=True,
            )
            issue.articles.add(article)
            ArticleOrdering.objects.update_or_create(article=article, issue=issue, section=section, defaults={"order": order})
            ensure_galleys(article, owner)
            HistoricArticleAccess.objects.update_or_create(article=article, defaults={"views": 45 + past_index * 11, "downloads": 20 + past_index * 5})
            created_articles.append(article)

    # Development records must never accidentally advertise a real DOI.
    Identifier.objects.filter(article__in=created_articles, id_type="doi").delete()

    print(f"Seeded 3LT demo: {len(issues)} issues, {len(created_articles)} articles, {len(author_accounts)} authors, 3 editors.")
    print(f"Current issue: {issues[0].display_title}")
    print(f"Featured article: {created_articles[0].url}")


seed()
