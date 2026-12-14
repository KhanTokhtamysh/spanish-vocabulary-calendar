# Spanish Vocabulary Calendar

Notion is the source of truth for vocabulary. GitHub Actions generates and publishes a rolling Apple Calendar (`.ics`) feed.

## Flow

Notion → GitHub Actions → GitHub Pages → iPhone / Apple Watch

## Notion data source

`55ef2eed-c99a-44a1-8973-fcd1f918eb1f`

New entries are included automatically. Tick **Exclude from Calendar** to omit an item without deleting it.

## Retention levels

The Notion **Retention** dropdown controls calendar frequency only. Every event title shows the full Spanish term and English translation at every level.

- **New** — 55% weight
- **Learning** — 30% weight
- **Familiar** — 12% weight
- **Mastered** — 3% weight, occasional maintenance

Weights are normalized across the levels that currently contain cards. For example, if there are no Mastered cards, its capacity is redistributed automatically.

A blank or unrecognized Retention value is treated as **New**.

## Calendar defaults

- Europe/Madrid
- 30-day rolling feed
- 08:00–23:00
- 15-minute events every 15 minutes
- no alerts
- transparent/free
- deterministic stable UIDs
- examples and conjugation/forms in DESCRIPTION

## One-time setup

1. In the Notion Developer portal, create a **Personal access token** with the **Notion API** capability for your workspace.
2. Copy the token when Notion shows it.
3. In this repository, open **Settings → Secrets and variables → Actions**.
4. Add a repository secret named `NOTION_TOKEN` containing that token.
5. Open **Settings → Pages**.
6. Under **Build and deployment → Source**, select **GitHub Actions**.
7. Open **Actions → Update vocabulary calendar → Run workflow**.

A Notion personal access token uses your own page permissions, so the vocabulary database does not need to be separately shared with a bot connection.

The workflow also refreshes automatically every six hours.

## Calendar subscription

Once Pages has deployed successfully:

`https://khantokhtamysh.github.io/spanish-vocabulary-calendar/spanish-vocabulary.ics`

On iPhone: **Calendar → Calendars → Add Calendar → Add Subscription Calendar**, then paste the URL.

## Repository structure

- `generator/generate_calendar.py` — queries Notion and generates the ICS feed.
- `.github/workflows/update-calendar.yml` — scheduled/manual Pages deployment.
- `site/index.html` — simple landing page deployed alongside the feed.

The Notion token is never stored in repository files.


## Calendar note content

The Notion **Dictionary Article** rich-text property is the primary event description. Every event starts with the Spanish headword and English translation, then the article: Spanish definitions and senses, grammar/usage, collocations, original contextual examples, and useful conjugations where relevant. Examples include everyday speech, professional or subject-specific usage, and original narrative-style writing; they are not quotations from published literature.

The initial migration files in `migration/` are a one-time seed for the 203 original cards, not a second live vocabulary database. The migration fills only empty Dictionary Article fields for exact matching existing card IDs/headwords and never modifies Retention or other properties. It runs only for an explicitly marked push. Normal scheduled and manual calendar generation reads Notion without modifying it.

For new vocabulary, populate Dictionary Article directly in Notion. If absent, the generator falls back to the existing Examples, Conjugation / Forms, and Usage Notes. Missing English translations block publication rather than generate an incomplete bilingual feed.
