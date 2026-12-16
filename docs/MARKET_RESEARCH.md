# Apply4Me: market research

*Prepared by Sharif Danish ([Sharifdanish75@outlook.com](mailto:Sharifdanish75@outlook.com)) · December 2026 · desk research · figures are third-party estimates. Check the sources before quoting them.*

## 1. Summary

- **The problem is real and unowned.** People who attend many events retype the same details into Luma, Eventbrite,
  Google Forms, Microsoft Forms, Typeform and hand-built sign-up pages. Every tool that helps today solves one slice:
  browser autofill handles contact fields, event platforms remember you *inside their own walls*, and "auto-apply" tools
  target **job** applications, not events.
- **Nobody is focused on the event attendee.** No product we found combines one cross-platform attendee profile, a CV,
  a reusable answer library, natural-language or voice "apply for me", and an events history or calendar.
- **The adjacent markets are large.** Analysts put event management software at roughly **$10–21B in 2026**,
  depending on the firm. The job auto-apply category shows users will pay to avoid repetitive applications,
  with plans around **$40–50 per month**.
- **The biggest risks are platform pushback and big-tech autofill.** Chrome's Gemini-powered autofill launched in the US in
  Oct 2026, and general AI browser agents keep improving. Apply4Me's answer is depth: event-specific answers,
  history, calendar, a never-auto-consent policy, and working across every form type.

## 2. Market size and context

| Source | 2026 estimate | Growth outlook |
|---|---|---|
| MarkNtel Advisors | $21.4B | 16.5% CAGR to 2032 |
| MarketsandMarkets | $18.6B | 14.6% CAGR to $36.8B by 2031 |
| Grand View Research | $18.4B | to $39.6B by 2033 |
| Mordor Intelligence | $15.2B | to $24.2B by 2031 |
| The Business Research Company | $10.2B | n/a |

These figures cover the **organizer** side (software event hosts buy). The analysts treat registration as one segment
and publish no separate figure for it. Apply4Me sits on the **attendee** side, a space with no analyst category yet.
The market sizes show how much registration traffic exists, not how much revenue Apply4Me could earn.

## 3. Existing tools and their scope

### A. Built-in browser and password-manager autofill

| Tool | Scope | What it doesn't do for events |
|---|---|---|
| **Chrome Autofill + "Enhanced autofill" (Gemini)** | Fills standard fields (name, address, email, phone, card). Since Oct 28 2026 it can also suggest details pulled from Gmail, such as flight bookings and order numbers. US only, and needs Gemini in Chrome with Personal Intelligence turned on. | No CV upload, no custom questions ("why do you want to attend?"), no submission, no history across events. Privacy questions remain open. |
| **Safari / Edge / Firefox autofill** | Contact and address fields from the browser profile. | Same gaps. Weak on non-standard field names and radio or select questions. |
| **Password managers (1Password, Bitwarden, …) "identities"** | Structured identity fields filled on demand. | No event context, no answer library, no submission or tracking. |

### B. AI form-filler browser extensions

| Tool | Scope |
|---|---|
| **Magical** | AI writer, text expander and autofill extension. Moves data between forms, spreadsheets and apps. Its Edge listing claims 750k+ users. Productivity-focused, not event-focused. |
| **Autofill.ai** (Chrome) | Context-aware AI form autofill. The user stays in control of submitting. Updated Mar 2026. |
| **FormFairy, SmartFill, FillSwift, AutoForm and others** | A crowded long tail of "AI form filler" extensions. Several pitch privacy (FormFairy keeps data on the device, SmartFill sends only field labels if you opt in). Mostly generic or aimed at job applications. |

*Scope overall:* they fill the page you're on. They don't find the event, submit for you, remember which events you
applied to, or export to your calendar.

### C. Job "auto-apply" tools (the closest analogue)

| Tool | Scope | Notes |
|---|---|---|
| **Simplify (Copilot)** | Free extension that autofills job applications on applicant tracking systems such as Workday, Greenhouse and Lever. Simplify+ ($39.99/mo) adds AI resume tailoring, cover letters and custom answers. Paid auto-apply starts around $49/mo for 100 applications. | The user clicks final submit. Well regarded. |
| **LazyApply** | Volume-first auto-apply bots. | Reviewers criticise it as "spray and pray". |
| **AIApply, Jobright, Jobscan, LoopCV** | AI job search, auto-apply and resume tooling. | Mix of approve-first and fully automatic modes. |

*Lesson for Apply4Me:* this category shows people will **pay** to escape repetitive applications. It also shows
the backlash against spammy volume tools, and the reported problem of AI resume tools inventing skills users don't have.
Apply4Me should stay approve-first by default, never invent facts, and never auto-consent. It already does all three.

### D. Event platforms' own "remember me"

| Platform | Scope |
|---|---|
| **Luma, Eventbrite, Meetup, Partiful** | Signed-in users get faster RSVPs *on that platform*, with name and email remembered. |

*Gap:* each one only works inside its own platform. Hosts' custom questions (university, year, LinkedIn, motivation)
still need typing, and Google or Microsoft Forms sign-ups get no help at all.

### E. General-purpose AI browser agents

| Tool | Scope |
|---|---|
| **ChatGPT agent, Perplexity Comet, Claude in Chrome, Gemini in Chrome** | Can open a site and fill or submit a form when asked in natural language. |

*Gap:* they're general tools. You describe yourself again each time, they keep no structured attendee profile, CV
or answer library, they're slow per task, and they keep no events history. Over time they're also the strongest
long-term threat, and a possible **integration channel** (for example, Apply4Me as a profile and answer provider).

### F. Host-side prefill

**Google Forms prefilled links, Tally and Typeform hidden fields.** Organizers can prefill forms, but only for data they
already have. That doesn't help attendees.

## 4. Positioning

| | Browser autofill | AI form extensions | Job auto-apply | Event platforms | AI agents | **Apply4Me** |
|---|:-:|:-:|:-:|:-:|:-:|:-:|
| Works on any event site / form | ◐ | ✅ | ❌ | ❌ | ✅ | ✅ |
| Google + Microsoft Forms | ◐ | ◐ | ❌ | ❌ | ✅ | ✅ |
| CV attached automatically | ❌ | ◐ | ✅ | ❌ | ◐ | ✅ |
| Reusable answers to custom questions | ❌ | ◐ | ✅ (paid) | ❌ | ❌ | ✅ |
| "Apply for me to X" by name or voice | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
| Submits for you | ❌ | ❌ | ✅ | ✅ (own) | ✅ | ✅ |
| Events history + calendar | ❌ | ❌ | ◐ (jobs) | ✅ (own) | ❌ | ✅ |
| Never auto-consents | n/a | varies | varies | n/a | varies | ✅ |

◐ = partial or depends on the product.

**One-liner:** *Apply4Me is the attendee's passport: one profile, every event platform, applied in seconds.*

## 5. Target users and wedge

1. **University students** (hackathons, career fairs, society events). Many events, lots of custom questions
   (university, year, major, CV), price-sensitive, and spread by word of mouth on campus.
2. **Founders and early-career tech people.** They live on Luma, often apply to 3–10 events a week, and value speed.
3. **Later: clubs, bootcamps and accelerators** registering whole cohorts (team mode).

**Go-to-market wedge:** student societies and hackathon communities. Partner with organizers and offer
"Apply with Apply4Me" links.

## 6. Business model (hypothesis)

- **Free:** profile, CV, bookmarklet, 10 automatic applications a month.
- **Pro (~€5–8/mo, student pricing):** unlimited auto-apply, batch apply, answer templates, organizer watchlists
  ("apply as soon as a new event from X is posted").
- **Teams / campus (later):** cohort registration and admin dashboard.

The price sits well below job auto-apply tools ($40–50/mo) because events are lower-stakes and the audience is
students and early-career people. This needs testing with real users.

## 7. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Platform terms of service and bot detection (some forbid automated sign-ups; CAPTCHAs) | Approve-first default, human-speed browser runs, no CAPTCHA solving, bookmarklet keeps the human submitting. Pursue official organizer partnerships and APIs. |
| Microsoft Forms has no public submission API; internal endpoints are unsupported | Use the real browser like a person would. Fall back to the bookmarklet. |
| Big-tech autofill (Chrome + Gemini) and AI agents improve | Go deep on event-specific workflow: answers, CV, history, calendar, organizer watchlists. Integrate rather than compete. |
| Sensitive personal data (date of birth, CV) under GDPR | Self-hostable, minimal data, private CV storage, rotatable keys. Add export and delete-my-data. |
| Spam perception from organizers | Never mass-submit, one event per explicit request, duplicate guard. Offer organizers analytics and partner links. |

## 8. Update: travel and AI (December 2026)

**Travel deals: the existing tools.**

| Tool | Scope |
|---|---|
| **Google Flights, Skyscanner, Kayak** | Fare search with flexible dates and price alerts. They pay for large fare data feeds. |
| **Hopper** | Price prediction ("wait or buy") and alerts. |
| **Going** (formerly Scott's Cheap Flights) | Curated mistake-fare and deal alerts by email. |
| **Trainline (SplitSave), TrainSplit, Split My Fare** | UK rail split-ticket savings. |

**Data access changed in 2026:** Amadeus closed its free self-service APIs (keys disabled around 17 July 2026), leaving
enterprise contracts only. Duffel still offers a free test mode, with per-order fees for live bookings. UK rail fares
come through the Rail Data Marketplace after registration; there is no free live fares API.

**Apply4Me's angle:** don't out-search Skyscanner. Own **timing** (alerts at the exact release minute, price-drop emails)
and **the attendee's or traveller's saved details** (one-click passenger forms). Booking and payment stay with the user,
which avoids the terms-of-service and payment-authentication problems.

**Open-source AI:** the assistant uses local open models through Ollama, so profile data never goes to a third-party AI.
That's a privacy advantage over big-tech autofill (Chrome with Gemini) and cloud AI agents, and a story people can verify.

## 9. Sources

- [Chrome enhanced autofill with Gemini (Google blog)](https://blog.google/products-and-platforms/products/chrome/enhanced-autofill-gmail/)
- [9to5Google: Chrome autofill + Gemini, Oct 2026](https://9to5google.com/2026/10/28/chrome-autofill-gemini/)
- [Android Authority: Gemini autofill privacy](https://androidauthority.com/chrome-gemini-autofill-gmail-privacy-3728808)
- [Magical on Microsoft Edge Add-ons](https://microsoftedge.microsoft.com/addons/detail/magical-ai-writer-auto/mnclkclehoclnklignljjpkkkimlpemi)
- [Autofill.ai on Chrome Web Store](https://chromewebstore.google.com/detail/autofillai/hdgpkgjdemnphbknlndiloffnocnmfhd)
- [FormFairy on Chrome Web Store](https://chromewebstore.google.com/detail/dkiidkmfgjihgkpcmeilhfnghampmcaj)
- [Simplify: best AI auto-apply tools 2026](https://simplify.jobs/blog/best-ai-auto-apply-tools-2026)
- [Jobscan: auto-apply job tools](https://jobscan.co/blog/auto-apply-job-tools)
- [Resumly: best AI auto-apply tools](https://resumly.ai/best/best-ai-auto-apply-tools)
- [Blaze: 20 best AI job application tools](https://blaze.today/blog/ai-job-application-tools/)
- [DEV: LazyApply and Simplify alternatives](https://dev.to/codev206/top-5-lazyapply-and-simplify-alternatives-for-higher-quality-ai-applications-2026-1pki)
- [MarketsandMarkets: event management software](https://www.marketsandmarkets.com/PressReleases/event-management-software.asp)
- [Mordor Intelligence: event management software](https://mordorintelligence.com/industry-reports/event-management-software-market)
- [Grand View Research: event management software](https://www.grandviewresearch.com/industry-analysis/event-management-software-market-report)
- [MarkNtel Advisors: event management software](https://www.marknteladvisors.com/research-library/event-management-software-market-report.html)
- [The Business Research Company: event management software](https://www.thebusinessresearchcompany.com/report/event-management-software-global-market-report)
- [Microsoft Tech Community: API access to MS Forms](https://techcommunity.microsoft.com/discussions/microsoftforms/api-to-access-ms-forms/1463830)
- [PhocusWire: Amadeus shuts down self-service APIs portal](https://www.phocuswire.com/amadeus-shut-down-self-service-apis-portal-developers)
- [Amadeus self-service shutdown, July 2026 (migration guide)](https://ignav.com/docs/amadeus-self-service-shutdown)
- [Duffel: test mode](https://duffel.com/docs/api/overview/test-mode)
- [National Rail: developers / Rail Data Marketplace](https://www.nationalrail.co.uk/developers)
- [data.gov.uk: rail fares dataset](https://www.data.gov.uk/dataset/rail-fares)

*Not independently verified here: details of Luma, Eventbrite and Meetup's signed-in RSVP flows, and the
feature sets of ChatGPT agent, Perplexity Comet and Claude in Chrome. These come from general product knowledge as of 2026.*
