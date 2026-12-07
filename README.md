# Idea Graveyard Validator

A Flask-based 15-page SaaS demo for submitting, comparing, and validating startup ideas.

## Run locally

```powershell
cd C:\Users\naila\OneDrive\Desktop\idea-graveyard-validator
py -m pip install -r requirements.txt
py app.py
```

Open `http://127.0.0.1:5000`.

## Pages

- `/` - Homepage
- `/register` - Registration
- `/login` - Login
- `/dashboard` - User dashboard
- `/submit-idea` - 10-question idea form
- `/validator` - Validation explanation
- `/validation-report` - Demo validation report
- `/graveyard` - Failed startup directory
- `/failure-analysis` - Common failure reasons
- `/competitor-analysis` - Competitor table
- `/market-research` - Market research workspace
- `/idea-comparison` - Idea comparison
- `/saved-ideas` - Saved idea list
- `/notifications` - Notifications

## Prototype data and external integrations

This project does not contain or require a traditional database. Until a remote workflow is connected, ideas and saved status are kept in Flask's signed browser session cookie; this is temporary prototype storage, not secure or durable production storage. The registration/login pages are also demo-only and do not authenticate or store accounts. Passwords are not retained.

Configure environment variables before starting Flask:

```powershell
$env:GEMINI_API_KEY="your-key"
$env:GOOGLE_FORM_URL="https://docs.google.com/forms/d/e/..."
$env:GOOGLE_SHEETS_URL="https://docs.google.com/spreadsheets/d/..."
$env:N8N_WEBHOOK_URL="https://your-n8n-instance/webhook/..."
$env:GRAVEYARD_SHEET_URL="https://docs.google.com/spreadsheets/d/..."
$env:IGV_SECRET_KEY="generate-a-long-random-value"
```

Do not commit `.env` files or API keys.

### Smart Idea Graveyard

The existing `/submit-idea` flow identifies an idea category, extracts keywords,
matches relevant records from the built-in 30-startup demo dataset, and adds a
separate 100-point validation score to the session report.

Create a Google Sheet and add a tab named exactly `Graveyard Database`. Set
`GRAVEYARD_SHEET_URL` to the sheet URL before starting Flask. The app reads public
CSV export data from that tab; private sheets still require a tested server-side
credential approach and are not enabled by the demo mode.

The graveyard columns should be:
`Startup ID`, `Company Name`, `Industry Category`, `Business Description`,
`Original Business Model`, `Target Audience`, `Reported Failure Reason`,
`Failure Year`, `Country`, `Source URL`, and `Relevant Keywords`.

Set `GEMINI_API_KEY` to let Flask request Gemini directly from the server. No key
is stored in frontend code. Gemini response output, if returned, is shown as
AI-generated recommendations and clearly separated from sourced graveyard facts.
If the key or request is unavailable, the report remains in demo mode.

### Integration workflow

1. Create a Google Form with the 10 fields used by `/submit-idea`.
2. Link form responses to a Google Sheet.
3. Set `GOOGLE_FORM_URL` and `GOOGLE_SHEETS_URL`. These URLs are displayed as configuration only; the Flask app does not directly write to Sheets or submit answers to Google Forms.
4. Create and test an n8n webhook that accepts JSON POST requests. Set `N8N_WEBHOOK_URL`; Flask then forwards each submitted idea to that URL.
5. In n8n, validate the payload, append it to the Google Sheet, call Gemini using credentials held in n8n, and save the report result.
6. Configure a separate, authenticated result-delivery/read path before showing completed reports in this app. A successful webhook response only confirms webhook acceptance, not that Sheets or Gemini finished successfully.

The app does not call Gemini directly. Merely setting `GEMINI_API_KEY` does not enable AI analysis; reports show "not analyzed" until a real, tested report flow is integrated. Never put API keys in source code or commit them to GitHub. Set `IGV_SECRET_KEY` to a long random value outside local development.

Check `/api/integrations` for configuration-presence flags. These flags do not test connectivity.
