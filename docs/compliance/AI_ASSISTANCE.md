# AI Assistance Disclosure: Advanced Compliance and Deadline Management

I used an AI assistant (Claude, by Anthropic) while producing this part of the
group project. This file records what the AI produced and what I did myself.
Section 3 must be completed by me, from what I actually did. It must not be
pre-written.

## 1. What the AI produced

| Area | AI contribution |
|---|---|
| Project inspection | Read the existing ZIP; listed existing features and pre-existing bugs |
| Legal research | Searched official sources (legislation.gov.uk, GOV.UK, gov.scot) for Awaab's Law (England, SI 2025/1042), the Scottish Right to Repair Regulations 2002, Scotland's 2026 damp and mould regulations and GOV.UK bank holiday dates; marked routine-repair rules as demonstration only |
| Code | Drafted `deadlines.py`, `compliance.py`, `workflow.py`, `import_bank_holidays.py`, migrations 0005–0007, the dashboard and rules templates, and changes to `models.py`, `views.py`, `forms.py`, `admin.py`, `urls.py`, `settings.py` (time zone), `case_list.html`, `case_assign.html`, `case_update.html`, `base.html` (one nav link) |
| Tests | Wrote `test_deadlines.py` (30 tests, run by the AI: all passed) and `test_compliance.py` (45 tests, **not run by the AI** because Django was unavailable in its environment) |
| Documentation | Drafted this folder's README and TESTING report, and the stage-by-stage guide |
| Split into stages | Split the work into 7 patch files so each stage can be reviewed and committed separately |

The AI did not run the Django application, the Django tests or the migrations.
It did not create any commits on GitHub.

## 2. Limits I am aware of

* Legal rules were summarised from official pages on 25 November 2026. Some
  category mappings (for example Scotland "emergency" = 1 working day) are
  simplifications. They are labelled as such in the code and on the rules page.
* AI-generated code can contain mistakes. The tests and my own review are
  how I check it.

## 3. My own review, changes and testing (to be completed by me)

For each item, state what you actually did. Include dates if you have them.

* Stages I read line by line and understood:
* Changes I made to the AI's code, and why:
* Commands I ran, and their real results (copy from the terminal):
* Manual tests I carried out from TESTING.md section 4, and what happened:
* Problems I found and how I fixed them:
* Parts I would explain differently, or could not yet explain:
