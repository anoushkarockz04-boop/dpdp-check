"""
Assessment engine for the public self-check.

Three jobs:

  1. does the law apply at all
  2. what is this organisation's position
  3. for each thing they do with information, what are they standing on

There is no scoring anywhere in this file, by design. A number invites the
reader to treat a self-completed form as a measurement. Everything the
report says is narrative.
"""

import glob
import os

import yaml

FRAMEWORK_DIR = os.path.join(os.path.dirname(__file__), "frameworks")


def _load(pattern):
    files = sorted(glob.glob(os.path.join(FRAMEWORK_DIR, pattern)))
    with open(files[-1], encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_assessment():
    return _load("assessment_*.yaml")


def load_framework():
    return _load("framework_dpdp_*.yaml")


# ---------------------------------------------------------------------
# 1. Does it apply
# ---------------------------------------------------------------------

def applicability(a):
    """
    A plain-language position on whether the Act reaches this organisation.
    Avoids a flat 'does not apply' anywhere the answer turns on facts the
    ten questions did not cover.
    """
    where = a.get("q1")
    storage = a.get("q2")

    if where == "not_india":
        return {
            "verdict": "Probably not, on what you have told us",
            "body": (
                "You have no operations in India and you do not sell to or advertise "
                "to anyone in India. On that basis the Indian law does not appear to "
                "reach what you do.\n\n"
                "This is worth revisiting if anything changes. Accepting payment in "
                "rupees, running ads that reach people in India, shipping to an Indian "
                "address, or building an India-specific sign-up page can each pull you "
                "back in, with no office and no staff here."),
            "continues": False,
        }

    if storage == "paper_only":
        return {
            "verdict": "Probably not, while it stays on paper",
            "body": (
                "The law covers information held in digital form, and you told us "
                "everything stays on paper and never gets typed up or scanned.\n\n"
                "This position is fragile in practice. The moment anything is "
                "photographed, scanned, entered into a spreadsheet or emailed, that "
                "copy is digital and the law applies to it. Very few organisations "
                "stay genuinely paper-only for long."),
            "continues": False,
        }

    if storage == "anonymised":
        return {
            "verdict": "It depends on how well the details are stripped out",
            "body": (
                "If information genuinely cannot be traced back to a person, the law "
                "does not apply to it. That is a real and useful position to be in.\n\n"
                "The bar is higher than most people assume. Removing names is not "
                "enough on its own. If a record can be matched back to someone by "
                "combining it with anything else you hold, or anything available "
                "elsewhere, it still counts. Worth testing properly rather than "
                "assuming, because getting it right takes the whole activity out of "
                "scope."),
            "continues": True,
        }

    if where == "in_india":
        why = ("You handle information about people in India and you hold it "
               "digitally. That is all it takes.")
    elif where == "serve_india":
        why = ("You are based outside India but you sell to or serve people in India. "
               "The law follows the people, not the office. Having no presence here "
               "makes no difference to whether it applies.")
    else:
        why = ("You are outside India but you actively aim at people here, through "
               "advertising, rupee pricing or delivery. That is enough to bring you "
               "in, with no entity and no staff in India.")

    return {"verdict": "Yes", "body": why, "continues": True}


# ---------------------------------------------------------------------
# 2. Position
# ---------------------------------------------------------------------

def position(a):
    role = a.get("q3")
    if role == "client_dec":
        return {
            "label": "You mostly act on someone else's instructions",
            "body": (
                "A client decides what gets collected and why, and you follow their "
                "written instructions. That puts you in a narrower position. Your "
                "obligations sit mainly around keeping the information secure, staying "
                "inside the instructions you were given, and helping your client when "
                "they need to respond to something.\n\n"
                "Two things break this. Making your own decisions about what to "
                "collect or what to use it for. And instructions that do not actually "
                "exist in writing. If either applies, you are in the same position as "
                "everyone else, with the full set of obligations."),
        }
    if role == "both":
        return {
            "label": "Both, depending on the work",
            "body": (
                "For some work you decide what happens to the information. For other "
                "work you follow a client's instructions. Your obligations are "
                "different in each case.\n\n"
                "The practical step is to write down which work falls into which "
                "category. Organisations that have not done this tend to find out "
                "which side an activity sits on at the worst possible moment, which is "
                "after a complaint."),
        }
    return {
        "label": "You are the one responsible",
        "body": (
            "You decide what gets collected and why, so responsibility for it sits "
            "with you. That does not move, and it does not shrink because a supplier "
            "or a cloud provider is the one actually holding the information. If they "
            "get it wrong, the responsibility is still yours."),
    }


# ---------------------------------------------------------------------
# 3. What you are standing on
# ---------------------------------------------------------------------

def lawful_basis(a, spec):
    """
    For each thing the person does with information, resolve which route in
    Indian law could cover it, and whether that route holds given how the
    information reached them and how agreement is collected.
    """
    uses = a.get("q5") or []
    sources = a.get("q4") or []
    notice = a.get("q6")
    withdrawal = a.get("q7")

    consent_sound = notice == "standalone" and withdrawal == "self_serve"
    consent_problem = (notice in ("in_terms", "link_only", "nothing")
                       or withdrawal in ("manual", "none", "unsure"))

    out = []
    for entry in spec["basis_map"]:
        if entry["use"] not in uses:
            continue

        route_id = entry["route"]
        verdict = entry["verdict"]
        flag = None

        # Bought-in details used for marketing is the one combination with no
        # route at all. Surface it hard.
        if entry.get("route_if_bought") and "bought" in sources:
            route_id = entry["route_if_bought"]
            verdict = entry.get("verdict_alt", verdict)
            flag = "no_route"

        # Automatically collected information was never handed over, so the
        # handed-it-over route cannot carry it.
        elif (entry.get("route_if_observed") and "observed" in sources
              and "given_directly" not in sources):
            route_id = entry["route_if_observed"]
            verdict = entry.get("verdict_alt", verdict)
            flag = "needs_consent"

        route = spec["routes"][route_id]
        item = {
            "use": entry["use"],
            "label": entry["label"],
            "route_id": route_id,
            "route_name": route["name"],
            "route_plain": " ".join(route["plain"].split()),
            "source": route.get("source", ""),
            "verdict": " ".join(verdict.split()),
            "watch": entry.get("watch", ""),
            "flag": flag,
            "consent_note": "",
        }

        # Where the route is agreement, whether it holds depends on how
        # agreement is collected. That is what questions 6 and 7 were for.
        if route_id == "consent":
            if consent_sound:
                item["consent_note"] = (
                    "You show a separate notice with a deliberate opt-in, and people "
                    "can turn it off themselves. That is the shape the law looks for. "
                    "What is left to check is whether the notice lists what you collect "
                    "item by item, and whether each purpose can be agreed to "
                    "separately.")
            elif consent_problem:
                item["consent_note"] = (
                    "This route depends on agreement, and your answers suggest "
                    "agreement is not currently being collected in a form that would "
                    "hold. Until that is fixed, this activity does not have anything "
                    "solid underneath it.")
                item["flag"] = item["flag"] or "consent_weak"
        out.append(item)

    return out


def basis_headline(bases):
    """One plain sentence for the top of the lawful basis section."""
    if any(b["flag"] == "no_route" for b in bases):
        return ("At least one thing you are doing has no route available under Indian "
                "law as it stands. It is set out below and is worth looking at before "
                "anything else in this report.")
    if any(b["flag"] in ("consent_weak", "needs_consent") for b in bases):
        return ("Everything you are doing has a route available. Some of it depends on "
                "agreement, and agreement is not currently being collected in a form "
                "that would hold.")
    if bases:
        return ("Each activity you told us about has a route available under Indian "
                "law. What matters from here is whether the paperwork and the "
                "mechanics match what you have described.")
    return ("You did not tell us what you use the information for, so this section "
            "cannot be completed.")


# ---------------------------------------------------------------------
# 4. Notes and next steps
# ---------------------------------------------------------------------

def _matches(answer, values):
    if isinstance(answer, list):
        return bool(set(answer) & set(values))
    return answer in values


def notes(a, spec):
    out = []
    for note in spec["notes"]:
        cond = note["when"]
        if cond.get("always"):
            out.append(note)
        elif all(_matches(a.get(qid), vals) for qid, vals in cond.items()):
            out.append(note)
    return out


def next_steps(a, bases):
    """
    Plain actions, ordered so the reader can start on Monday. No dates, no
    owners, no priority labels. Those belong in advice, and this is not advice.
    """
    steps = []

    if any(b["flag"] == "no_route" for b in bases):
        steps.append((
            "Look at the bought-in list first",
            "You are contacting people who never agreed with you to anything, and "
            "Indian law does not offer a route that covers it. Everything else on this "
            "list can wait behind it."))

    if a.get("q6") in ("in_terms", "link_only", "nothing"):
        steps.append((
            "Pull the privacy notice out of your terms and conditions",
            "It needs to stand on its own, be readable without opening anything else, "
            "and list what you collect item by item rather than by category."))

    if a.get("q7") in ("manual", "none", "unsure"):
        steps.append((
            "Build a way for people to change their mind",
            "It should sit in the same place they agreed and take about the same "
            "effort. This is one of the easiest things for anyone to check from "
            "outside, and one of the cheapest to fix."))

    if a.get("q8") in ("maybe", "yes_deliberate"):
        steps.append((
            "Find out whether anyone under 18 is using your service",
            "You cannot deal with this until you know. If they are, you need a verified "
            "parent or guardian to agree, and tracking and targeted advertising have to "
            "be switched off for those accounts."))

    if a.get("q10") in ("yes_some", "yes_no_contract"):
        steps.append((
            "List every outside company that touches this information",
            "Cloud hosting, payroll, email tools, call centres, IT support. Then get "
            "contracts in place covering security, breach notification, and deletion "
            "when you stop working together. Contract renewals take months, which is "
            "why this one starts early."))

    if a.get("q9") in ("yes_leaves", "unsure"):
        steps.append((
            "Find out which countries your information sits in",
            "Include cloud regions, group companies, and anyone abroad who can log in "
            "and see it. Nothing here has to stop today. The problem is that you would "
            "not be able to react if that changed."))

    steps.append((
        "Write down what you hold and why",
        "One line per activity: what you collect, why, how long you keep it, and who "
        "else sees it. Nothing in the law names this document. It is simply the thing "
        "every other question turns out to depend on."))

    return steps
