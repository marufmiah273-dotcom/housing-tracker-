# AI Assistance Disclosure: Member 3 final stage

I used an AI assistant (Claude, made by Anthropic) for this stage of my Member 3
work on 27 November 2026. The brief says inappropriate use of AI is academic
misconduct, so this file records exactly what the AI did. Section 4 must be
completed by me. It must not be pre-written.

Earlier Member 3 work and Member 2's work have their own disclosure
(`docs/compliance/AI_ASSISTANCE.md` and the earlier Member 3 changelog). This
file covers only the final stage.

## 1. What I gave the AI

* The latest combined project ZIP and my earlier Member 3 ZIP
* The Software Engineering assessment brief (PDF)
* A written list of my Member 3 responsibilities and rules (e.g. don't rewrite other members' code, don't fabricate results)

## 2. What the AI produced

| Area | AI contribution |
|---|---|
| Audit | Compared both ZIPs file by file and chose the integration base. Found the in-app notification crash bug (`DoesNotExist`) and the other issues in `Project_Audit.md` |
| Code | Wrote `image_safety.py`, migration `0011`, the notification views and template, and the changes listed in `Changed_Files.md` |
| Tests | Wrote `test_member3_integration.py` (39 tests) and `tools/check_image_safety.py` |
| Tools | Wrote `tools/verify_member3.ps1` |
| Documents | Drafted every file in `docs/member3/` and the README changes |
| Patches | Split the work into stage patch files (plain diffs, no dates or authors) |

## 3. What the AI did NOT do

* It did **not** run Django, the Django tests, migrations or the website, because Django and PostgreSQL were not available to it.
* It **did** run: Python compilation of all files, a linter (ruff), a YAML check of the CI file, a secret scan, and 22 standalone photo checks with Pillow (all passed). See `Testing_Report.md`.
* It did not access GitHub, push, merge or create commits in the repository.
* It did not create screenshots or test results.

## 4. My own review, changes and testing (to be completed by me)

*Write this yourself after doing it. Be specific.*

* Date I ran `tools/verify_member3.ps1`, and the real result:
* Tests that failed, and what I changed to fix them:
* Code I read line by line and can explain:
* Changes I made myself (files and why):
* Pages I checked in the browser (light/dark mode, which roles):
* Anything I decided not to use from the AI's output, and why:

## 5. Reflection on using AI (for the report)

*Points to consider. Write the reflection in your own words.*

* **Benefits:** fast comparison of two versions; found a crash bug by reading code; produced a broad test suite and documentation quickly.
* **Limitations:** it couldn't run the application, so every claim needs my own testing. It wrote a migration by hand that only `makemigrations --check` can confirm. AI-written code can look right and still be wrong. The earlier Member 3 code had a bug that was never noticed because it was never run.
* **Risks:** over-trusting output; not understanding code I submit; making claims about testing that weren't true. I reduce these by running everything myself and being able to explain each file.
* **Impact on practice:** AI moves effort from typing code to reviewing, testing and verifying it.
