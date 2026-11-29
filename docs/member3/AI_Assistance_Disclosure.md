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

* Date I ran `tools/verify_member3.ps1`, and the real result:27 Nov 2026: first ran 158 passed / 2 failed; after the fix, 160 passed. 29 Nov: GitHub Actions also 160 passed.
* Tests that failed, and what I changed to fix them:The assignment notification test (a real bug) and the photo upload test (a test bug). Later I applied the fix patch and ran it again, passed succesfully.
* Code I read line by line and can explain:I read image_safety.py and the notify_user function in notifications.py, and I can explain how those code functions.
* Changes I made myself (files and why):1.I setted up the project on my laptop: virtual environment, packages, a private .env file, and created the PostgreSQL database
2.I ran the verification script and found 2 failing tests
3.I Applied the fix and ran again until all 160 passed
4.I created test users and roles in admin, and activated the England rule set
5.I Pushed my branch on github, opened pull request #2, wrote the PR description and requested reviews
6.Lastly,I updated Testing_Report.md with the final results
* Pages I checked in the browser (light/dark mode, which roles):
Tenant (tenant1): reported a repair with a photo, saw the "Report sent" page, saw 4 notifications with titles, used Mark all as read, and got a 403 when trying to open /cases/
Housing officer (officer1): opened the case from the notification's View case link and assigned contractor1
Contractor (contractor1): opened the case from the notification and changed the status to In progress, then Completed
Manager (manager1): viewed the compliance dashboard and activated the England rule set
Admin: created the groups and users
Terminal: checked the emails were printed for each role
(light mode)
* Anything I decided not to use from the AI's output, and why: I rejected AI's idea of uploading everything in one go as it was being a bit tough for me to follow through all the steps and codes. Except this, I used all of the AI's output, but only after running the tests and checking the website myself.
## 5. Reflection on using AI (for the report)

*Points to consider. Write the reflection in your own words.*

* **Benefits:** As a begineer, AI helped to make the whole project faster by giving consized outputs and necessary codes and also debugging the run bugs.
* **Limitations:** it couldn't run the application, so every claim needs my own testing. It gave a code that had a bug and a mistake as well just where after running the tests there was 2 failed ones. lastly it also didnt know my laptop folder setups while giving me files of codes to download.
* **Risks:** risk of being the code may not work or i might have claimed tests i didnt ran as well, and also not understanding necessary codes. I reduced these risks by running all 160 tests myself and tested the website with every role.
* **Impact on practice:** Using AI changed my work because instead of searching online how to do things or even writing all the codes myself, I focused mostly on running tests and checking results as well as testing the website with each role.  