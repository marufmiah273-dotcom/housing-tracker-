# How to create the GitHub Issues and the Kanban board

This turns the 43 user stories into GitHub Issues with MoSCoW labels, then puts them on a GitHub Project (Kanban) board. It takes about 10 minutes.

**Be honest about this in the report.** The issues and board are created after the software was finished, as a record of the delivered backlog. Each issue says "Created retrospectively" and has a `retrospective` label.

## 1. Install and log in to the GitHub CLI (once)

```powershell
winget install --id GitHub.cli
```

Close and reopen PowerShell, then log in **with your own GitHub account** (it needs write access to the repository):

```powershell
gh auth login
```

Choose: **GitHub.com → HTTPS → Login with a web browser**, and follow the steps.

Check it worked:

```powershell
gh auth status
```

## 2. Do a dry run first (changes nothing)

From the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File docs\project\backlog\create_github_issues.ps1 -DryRun
```

You should see 5 labels and 43 lines like `[dry run] US-01: Log in  [MoSCoW: Must]`.

## 3. Create the issues

```powershell
powershell -ExecutionPolicy Bypass -File docs\project\backlog\create_github_issues.ps1
```

The script:
- creates the labels `user-story`, `MoSCoW: Must`, `MoSCoW: Should`, `MoSCoW: Could` and `retrospective`
- creates one issue per story, with the story, acceptance criteria, requirements, owner and delivering commit
- closes each issue as **completed**, with a comment naming the commit that delivered it
- skips any story that already has an issue, so it is safe to run again

To leave the issues open instead (for example, to move them across the board yourself), add `-KeepOpen`.

## 4. Make the Kanban board

1. On GitHub, open the repository, then **Projects → New project → Board**. Name it **Repair Compliance Tracker backlog**.
2. Columns: keep **Todo**, **In progress** and **Done**.
3. Click **+ Add item**, type `#`, choose the repository and add the issues. You can also open **Issues**, filter by `label:user-story`, select all, and use **Projects** to add them.
4. Closed issues go to **Done** automatically. If they don't, open the project's **Workflows** and turn on **Item closed → Done**.
5. Optional: add a **Priority** field (Must, Should, Could) and use **Group by: Priority**.

## 5. Evidence for the report

Take screenshots of:
- the **Issues** page filtered by `label:user-story` (closed)
- one issue showing its story, acceptance criteria and closing comment
- the **Project board**, grouped by priority

## If something goes wrong

| Problem | Fix |
|---------|-----|
| `gh` is not recognised | Close and reopen PowerShell after installing. |
| `HTTP 403` or `Resource not accessible` | Your account has no write access. Ask Maruf to add you as a collaborator. |
| `running scripts is disabled` | Use the `powershell -ExecutionPolicy Bypass -File ...` command shown above. |
| It stops halfway | Run it again. Stories that already have an issue are skipped. |
