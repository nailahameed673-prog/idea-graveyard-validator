import os


INTEGRATIONS = {
    "gemini_api_key": os.environ.get("GEMINI_API_KEY", ""),
    "google_form_url": os.environ.get("GOOGLE_FORM_URL", ""),
    "google_sheets_url": os.environ.get("GOOGLE_SHEETS_URL", ""),
    "graveyard_sheet_url": os.environ.get("GRAVEYARD_SHEET_URL", ""),
    "n8n_webhook_url": os.environ.get("N8N_WEBHOOK_URL", ""),
}
