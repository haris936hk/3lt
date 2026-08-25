# 3LT Janeway sub-theme

This is a public-facing sub-theme for the 3LT journal. Configure the journal
theme as `threelt` and its Journal Base Theme as `OLH`.

The sub-theme deliberately overrides only the public templates listed below.
They use the theme-local `threelt/public_base.html`, so the approved 3LT pages
can match the handoff without changing OLH's shared
`core/base.html` or any editorial, reviewer, author, manager, or admin screen.
All templates not explicitly overridden continue through Janeway's configured
base-theme fallback.

## Override inventory

- `journal/index.html`
  - Upstream: `src/themes/OLH/templates/journal/index.html`
  - Reason: the approved homepage requires a different public masthead,
    navigation, responsive content order, issue list, sidebar, and footer.
  - Dynamic behavior preserved: current issue and article data, DOI and galley
    availability, homepage Popular Articles data, authentication state,
    language switching, journal settings, configured navigation, analytics,
    and Janeway URLs.

- `journal/issues.html`
  - Upstream: `src/themes/OLH/templates/journal/issues.html`
  - Reason: the approved archive requires a year-grouped vertical issue list
    with distinct desktop and mobile treatments instead of OLH's cover grid.
  - Dynamic behavior preserved: published issue filtering from Janeway's
    archive view, issue dates, volume/number display settings, issue URLs,
    authentication state, language switching, and submission availability.

- `journal/editorial_team.html`
  - Upstream: `src/themes/OLH/templates/journal/editorial_team.html`
  - Reason: the approved Editorial Board page uses portrait-led member profiles,
    restrained group sections, a dedicated public sidebar, and a distinct
    stacked mobile presentation.
  - Dynamic behavior preserved: editorial groups and ordering, member names,
    roles, statements/biographies, affiliations, countries, profile images,
    ORCID identifiers, public-profile links, and Janeway URLs.

- `journal/issue.html`
  - Upstream: `src/themes/OLH/templates/journal/issue.html`
  - Reason: the approved Issue Contents page requires an issue metadata header,
    numbered jump navigation, linear article list, cover/sidebar, and distinct
    touch-oriented mobile controls.
  - Dynamic behavior preserved: issue metadata and DOI, issue galley, cover,
    paginated published articles, article metadata/DOIs/galleys, licenses,
    language switching, submissions, archives, and Janeway URLs.

- `journal/search.html` and `journal/full-text-search.html`
  - Upstream: the matching templates in `src/themes/OLH/templates/journal/`.
  - Reason: the approved Search Results page requires a compact search form,
    responsive filter disclosure, linear results, empty state, and search help.
  - Dynamic behavior preserved: Janeway's legacy/full-text search forms,
    field filters, sorting, keywords, result articles and all public URLs.

- `journal/submissions.html`
  - Upstream: `src/themes/OLH/templates/journal/submissions.html`.
  - Reason: the approved About and Submission Guidelines page requires a
    numbered in-page contents list, scholarly long-form typography, public
    submission callouts, journal details, and a stacked mobile presentation.
  - Dynamic behavior preserved: ordered SubmissionItem content, submission
    availability/messages, sections, licences, journal identifiers, contact
    content, authentication-independent submission URLs, and language switching.

- `journal/contact.html`
  - Upstream: `src/themes/OLH/templates/journal/contact.html`.
  - Reason: the approved Contact page requires a restrained message form,
    representative directory, related public links, submission callout, and
    deliberately reordered mobile presentation.
  - Dynamic behavior preserved: configured contacts and recipient routing,
    sender/subject/message values, CAPTCHA, CSRF protection, validation and
    success messages, configured contact information, submission availability,
    public URLs, navigation state, and language switching.

- `core/login.html`
  - Upstream: `src/themes/OLH/templates/core/login.html`
  - Reason: the approved public login page uses the reduced auth masthead,
    centered form card/full-width mobile form band, and reduced auth footer.
  - Dynamic behavior preserved: CSRF protection, authentication and validation
    errors, password reset and registration URLs, CAPTCHA, configured login
    notice, optional ORCID/OIDC providers, redirects, and Janeway sessions.

- `core/accounts/register.html`
  - Upstream: `src/themes/OLH/templates/core/accounts/register.html`
  - Reason: the approved public registration page uses the reduced auth shell,
    restrained form card/full-width mobile form band, role choice, ORCID
    connection treatment, and responsive field presentation.
  - Dynamic behavior preserved: Janeway's complete account/profile schema,
    configured password policy, reader-notification choice, automatic author
    role, CSRF protection, validation, CAPTCHA, activation flow, privacy-policy
    URL, configured notice, and optional ORCID connection.

Build assets with Janeway's normal command:

```text
python manage.py build_assets
```

## Repeatable journal configuration

`configure_journal.py` maps the confirmed client questionnaire answers to
Janeway's journal settings and models. It is idempotent, defaults to a dry run,
and deliberately omits secrets, uploaded assets, production infrastructure,
and client decisions that remain unanswered.

From `src/`, preview the exact changes with:

```text
python manage.py shell -c "from themes.threelt.configure_journal import configure; configure()"
```

Apply them with:

```text
python manage.py shell -c "from themes.threelt.configure_journal import configure; configure(apply=True)"
```

Run the dry-run command again after applying. A fully converged journal reports
zero changes. The command prints the unresolved client and external-service
dependencies on every run so they are not mistaken for configured values.
