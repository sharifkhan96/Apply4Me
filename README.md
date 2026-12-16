# Apply4Me

**You show up. We fill the forms.**

Apply4Me applies to events for you. Fill in your profile once: name, email, date of birth, student or job details, links, CV.
After that, tell Apply4Me which event you want, by pasting the link, typing its name, or just saying
*"hey, apply for me to the AI Tinkerers meetup"*. It finds the registration form, fills it with your details and submits it.

> Status: working MVP. It runs locally with a Django API, a React web app, Postgres, a headless Chrome for JavaScript-heavy
> sites, and an open-source AI assistant (via Ollama) that runs on your own machine.

Built by **Sharif Danish**, [Sharifdanish75@outlook.com](mailto:Sharifdanish75@outlook.com).

![Apply4Me home](docs/screenshots/02-home.jpg)

---

## Why I built this

Two frustrating moments.

**1. I was tired of typing the same things again and again.** Every event, meetup and hackathon asked for the same details:
first name, last name, email, phone, date of birth, university, year of study, LinkedIn, CV. Same form, different website,
every single time.

**2. I missed out by eight minutes.** I wanted to apply for a bike project in the UK. Applications opened at **11:00 am on the 1st
and the 15th** of the month, and only then. I applied at **11:08 am**, and everything was already gone. Eight minutes
late, and the spots had been taken.

So I decided to automate it. Apply4Me fills in my details for me, and I can **schedule** an application for the exact
minute registration opens. It applies at 11:00:00, not 11:08, and emails me when it's done.

---

## Who it's for

People who go to a lot of events and type the same twelve answers into every registration form:

- **Students** going to hackathons, career fairs, meetups and university events
- **Founders and early-career professionals** working the conference and networking circuit
- **Community regulars** who RSVP to several Luma, Eventbrite, Meetup or Google Forms events every week

## What it does

| | Feature | What it means for you |
|---|---|---|
| 🗣️ | **One command bar: text, link or voice** | Paste a URL, type *"make an application for HackZurich"*, or press the mic and say it. Commands in plain language are understood. |
| 🔎 | **Find events by name** | No link? Apply4Me searches the web and shows likely event pages first (Luma, Eventbrite, Google Forms, …). You pick one with a single click, so it never applies to the wrong event. |
| 🧾 | **Profile, filled once** | Identity, contact, date of birth, location, student or work status, university and year, degree, links, bio, dietary needs, T-shirt size, emergency contact and your CV. |
| 🧠 | **Smart field matching** | Understands "Surname", "Family name" and `lname` all mean last name. Picks the right radio or dropdown option (for example "2" becomes "2nd year", and "Student" becomes "I'm a student"). Attaches your CV to resume upload fields. |
| 💬 | **Saved answers library** | Answer "Why do you want to attend?" once and tick *Remember*. Similar questions get it automatically next time. Templates such as `{event_title}` and `{university}` personalise each answer. |
| ✅ | **Review first, or full auto** | By default you see a review sheet showing where each answer came from (*From profile*, *Saved answer*, *Your answer*). Turn on **Auto-submit** and complete forms go out immediately. |
| 🛡️ | **Never auto-consents** | Terms, privacy and code-of-conduct checkboxes always need your explicit "yes" the first time. |
| 🌐 | **Works across form types** | Google Forms (direct), plain HTML forms (direct), and Microsoft Forms, Luma, Tally, Typeform and other JavaScript sites through a real headless browser. |
| 🔖 | **Autofill bookmarklet** | For sites that need a login or show a CAPTCHA: one click fills the form in *your* browser, highlights what's missing, and you press submit. |
| ⏰ | **Scheduled auto-apply** | Pick a date and time (for example, when registration opens) and forget about it. Apply4Me checks the form now so you can answer anything missing early. At that moment it opens the page fresh, applies, retries for an hour if the form isn't live yet, and **emails you the result**: "You're in", "One answer needed" or "Couldn't apply". You can reschedule, cancel, or apply now instead. |
| 🤖 | **Open-source AI assistant** | A chat panel on every page, powered by an open model (Qwen, Llama, …) through [Ollama](https://ollama.com) on your own machine. Nothing is sent to a cloud AI. It **asks you questions** to complete your profile and saves your answers, **answers your questions** about your applications and alerts, applies when you paste a link, and can set reminders. |
| ✍️ | **Draft with AI** | One click drafts an answer to "Why do you want to attend?" from your own bio and studies. It never invents achievements, and you always review it. |
| 🔔 | **Release alerts** | "Registration opens on the 1st and 15th at 11:00" becomes an email at that exact minute (or a few minutes early), every time, with the link. One-off, weekly or monthly. |
| ✈️ | **Flight deal watch** | Watch a route with flexible dates (±3 days) and nearby airports. Apply4Me checks prices through [Duffel](https://duffel.com), keeps a price history, and emails you when it drops below your target. |
| 🚆 | **UK train watch and split tickets** | An email when cheap Advance fares usually open (about 12 weeks ahead), plus a split-ticket finder that works out the cheapest legal combination of tickets along your route. |
| 🧳 | **Travel details** | Title, passport number and expiry, issuing country, frequent-flyer numbers, railcard and seat preference, so the bookmarklet fills passenger forms on airline and rail sites too. You pay and confirm yourself; Apply4Me never buys tickets. |
| 📚 | **Batch apply** | Paste a list of links and apply to all of them in one go. |
| 📅 | **Events timeline and calendar** | A timeline of everything you applied to, with status, notes, favourites, and a one-tap `.ics` export (with a 2-hour reminder). |
| 🔁 | **Duplicate guard** | Warns you if you've already applied to that event. |
| 📊 | **Time-saved stats** | Events applied to, fields autofilled, and a rough estimate of minutes saved. |
| 🌗 | **Light and dark themes** | Also works on mobile. |

## Screenshots

| | |
|---|---|
| ![Sign up](docs/screenshots/01-sign-up.jpg) | ![Schedule an application](docs/screenshots/03-schedule.jpg) |
| **Sign up:** one profile for every event | **Schedule:** apply at the exact minute registration opens |
| ![Applied](docs/screenshots/04-applied.jpg) | ![Scheduled](docs/screenshots/05-scheduled.jpg) |
| **Review sheet:** every answer shows where it came from | **Scheduled:** countdown, answer early, reschedule or cancel |
| ![Events timeline](docs/screenshots/06-events.jpg) | ![Assistant](docs/screenshots/09-assistant.jpg) |
| **Events timeline** with calendar export | **AI assistant:** open-source, runs locally |
| ![Travel and alerts](docs/screenshots/07-travel.jpg) | ![Profile](docs/screenshots/08-profile.jpg) |
| **Travel:** release alerts, flight deals, train split tickets (sample fares) | **Profile:** fill it once |
| ![Dark mode](docs/screenshots/11-home-dark.jpg) | ![Mobile](docs/screenshots/12-mobile.jpg) |
| **Dark mode** | **Mobile** |

*Screenshots use a demo account (Ada Lovelace) and the built-in demo event. The split-ticket example uses the
illustrative prices in `docs/sample_rail_fares_ILLUSTRATIVE.csv`, not real fares.*

## How it works

```
 "apply for me to <event>"        ┌───────────────┐
 ─────────────────────────────▶   │ Command parser │──▶ URL? ──────────────┐
       text · voice · link        └───────────────┘     name? ─▶ web search ─▶ you pick
                                                                          │
                                                                          ▼
                                   ┌──────────────────────────────────────────────┐
                                   │ Discovery                                    │
                                   │  • Google Forms  → reads the form data       │
                                   │  • HTML form     → parses fields + tokens    │
                                   │  • "Register" link → follows it              │
                                   │  • JS / MS Forms → headless Chrome scan      │
                                   │  + event title, date, place, cover (JSON-LD) │
                                   └──────────────────────────────────────────────┘
                                                      │
                                                      ▼
                         profile + saved answers ─▶ Field mapper ─▶ review sheet ─▶ submit
                                                                       (or auto)        │
                                                                                         ▼
                                                                 history · calendar · stats
```

## Tech stack

- **Backend:** Python 3.12+, Django 6, Django REST Framework (token auth), Requests and BeautifulSoup, Playwright (headless Chromium)
- **AI:** open-source models (Qwen 2.5, Llama 3, …) served locally by Ollama. No closed or cloud model.
- **Travel data:** Duffel API (flights), UK rail fares imported from the Rail Data Marketplace
- **Frontend:** React 19, React Router 7, Vite, lucide icons, handcrafted CSS (Instrument Serif and Inter)
- **Database:** PostgreSQL 16 (Docker)

```
Apply4Me/
├── docker-compose.yml          Postgres on port 5440 (scheduler: manage.py run_scheduler)
├── backend/                    Django project (venv in backend/.venv)
│   ├── accounts/               users, profile (incl. travel details), saved answers, CV upload
│   ├── assistant/              open-source LLM chat (Ollama), profile interview, answer drafting
│   ├── travel/                 release alerts, flight deal watch (Duffel), UK rail split tickets
│   └── applications/
│       ├── engine/             command · search · discover · mapper · submit · browser · service
│       ├── assets/             field scanner shared by headless Chrome and the bookmarklet
│       └── templates/demo/     built-in demo event for safe testing
├── frontend/                   React app (Vite, port 5180)
└── docs/                       MARKET_RESEARCH.md · screenshots/ · sample fares
```

## Run it locally

Prerequisites: Python 3.12+, Node 20+, Docker.

```bash
# 1. Database
docker compose up -d

# 2. Backend
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/playwright install chromium        # the browser engine for JS-heavy sites
cp .env.example .env                         # then set DJANGO_SECRET_KEY
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver 8020

# 3. Scheduler: scheduled applications, release alerts, deal checks, emails (new terminal)
cd backend && .venv/bin/python manage.py run_scheduler
#    or from cron, every minute:  .venv/bin/python manage.py run_scheduler --once

# 4. (Optional) AI assistant: install Ollama from https://ollama.com, then
ollama pull qwen2.5:7b                        # or any open model; set OLLAMA_MODEL to match

# 5. Frontend (new terminal)
cd frontend
npm install
cp .env.example .env
npm run dev                                   # http://localhost:5180
```

Open http://localhost:5180, create an account, fill in your profile, then click **Try the demo event**.

Run the tests (these include live end-to-end runs against the demo event, through plain HTTP and through the real browser):

```bash
cd backend && .venv/bin/python manage.py test
```

### Configuration (`backend/.env`)

| Variable | Default | Purpose |
|---|---|---|
| `POSTGRES_*` | `apply4me` / port `5440` | Database connection |
| `APPLY_USE_BROWSER` | `true` | Use headless Chrome for JavaScript sites and Microsoft Forms |
| `SEARCH_API_KEY` | empty | [Brave Search API](https://api.search.brave.com) key. Without it, name search falls back to a keyless search that is often rate-limited |
| `PUBLIC_BASE_URL` | `http://localhost:8020` | Address the bookmarklet calls back to |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5180` | Frontend origin |
| `FRONTEND_URL` | `http://localhost:5180` | Where links in emails point |
| `OLLAMA_URL`, `OLLAMA_MODEL` | `http://localhost:11434`, `qwen2.5:7b` | Local open-source model for the assistant. If that model isn't installed, the first installed one is used. Without Ollama, the profile questions and apply-by-link still work |
| `DUFFEL_ACCESS_TOKEN` | empty | Flight prices. A free [Duffel](https://duffel.com) test token returns sandbox fares; a live token returns real ones |
| `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` | console | Result emails. The default prints emails in the scheduler terminal. Set SMTP details (Gmail app password, Resend, Mailgun, …) to send real ones |

## API (short version)

| Method | Path | |
|---|---|---|
| `POST` | `/api/auth/register/`, `/api/auth/login/` | Returns a token |
| `GET/PATCH` | `/api/profile/` | Profile (multipart for CV) · `GET /api/profile/cv/` downloads it privately |
| `POST` | `/api/apply/` | `{command}` returns an application, or candidate pages for a name |
| `POST` | `/api/applications/analyze/` · `/batch/` | Analyze one link or up to 10 links |
| `POST` | `/api/applications/{id}/submit/` | `{values, remember}` |
| `POST` | `/api/apply/` with `scheduled_for` | Schedule instead of applying now (ISO time) |
| `POST` | `/api/applications/{id}/prepare/` · `/reschedule/` · `/cancel/` | Answer ahead of time, change the time, or cancel |
| `GET` | `/api/applications/calendar/` · `/{id}/ics/` | Calendar export |
| `CRUD` | `/api/answers/` | Saved answers |
| `POST` | `/api/autofill/map/` | Bookmarklet endpoint (autofill key, not login token) |
| `GET/POST` | `/api/assistant/` · `/chat/` · `/reset/` | Conversation with the assistant |
| `POST` | `/api/assistant/draft/` | `{question, event_title}` returns a drafted answer |
| `CRUD` | `/api/watches/` · `POST /{id}/check/` | Release alerts, flight and train watches |
| `POST` | `/api/travel/rail/split/` | `{stations: "MAN,CRE,EUS"}` returns the cheapest split |

### UK rail fares

There is no free live UK fares API. To use the split-ticket finder, register on the
Rail Data Marketplace (see [National Rail for developers](https://www.nationalrail.co.uk/developers)), download the fares data, export it to a CSV
(`origin,destination,ticket_type,price[,railcard]`, with stations as CRS codes such as `MAN` or `EUS`) and import it:

```bash
cd backend && .venv/bin/python manage.py import_rail_fares fares.csv --replace
```

To try it out, `docs/sample_rail_fares_ILLUSTRATIVE.csv` contains a few **made-up** prices.

## Privacy and fair use

- Your profile and CV live in **your** database. CVs are served only to their owner through an authenticated endpoint.
- The bookmarklet uses a separate, rotatable key that can only map fields. It cannot read your history or change anything.
- Apply4Me fills public registration forms *on your behalf, with your own data, one event at a time*. It doesn't solve CAPTCHAs, get around logins, or mass-submit, and it shouldn't be made to. Respect each site's terms. Some platforms forbid automated sign-ups, and the bookmarklet keeps you in control for those.

## Known limits

- Forms that require a Google or Microsoft login, payment, or a CAPTCHA can't be submitted automatically. Use the bookmarklet.
- Microsoft Forms has no public submission API, so it always goes through the browser engine.
- Multi-page forms are handled in the browser engine. Over plain HTTP, only single-page forms are submitted.
- Name search needs a search API key to be reliable.
- Success detection relies on heuristics (confirmation text, redirects). Check the event's confirmation email.
- The assistant is only as smart as the local model. `qwen2.5:0.5b` is fast but basic; 7B or larger models give much better answers.
- Flight checks need a Duffel token. Amadeus's free self-service APIs, the usual alternative, shut down in July 2026.
- Rail release alerts estimate "about 12 weeks before travel". The real booking horizon varies by operator.
- Apply4Me never buys tickets. Booking sites need your payment confirmation, and many forbid automated booking.

## Roadmap ideas

- Browser extension (Chrome or Firefox) to replace the bookmarklet
- Email inbox parsing to confirm acceptance and track waitlists automatically
- Detect "registration opens on …" automatically and offer to schedule for that moment
- Watch an organizer: auto-apply the moment a new event from them goes live
- Several personas (student / work / speaker) with different answers
- Read your CV (PDF) to pre-fill the profile with the local model
- Team or club mode: register a group in one go

## Author

**Sharif Danish**, [Sharifdanish75@outlook.com](mailto:Sharifdanish75@outlook.com) · [github.com/sharifkhan96](https://github.com/sharifkhan96)

Ideas, bugs, or an event site that doesn't work? Open an issue or send me an email.
