# AI News Aggregator

An AI-powered, personalized news pipeline that collects recent updates from OpenAI, Anthropic, and selected YouTube channels, turns them into concise digests, ranks them against a reader profile, and delivers a curated email.

The project brings together feed ingestion, content extraction, LLM-based structured generation, relational persistence, and email delivery in one runnable Python workflow.

## What it does

For each run, the pipeline:

1. Collects recent OpenAI and Anthropic RSS articles and videos from configured YouTube channels.
2. Saves new items in PostgreSQL, avoiding duplicate records.
3. Retrieves YouTube transcripts and extracts readable Markdown from Anthropic articles.
4. Uses Google Gemini to generate structured, concise summaries.
5. Scores and ranks recent summaries using the reader profile.
6. Creates a personalized HTML and plain-text email digest and sends it through Gmail SMTP.

The default run looks back 24 hours and includes up to three top-ranked items. The lookback window and number of email items can be supplied on the command line.

## Highlights

- **End-to-end workflow:** ingestion through delivery is orchestrated by a single CLI entry point.
- **Personalized selection:** ranking is guided by an editable user profile, not just publication recency.
- **Structured LLM responses:** Pydantic response schemas are used for summaries, rankings, and email content.
- **Persistent, deduplicated storage:** SQLAlchemy models and a PostgreSQL repository preserve articles and generated digests between runs.
- **Resilient Gemini calls:** transient rate-limit and service errors are retried, with configured model fallbacks.
- **Container-friendly setup:** Docker support is provided for the app, with Docker Compose for a local PostgreSQL service.

## Technology

| Area | Technologies |
| --- | --- |
| Language | Python 3.12+ |
| Dependency management | [uv](https://docs.astral.sh/uv/) |
| AI generation and ranking | Google Gemini (`google-genai`), Pydantic |
| Persistence | PostgreSQL, SQLAlchemy |
| Ingestion and extraction | RSS/Atom feeds, Requests, Beautiful Soup, Markdownify, YouTube Transcript API |
| Email | Gmail SMTP over SSL |
| Containers | Docker, Docker Compose |

## Architecture

```text
main.py
└── app/daily_runner.py             Orchestrates the complete daily workflow
    ├── app/runner.py               Collects and persists new source items
    ├── app/scrapers/               OpenAI RSS, Anthropic RSS, YouTube RSS/transcripts
    ├── app/services/               Content extraction, summarization, and email delivery
    ├── app/agent/                   Gemini client and structured AI agents
    ├── app/profiles/user_profile.py Personalization preferences
    └── app/database/                SQLAlchemy models, connection, and repository
```

### Data flow

```text
Source feeds and channels
        ↓
Collect recent items → PostgreSQL
        ↓
Extract article text and video transcripts
        ↓
Generate and store AI summaries
        ↓
Rank summaries for the configured reader
        ↓
Build and send a personalized email
```

## Requirements

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker with the Compose plugin, or a reachable PostgreSQL database
- A Google Gemini API key
- A Gmail account with an App Password for email delivery

The pipeline also needs internet access to retrieve feeds and source content. YouTube transcript availability depends on the video and YouTube access conditions.

## Quick start

Run these commands from the `ai-news-aggregator` project directory.

### 1. Install dependencies

```bash
uv sync
```

### 2. Configure environment variables

Create a `.env` file in the project root using the provided template:

```powershell
Copy-Item app\example.env .env
```

Or, on macOS/Linux:

```bash
cp app/example.env .env
```

Edit `.env` and set at least:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
MY_EMAIL=you@example.com
APP_PASSWORD=your_gmail_app_password
```

Do not commit `.env` or put real credentials in source control.

### 3. Start PostgreSQL

To run a local database with Docker Compose:

```bash
docker compose -f docker/docker-compose.yml up -d postgres
```

The template's PostgreSQL defaults are configured for this local setup. The app connects to `localhost:5432` unless the database environment variables or `DATABASE_URL` are changed. Tables are created automatically when the daily pipeline starts.

### 4. Run the pipeline

```bash
uv run python main.py
```

To set the source lookback period (hours) and maximum number of email items:

```bash
uv run python main.py 48 5
```

The command exits with status `0` when the digest email is sent successfully and `1` when the pipeline does not complete successfully. Progress and failures are written to the application log.

## Configuration

The recognized variables are listed in [`app/example.env`](app/example.env).

| Variable | Required | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | Yes | Authenticates Gemini requests for summarization, ranking, and email copy. |
| `MY_EMAIL` | Yes | Gmail address used as the sender and default recipient. |
| `APP_PASSWORD` | Yes | Gmail App Password used for SMTP authentication. Remove spaces if copied with formatting. |
| `DATABASE_URL` | No | Full PostgreSQL connection URL. Takes precedence over the `POSTGRES_*` settings. |
| `POSTGRES_USER` | No | PostgreSQL username; defaults to `postgres`. |
| `POSTGRES_PASSWORD` | No | PostgreSQL password; defaults to `postgres` in the local template. |
| `POSTGRES_DB` | No | Database name; defaults to `ai_news_aggregator`. |
| `POSTGRES_HOST` | No | Database host; defaults to `localhost`. |
| `POSTGRES_PORT` | No | Database port; defaults to `5432`. |
| `PROXY_USERNAME` | No | Optional Webshare proxy username for YouTube transcript access. |
| `PROXY_PASSWORD` | No | Optional Webshare proxy password; used with `PROXY_USERNAME`. |

For a remote or hosted database, set `DATABASE_URL` and leave the individual `POSTGRES_*` values unused. Keep credentials private and use a database password appropriate to the environment.

### Customize sources and personalization

- Edit `YOUTUBE_CHANNELS` in [`app/config.py`](app/config.py) to select the YouTube channels to monitor.
- Edit `USER_PROFILE` in [`app/profiles/user_profile.py`](app/profiles/user_profile.py) to tailor the reader name, interests, expertise, and ranking preferences.
- The OpenAI RSS feed and Anthropic feed URLs are currently defined in their respective scraper modules under `app/scrapers/`.

## Docker

The root `Dockerfile` builds the Python application image and uses `main.py` as its default command. The Compose file at [`docker/docker-compose.yml`](docker/docker-compose.yml) starts PostgreSQL only; it does not define an application service.

Build the application image from the project directory:

```bash
docker build -t ai-news-aggregator .
```

When running the application in a container, provide the required environment variables and configure `POSTGRES_HOST` to a database hostname reachable from that container (for example, the Compose PostgreSQL service name when both containers share a Docker network).

## Project layout

```text
.
├── app/
│   ├── agent/          Gemini client and digest, curator, and email agents
│   ├── database/       SQLAlchemy models, connection, and repository
│   ├── profiles/       Reader profile for personalization
│   ├── scrapers/       OpenAI, Anthropic, and YouTube source collectors
│   ├── services/       Extraction, processing, and email workflows
│   ├── config.py       Configured YouTube channels
│   ├── daily_runner.py Full pipeline orchestration
│   ├── example.env     Environment-variable template
│   └── runner.py       Feed collection and persistence
├── docker/
│   └── docker-compose.yml
├── Dockerfile
├── main.py             CLI entry point
├── pyproject.toml
└── uv.lock
```

## Operational notes

- The runner is designed to be invoked on a schedule, but the repository does not include a built-in scheduler. Use an operating-system scheduler or deployment scheduler to run it daily.
- A run may require Gemini API usage and can send an email; configure credentials and review the selected profile and recipient before running.
- Feed formats, source websites, transcript permissions, and third-party API limits can affect what content is available.
- The Docker Compose PostgreSQL defaults are intended for local development. Set secure credentials and restrict network exposure for any non-local deployment.

## License

No license file is currently included in this repository. Contact the repository owner before redistributing or reusing the project.
