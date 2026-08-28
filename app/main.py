"""
DPDP Self-Check.

A public questionnaire a firm can put on its website. A visitor answers ten
questions and gets a PDF. The firm gets the enquiry.

No external API calls. Everything runs on the machine it is installed on.
"""

import base64
import datetime as dt
import io
import json
import os
import secrets

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import db, engine

BASE = os.path.dirname(__file__)
app = FastAPI(title="DPDP Self-Check")
app.mount("/static", StaticFiles(directory=os.path.join(BASE, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE, "templates"))

SPEC = engine.load_assessment()
FRAMEWORK = engine.load_framework()

# Whose name goes on the report. Set these when you deploy it.
FIRM_NAME = os.environ.get("DPDP_FIRM_NAME", "Your firm name")
FIRM_CONTACT = os.environ.get("DPDP_FIRM_CONTACT", "")

# The enquiry list at /enquiries is the only screen that needs protecting.
_ADMIN_USER = os.environ.get("DPDP_USER")
_ADMIN_PASS = os.environ.get("DPDP_PASSWORD")


@app.on_event("startup")
def _startup():
    db.init()


def _authorised(request):
    if not (_ADMIN_USER and _ADMIN_PASS):
        return True
    header = request.headers.get("authorization", "")
    if not header.startswith("Basic "):
        return False
    try:
        user, _, password = base64.b64decode(header[6:]).decode().partition(":")
    except Exception:
        return False
    return (secrets.compare_digest(user, _ADMIN_USER)
            and secrets.compare_digest(password, _ADMIN_PASS))


# ------------------------------------------------------------------ public

@app.get("/", response_class=HTMLResponse)
def form(request: Request):
    return templates.TemplateResponse(request, "intake.html", {
        "spec": SPEC, "firm_name": FIRM_NAME})


@app.post("/check")
async def submit(request: Request):
    raw = await request.form()
    answers = {}
    for q in SPEC["questions"]:
        if q["type"] == "multi":
            answers[q["id"]] = raw.getlist(q["id"])
        else:
            answers[q["id"]] = raw.get(q["id"])

    ref = f"SC-{dt.date.today():%Y%m}-{secrets.token_hex(3).upper()}"
    db.run("""INSERT INTO submissions (ref, org_name, your_name, email, sector,
              answers, version) VALUES (?,?,?,?,?,?,?)""",
           (ref, raw.get("org_name"), raw.get("your_name"), raw.get("email"),
            raw.get("sector"), json.dumps(answers), SPEC["version"]))
    return RedirectResponse(f"/result/{ref}", status_code=303)


def build_context(ref):
    sub = db.row("SELECT * FROM submissions WHERE ref = ?", (ref,))
    if not sub:
        return None
    a = db.loads(sub["answers"])
    applies = engine.applicability(a)
    bases = engine.lawful_basis(a, SPEC) if applies["continues"] else []
    return {
        "sub": sub, "answers": a, "spec": SPEC, "framework": FRAMEWORK,
        "applies": applies,
        "position": engine.position(a) if applies["continues"] else None,
        "bases": bases,
        "basis_headline": engine.basis_headline(bases),
        "notes": engine.notes(a, SPEC) if applies["continues"] else [],
        "steps": engine.next_steps(a, bases) if applies["continues"] else [],
        "firm_name": FIRM_NAME, "firm_contact": FIRM_CONTACT,
        "generated_on": dt.date.today().strftime("%d %B %Y"),
    }


@app.get("/result/{ref}", response_class=HTMLResponse)
def result(request: Request, ref: str):
    ctx = build_context(ref)
    if not ctx:
        return HTMLResponse("Not found.", status_code=404)
    ctx["request"] = request
    return templates.TemplateResponse(request, "result.html", ctx)


def render_report(ref):
    ctx = build_context(ref)
    if not ctx:
        return None
    with open(os.path.join(BASE, "static", "report.css"), encoding="utf-8") as fh:
        ctx["report_css"] = fh.read()
    return templates.get_template("report.html").render(**ctx)


@app.get("/report/{ref}.pdf")
def report_pdf(ref: str):
    html = render_report(ref)
    if html is None:
        return HTMLResponse("Not found.", status_code=404)
    sub = db.row("SELECT org_name FROM submissions WHERE ref = ?", (ref,))
    name = f"DPDP Self-Check - {sub['org_name'] or ref}.pdf".replace("/", "-")
    try:
        from weasyprint import HTML
    except Exception:
        return HTMLResponse(
            "<h1>PDF renderer not installed</h1><p>Run "
            "<code>sudo apt install libpango-1.0-0 libpangoft2-1.0-0</code>, "
            "or print this page from the browser.</p>" + html, status_code=501)
    buf = io.BytesIO()
    HTML(string=html, base_url=BASE).write_pdf(buf)
    return Response(buf.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{name}"'})


@app.get("/report/{ref}", response_class=HTMLResponse)
def report_preview(ref: str):
    html = render_report(ref)
    return HTMLResponse(html) if html else HTMLResponse("Not found.", status_code=404)


# ------------------------------------------------------------------ firm side

@app.get("/enquiries", response_class=HTMLResponse)
def enquiries(request: Request):
    if not _authorised(request):
        return Response(status_code=401, content="Authentication required.",
                        headers={"WWW-Authenticate": 'Basic realm="Enquiries"'})
    subs = db.rows("SELECT * FROM submissions ORDER BY created_at DESC LIMIT 200")
    for s in subs:
        a = db.loads(s["answers"])
        s["uses"] = len(a.get("q5") or [])
        s["flagged"] = "bought" in (a.get("q4") or []) and "marketing" in (a.get("q5") or [])
    return templates.TemplateResponse(request, "enquiries.html", {"subs": subs})
