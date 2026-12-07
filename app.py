import os
import json
import uuid
import csv
import io
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import Flask, flash, redirect, render_template, request, session, url_for

from config import INTEGRATIONS
from graveyard_data import GRAVEYARD_STARTUPS

app = Flask(
    __name__,
    template_folder="website/css/website",
    static_folder="website",
)
app.secret_key = os.environ.get("IGV_SECRET_KEY") or os.urandom(32)


def _session_ideas():
    return session.get("ideas", [])


def _category_for_idea(industry, text):
    value = f"{industry} {text}".lower()
    mappings = [
        ("Food & Delivery", ("food", "restaurant", "meal", "grocery", "delivery", "kitchen")),
        ("E-commerce", ("ecommerce", "e-commerce", "shopping", "retail", "store", "marketplace")),
        ("Education & EdTech", ("education", "edtech", "student", "school", "university", "tutor", "learning")),
        ("Technology & Apps", ("software", "saas", "app", "technology", "mobile", "platform", "hardware")),
        ("Finance & Services", ("finance", "fintech", "payment", "loan", "bank", "crypto", "insurance")),
    ]
    for category, keywords in mappings:
        if any(keyword in value for keyword in keywords):
            return category
    return "Technology & Apps"


def _graveyard_database():
    sheet_url = INTEGRATIONS["graveyard_sheet_url"] or INTEGRATIONS["google_sheets_url"]
    if sheet_url:
        try:
            match = re.search(r"/spreadsheets/d/([a-zA-Z0-9-_]+)", sheet_url)
            if match:
                csv_url = (
                    f"https://docs.google.com/spreadsheets/d/{match.group(1)}/"
                    "gviz/tq?tqx=out:csv&sheet=Graveyard%20Database"
                )
            elif "output=csv" in sheet_url or "tqx=out:csv" in sheet_url:
                csv_url = sheet_url
            else:
                csv_url = ""
            if csv_url:
                with urlopen(csv_url, timeout=8) as response:
                    text = response.read().decode("utf-8-sig")
                reader = csv.DictReader(io.StringIO(text))
                records = []
                for row in reader:
                    if row.get("Company Name") or row.get("name"):
                        records.append({
                            "startup_id": row.get("Startup ID") or row.get("startup_id") or "",
                            "name": row.get("Company Name") or row.get("name") or "",
                            "category": row.get("Industry Category") or row.get("category") or "",
                            "description": row.get("Business Description") or row.get("description") or "",
                            "business_model": row.get("Original Business Model") or row.get("business_model") or "",
                            "target_audience": row.get("Target Audience") or row.get("target_audience") or "",
                            "failure_reason": row.get("Reported Failure Reason") or row.get("failure_reason") or "",
                            "failure_year": row.get("Failure Year") or row.get("failure_year") or "",
                            "country": row.get("Country") or row.get("country") or "",
                            "source_url": row.get("Source URL") or row.get("source_url") or "",
                            "keywords": row.get("Relevant Keywords") or row.get("keywords") or "",
                        })
                if records:
                    return records, True
        except (HTTPError, URLError, TimeoutError, csv.Error, UnicodeDecodeError):
            pass
    return GRAVEYARD_STARTUPS, False


def _extract_keywords(idea):
    stop_words = {
        "the", "and", "for", "with", "your", "that", "this", "from", "are", "was",
        "has", "have", "will", "into", "our", "their", "than", "but", "not",
    }
    text = " ".join(str(idea.get(field, "")) for field in (
        "idea_name", "business_idea", "problem", "customers", "industry",
        "revenue_model", "competitors", "difference",
    ))
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9+-]{2,}", text.lower())
    keywords = []
    for word in words:
        if word not in stop_words and word not in keywords:
            keywords.append(word)
    return keywords[:18]


def _match_graveyard(idea, category, keywords):
    records, is_live_sheet = _graveyard_database()
    matches = []
    category_records = [record for record in records if record["category"].lower() == category.lower()]
    if not category_records:
        category_records = records

    for record in category_records:
        searchable = " ".join(
            str(record.get(field, "")) for field in (
                "name", "description", "business_model", "target_audience",
                "failure_reason", "keywords", "category",
            )
        ).lower()
        overlap = sum(1 for keyword in keywords if keyword in searchable)
        category_bonus = 3 if record["category"].lower() == category.lower() else 0
        score = overlap + category_bonus
        if score >= 3:
            matches.append({"record": record, "relevance_score": score})

    matches.sort(key=lambda item: item["relevance_score"], reverse=True)
    return matches[:3], is_live_sheet


def _text_score(text, high_terms=(), medium_terms=()):
    value = str(text or "").strip().lower()
    words = len(re.findall(r"\b[a-zA-Z][a-zA-Z'-]*\b", value))
    score = 7 if words >= 8 else (5 if words >= 4 else 3)
    score += 2 if any(term in value for term in high_terms) else 0
    score += 1 if any(term in value for term in medium_terms) else 0
    return min(score, 16)


def _validation_score(idea):
    problem = _text_score(idea["problem"], ("cost", "waste", "time", "pain", "unable", "risk"), ("need", "issue"))
    customers = _text_score(idea["customers"], ("business", "students", "parents", "users"), ("age", "local", "small"))
    competition = _text_score(idea["competitors"], ("alternative", "competitor"), ("app", "service"))
    revenue = _text_score(idea["revenue_model"], ("subscription", "commission", "fee"), ("monthly", "sale", "advertising"))
    feasibility = _text_score(idea["business_idea"], ("prototype", "existing", "partner"), ("technology", "platform"))
    uniqueness = _text_score(idea["difference"], ("different", "unique", "advantage"), ("better", "faster", "cheaper"))
    market = min(14, max(7, (problem + customers) // 2))

    criteria = {
        "Market Demand": market,
        "Problem Severity": min(14, problem),
        "Target Audience": min(14, customers),
        "Competition": min(12, competition),
        "Revenue Model": min(15, revenue),
        "Feasibility": min(16, feasibility),
        "Uniqueness": min(15, uniqueness),
    }
    total = sum(criteria.values())
    explanations = {
        "Market Demand": "Based on the clarity of the described problem and intended customer group.",
        "Problem Severity": "Based on how clearly the submission explains the pain or problem.",
        "Target Audience": "Based on customer specificity and audience detail.",
        "Competition": "Based on whether alternatives or competitors were identified.",
        "Revenue Model": "Based on the specificity of the proposed earning mechanism.",
        "Feasibility": "Based on the amount of actionable detail describing the solution.",
        "Uniqueness": "Based on the clarity of the stated advantage or difference.",
    }
    return total, criteria, explanations


def _gemini_analysis(idea, matches, score, gemini_configured):
    if not gemini_configured:
        return None
    key = INTEGRATIONS["gemini_api_key"]
    model = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")
    graveyard_text = "\n".join(
        f"- {item['record']['name']}: {item['record']['description']} "
        f"Failure: {item['record']['failure_reason']} Source: {item['record']['source_url']}"
        for item in matches
    ) or "No closely related startup found."
    prompt = (
        "Analyze this startup idea as a cautious validation assistant. "
        "Separate verified historical facts from recommendations. "
        "Return valid JSON only with keys: similarities, historical_risks, "
        "mistakes_to_avoid, differences, recommendations, score_note. "
        "Use arrays of strings except score_note, which is a string.\n"
        f"Idea: {json.dumps(idea)}\n"
        f"Validation score out of 100: {score}\n"
        f"Relevant graveyard records:\n{graveyard_text}"
    )
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    try:
        req = Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urlopen(req, timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
        text = payload["candidates"][0]["content"]["parts"][0]["text"]
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        return json.loads(text)
    except (HTTPError, URLError, TimeoutError, KeyError, IndexError, json.JSONDecodeError):
        return None


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 8:
            flash("Please complete all fields and use a password of at least 8 characters.", "error")
        else:
            session["user_name"] = name
            session["user_email"] = email
            flash(
                "Demo registration complete. Account details are not stored; configure a "
                "real identity provider before using this for real accounts.",
                "success",
            )
            return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        if not email or not password:
            flash("Enter both your email and password.", "error")
        else:
            session["user_name"] = email.split("@")[0].title()
            session["user_email"] = email
            flash(
                "Demo sign-in only: credentials are not checked or stored. "
                "Configure a real identity provider before production use.",
                "success",
            )
            return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))


@app.route("/dashboard")
def dashboard():
    ideas = _session_ideas()
    return render_template(
        "dashboard.html",
        idea_count=len(ideas),
        saved_count=sum(1 for idea in ideas if idea.get("saved")),
        recent_ideas=ideas[-3:][::-1],
    )


@app.route("/submit-idea", methods=["GET", "POST"])
def submit_idea():
    if request.method == "POST":
        required_fields = [
            "idea_name", "business_idea", "problem", "customers", "industry",
            "country", "revenue_model", "investment", "competitors", "difference",
        ]
        if any(not request.form.get(field, "").strip() for field in required_fields):
            flash("Please answer all 10 questions before submitting.", "error")
        else:
            idea = {field: request.form.get(field, "").strip() for field in required_fields}
            idea["id"] = uuid.uuid4().hex
            idea["saved"] = False
            idea["report_status"] = "not_configured"
            category = _category_for_idea(idea["industry"], idea["business_idea"] + " " + idea["problem"])
            keywords = _extract_keywords(idea)
            matches, graveyard_sheet_live = _match_graveyard(idea, category, keywords)
            score, score_criteria, score_explanations = _validation_score(idea)
            ai_analysis = _gemini_analysis(
                idea,
                matches,
                score,
                bool(INTEGRATIONS["gemini_api_key"]),
            )
            idea["category"] = category
            idea["keywords"] = keywords
            idea["graveyard_matches"] = [item["record"] for item in matches]
            idea["graveyard_match_relevance"] = [
                item["relevance_score"] for item in matches
            ]
            idea["graveyard_sheet_live"] = graveyard_sheet_live
            idea["validation_score"] = score
            idea["score_criteria"] = score_criteria
            idea["score_explanations"] = score_explanations
            idea["ai_analysis"] = ai_analysis
            ideas = _session_ideas()
            ideas.append(idea)
            session["ideas"] = ideas
            session["latest_idea_id"] = idea["id"]

            webhook_url = INTEGRATIONS["n8n_webhook_url"]
            if webhook_url:
                body = json.dumps(idea).encode("utf-8")
                webhook_request = Request(
                    webhook_url,
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                try:
                    with urlopen(webhook_request, timeout=8) as response:
                        if response.status < 200 or response.status >= 300:
                            raise URLError(f"Webhook returned HTTP {response.status}")
                except (HTTPError, URLError, TimeoutError) as error:
                    ideas[-1]["report_status"] = "delivery_failed"
                    session["ideas"] = ideas
                    flash(
                        f"Idea saved in this browser session, but n8n delivery failed: {error}",
                        "error",
                    )
                    return redirect(url_for("dashboard"))
                ideas[-1]["report_status"] = "sent_to_webhook"
                session["ideas"] = ideas
                flash(
                    "Idea sent to the configured n8n webhook. Google Sheets storage and "
                    "Gemini report completion still depend on that workflow.",
                    "success",
                )
            else:
                session["ideas"] = ideas
                flash(
                    "Idea saved in this browser session only. Configure N8N_WEBHOOK_URL "
                    "for external processing and persistent Google Sheets storage.",
                    "success",
                )
            return redirect(url_for("validation_report"))
    return render_template(
        "submit_idea.html",
        google_form_url=INTEGRATIONS["google_form_url"],
        n8n_configured=bool(INTEGRATIONS["n8n_webhook_url"]),
        sheets_configured=bool(INTEGRATIONS["google_sheets_url"]),
    )


@app.route("/validator")
def validator():
    return render_template(
        "validator.html",
        gemini_configured=bool(INTEGRATIONS["gemini_api_key"]),
        n8n_configured=bool(INTEGRATIONS["n8n_webhook_url"]),
    )


@app.route("/validation-report")
def validation_report():
    latest_id = session.get("latest_idea_id")
    idea = next((item for item in _session_ideas() if item.get("id") == latest_id), None)
    return render_template(
        "validation_report.html",
        idea=idea,
        gemini_configured=bool(INTEGRATIONS["gemini_api_key"]),
        n8n_configured=bool(INTEGRATIONS["n8n_webhook_url"]),
    )


@app.route("/graveyard")
def graveyard():
    failed_startups, _ = _graveyard_database()
    failed_startups = [
        {
            "name": startup["name"],
            "industry": startup["category"],
            "year": startup["failure_year"],
            "reason": startup["failure_reason"],
        }
        for startup in failed_startups
    ]
    return render_template("graveyard.html", startups=failed_startups)


@app.route("/graveyard/<startup_slug>")
def failed_startup(startup_slug):
    records, _ = _graveyard_database()
    record = next(
        (
            item for item in records
            if re.sub(r"[^a-z0-9]+", "-", item["name"].lower()).strip("-") == startup_slug.lower()
        ),
        None,
    )
    if not record:
        return "Startup case study not found.", 404
    case = {
        "name": record["name"],
        "industry": record["category"],
        "background": record["description"],
        "idea": record["business_model"],
        "market": record["target_audience"],
        "went_wrong": record["failure_reason"],
        "failure": f"Reported closure or failure in {record['failure_year']} in {record['country']}.",
        "lessons": f"Check the documented source for the verified history: {record['source_url']}",
    }
    return render_template("failed_startup.html", case=case)


@app.route("/failure-analysis")
def failure_analysis():
    return render_template("failure_analysis.html")


@app.route("/competitor-analysis")
def competitor_analysis():
    return render_template("competitor_analysis.html")


@app.route("/market-research")
def market_research():
    return render_template("market_research.html")


@app.route("/idea-comparison")
def idea_comparison():
    return render_template("idea_comparison.html", ideas=_session_ideas())


@app.route("/saved-ideas")
def saved_ideas():
    return render_template(
        "saved_ideas.html",
        ideas=[idea for idea in _session_ideas() if idea.get("saved")],
    )


@app.route("/saved-ideas/<idea_id>/save", methods=["POST"])
def save_idea(idea_id):
    ideas = _session_ideas()
    idea = next((item for item in ideas if item.get("id") == idea_id), None)
    if not idea:
        flash("That idea is not available in this browser session.", "error")
    else:
        idea["saved"] = True
        session["ideas"] = ideas
        flash("Idea saved in this browser session.", "success")
    return redirect(url_for("dashboard"))


@app.route("/saved-ideas/<idea_id>/remove", methods=["POST"])
def remove_saved_idea(idea_id):
    ideas = _session_ideas()
    idea = next((item for item in ideas if item.get("id") == idea_id), None)
    if not idea or not idea.get("saved"):
        flash("That saved idea is not available in this browser session.", "error")
    else:
        idea["saved"] = False
        session["ideas"] = ideas
        flash("Idea removed from saved ideas.", "success")
    return redirect(url_for("saved_ideas"))


@app.route("/notifications")
def notifications():
    return render_template("notifications.html", ideas=_session_ideas())


@app.route("/api/integrations")
def integrations_status():
    return {
        "gemini_configured": bool(INTEGRATIONS["gemini_api_key"]),
        "gemini_live_analysis_enabled": bool(INTEGRATIONS["gemini_api_key"]),
        "google_form_configured": bool(INTEGRATIONS["google_form_url"]),
        "google_sheets_configured": bool(INTEGRATIONS["google_sheets_url"]),
        "graveyard_sheet_configured": bool(INTEGRATIONS["graveyard_sheet_url"]),
        "n8n_webhook_configured": bool(INTEGRATIONS["n8n_webhook_url"]),
        "note": "Configuration presence does not verify connectivity or completed automation.",
    }

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "").lower() == "true")