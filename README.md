# DPDP Self-Check

A public questionnaire a firm puts on its website. A visitor answers ten
questions, gets a plain-language PDF, and the firm gets the enquiry.

It is not a compliance tool and it does not pretend to be one. It tells a
business owner three things: whether the law reaches them, where they stand,
and what they are allowed to rely on for each thing they do with people's
information. Then it tells them to get advice.

## Running it

```
./run.sh
```

- `http://127.0.0.1:8000/` is the questionnaire
- `/enquiries` is the list of everyone who has completed it

Set these when you deploy:

```
DPDP_FIRM_NAME="Firm name"                     # prints on the cover
DPDP_FIRM_CONTACT="Call the team on ..."       # closing block, optional
DPDP_USER / DPDP_PASSWORD                      # protects /enquiries only
```

The questionnaire itself is public by design. Only `/enquiries` needs a
password, because that is the contact list.

## The ten questions

Ten is a hard cap. Past ten, completion falls off. Depth comes from
multi-select inside a question, not from more questions.

| | |
|---|---|
| 1 | Where the people are |
| 2 | Whether it is held digitally |
| 3 | Who decides what gets collected |
| 4 | How the information reaches them |
| 5 | What they use it for |
| 6 | What the person sees before collection |
| 7 | Whether they can change their mind |
| 8 | Whether anyone under 18 is involved |
| 9 | Whether it leaves India |
| 10 | Whether outside suppliers handle it |

Questions 4, 5, 6 and 7 together drive the lawful basis analysis. That is the
part of the report worth reading.

## The lawful basis engine

Indian law gives two routes: agreement, or one of nine situations the Act names.
There is no general legitimate-interests route and no contractual-necessity
route. Both exist in the GDPR. Neither exists here.

That gap is the single most useful thing this report tells most readers, and it
is why the tool asks *how information arrives* and *what it is used for* as
separate questions. The combination is what decides the answer:

| What arrives | What it is used for | Result |
|---|---|---|
| Handed over directly | Delivering what was asked for | Covered, for that reason only |
| Picked up automatically | Anything | Needs agreement |
| Bought or received from another company | Marketing | **No route available** |
| From staff | Workforce administration | Covered |
| Anything | Marketing, profiling, sharing, analytics | Needs agreement |

The bought-list-plus-marketing combination is the one with nowhere to go. The
report says so plainly and puts it first.

Whether agreement actually holds is a separate check, driven by questions 6 and
7. A privacy section inside terms and conditions, or withdrawal by email, means
the agreement route does not hold even where it is the right route.

## No scores

There are no marks, grades, percentages or traffic lights anywhere. A number
invites a reader to treat a self-completed form as a measurement of their
compliance, which it is not. Every output is narrative.

## Report length

Between 4 and 12 pages depending on the answers. Sections drop out when they
have nothing to say, so a small business with a clean position gets a short
document rather than a long one padded with "not applicable".

## Editing it

Everything the visitor and the reader see is in
`app/frameworks/assessment_2.0.0.yaml`. Questions, answer options, the basis
map, and the advisory notes. No Python needed.

Rules for anything written in that file:

- No section numbers in the question or body text. Citations go in `source`,
  which prints small and grey at the foot of a block.
- No "processing", "data fiduciary", "data principal", "material means".
- Short sentences. Second person.

`app/templates/report.html` is the report. `app/static/report.css` is its look.
The disclaimer appears three times: on the cover, on the results page, and in a
closing section. Keep all three.

## What this is not

It does not assess compliance, produce findings, or generate a DPIA. It is a
first conversation, in writing, that ends with a reason to call the firm.
