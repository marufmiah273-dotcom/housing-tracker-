# Creates one GitHub Issue per user story (US-01 to US-43), adds labels and closes each one.
# Requires: GitHub CLI (gh), logged in with an account that has write access to the repository.
# Usage (from the project folder):
#   powershell -ExecutionPolicy Bypass -File docs\project\backlog\create_github_issues.ps1 -DryRun
#   powershell -ExecutionPolicy Bypass -File docs\project\backlog\create_github_issues.ps1
param(
    [string]$Repo = "marufmiah273-dotcom/housing-tracker-",
    [switch]$DryRun,
    [switch]$KeepOpen
)
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not $DryRun -and -not (Get-Command gh -ErrorAction SilentlyContinue)) {
    Write-Error "GitHub CLI (gh) is not installed. Install it with: winget install --id GitHub.cli"
}

$stories = @(
    @{ Id='US-01'; Title='US-01: Log in'; Priority='Must'; File='US-01.md'; Comment='Done. Delivered in commit(s) d7a2440. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-02'; Title='US-02: Read the terms and conditions'; Priority='Should'; File='US-02.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-03'; Title='US-03: Log out'; Priority='Must'; File='US-03.md'; Comment='Done. Delivered in commit(s) d7a2440. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-04'; Title='US-04: See my home page'; Priority='Should'; File='US-04.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-05'; Title='US-05: Switch between light and dark mode'; Priority='Could'; File='US-05.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-06'; Title='US-06: View my notifications'; Priority='Should'; File='US-06.md'; Comment='Done. Delivered in commit(s) 06f6ea3. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-07'; Title='US-07: Mark notifications as read and open the case'; Priority='Could'; File='US-07.md'; Comment='Done. Delivered in commit(s) 8dc869b. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-08'; Title='US-08: Manage my profile and alert settings'; Priority='Should'; File='US-08.md'; Comment='Done. Delivered in commit(s) 06f6ea3, cea9751. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-09'; Title='US-09: Report a repair'; Priority='Must'; File='US-09.md'; Comment='Done. Delivered in commit(s) d7a2440. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-10'; Title='US-10: Add a photo to my report'; Priority='Should'; File='US-10.md'; Comment='Done. Delivered in commit(s) 8dc869b. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-11'; Title='US-11: Keep my photo private'; Priority='Must'; File='US-11.md'; Comment='Done. Delivered in commit(s) 8dc869b. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-12'; Title='US-12: See an emergency warning'; Priority='Should'; File='US-12.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-13'; Title='US-13: Get a deadline as soon as I report'; Priority='Must'; File='US-13.md'; Comment='Done. Delivered in commit(s) d7a2440, 100b9ea. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-14'; Title='US-14: Be told my report was received'; Priority='Should'; File='US-14.md'; Comment='Done. Delivered in commit(s) 8dc869b. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-15'; Title='US-15: Be told when my repair moves on'; Priority='Should'; File='US-15.md'; Comment='Done. Delivered in commit(s) 8dc869b, 9469055. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-16'; Title='US-16: Track my reports'; Priority='Must'; File='US-16.md'; Comment='Done. Delivered in commit(s) 06f6ea3, cea9751. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-17'; Title='US-17: Download my report as a PDF'; Priority='Could'; File='US-17.md'; Comment='Done. Delivered in commit(s) 06f6ea3, cea9751. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-18'; Title='US-18: Rate a completed repair'; Priority='Could'; File='US-18.md'; Comment='Done. Delivered in commit(s) 06f6ea3. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-19'; Title='US-19: Save my visit details'; Priority='Could'; File='US-19.md'; Comment='Done. Delivered in commit(s) 06f6ea3, cea9751. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-20'; Title='US-20: See the cases assigned to me'; Priority='Must'; File='US-20.md'; Comment='Done. Delivered in commit(s) d7a2440, 3b2a2a8. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-21'; Title='US-21: Update the repair status'; Priority='Must'; File='US-21.md'; Comment='Done. Delivered in commit(s) d7a2440. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-22'; Title='US-22: Be told when I get a job'; Priority='Should'; File='US-22.md'; Comment='Done. Delivered in commit(s) 8dc869b, 9469055. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-23'; Title='US-23: See all repair cases'; Priority='Must'; File='US-23.md'; Comment='Done. Delivered in commit(s) d7a2440. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-24'; Title='US-24: Search the case list'; Priority='Could'; File='US-24.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-25'; Title='US-25: Assign a contractor'; Priority='Must'; File='US-25.md'; Comment='Done. Delivered in commit(s) d7a2440. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-26'; Title='US-26: Reassign a contractor'; Priority='Should'; File='US-26.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-27'; Title='US-27: Be told about new reports and progress'; Priority='Should'; File='US-27.md'; Comment='Done. Delivered in commit(s) 8dc869b. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-28'; Title='US-28: Be alerted about late work'; Priority='Should'; File='US-28.md'; Comment='Done. Delivered in commit(s) 8dc869b. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-29'; Title='US-29: Monitor compliance on a dashboard'; Priority='Must'; File='US-29.md'; Comment='Done. Delivered in commit(s) 100b9ea. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-30'; Title='US-30: Filter the dashboard'; Priority='Should'; File='US-30.md'; Comment='Done. Delivered in commit(s) 100b9ea. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-31'; Title='US-31: Export a compliance report'; Priority='Should'; File='US-31.md'; Comment='Done. Delivered in commit(s) 100b9ea, 1b04ae5. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-32'; Title='US-32: View the deadline rules'; Priority='Should'; File='US-32.md'; Comment='Done. Delivered in commit(s) 100b9ea. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-33'; Title='US-33: Choose England or Scotland rules'; Priority='Must'; File='US-33.md'; Comment='Done. Delivered in commit(s) 100b9ea. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-34'; Title='US-34: Create accounts and give roles'; Priority='Must'; File='US-34.md'; Comment='Done. Delivered in commit(s) d7a2440. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-35'; Title='US-35: See system statistics'; Priority='Could'; File='US-35.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-36'; Title='US-36: Manage cases and reports in admin'; Priority='Should'; File='US-36.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-37'; Title='US-37: Manage rule sets and deadline rules'; Priority='Should'; File='US-37.md'; Comment='Done. Delivered in commit(s) 100b9ea. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-38'; Title='US-38: Manage bank holidays'; Priority='Should'; File='US-38.md'; Comment='Done. Delivered in commit(s) 100b9ea. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-39'; Title='US-39: Import bank holidays from GOV.UK'; Priority='Could'; File='US-39.md'; Comment='Done. Delivered in commit(s) 100b9ea. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-40'; Title='US-40: Check the audit log'; Priority='Must'; File='US-40.md'; Comment='Done. Implemented in the current code; the delivering commit was not identified from commit messages. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-41'; Title='US-41: Retry failed emails'; Priority='Could'; File='US-41.md'; Comment='Done. Delivered in commit(s) 8dc869b. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-42'; Title='US-42: Run the system safely in production'; Priority='Must'; File='US-42.md'; Comment='Done. Delivered in commit(s) 8dc869b, 46ccebe, 439a246, 9e74a44. Closed retrospectively on 8 Dec 2026.' },
    @{ Id='US-43'; Title='US-43: Check every change automatically'; Priority='Should'; File='US-43.md'; Comment='Done. Delivered in commit(s) 439a246. Closed retrospectively on 8 Dec 2026.' }
)

# 1. Labels
$labels = @(
    @{ Name = "user-story";     Color = "1d76db"; Desc = "User story from USER_STORIES.md" },
    @{ Name = "MoSCoW: Must";   Color = "b60205"; Desc = "Must have" },
    @{ Name = "MoSCoW: Should"; Color = "fbca04"; Desc = "Should have" },
    @{ Name = "MoSCoW: Could";  Color = "0e8a16"; Desc = "Could have" },
    @{ Name = "retrospective";  Color = "c5def5"; Desc = "Created after delivery, from the Git history" }
)
foreach ($l in $labels) {
    if ($DryRun) { Write-Host "[dry run] label: $($l.Name)"; continue }
    gh label create $l.Name --repo $Repo --color $l.Color --description $l.Desc --force | Out-Null
}

# 2. Skip stories that already have an issue (safe to run again)
$existing = @()
if (-not $DryRun) {
    $json = gh issue list --repo $Repo --label "user-story" --state all --limit 200 --json title
    if ($json) { $existing = (($json -join "") | ConvertFrom-Json) | ForEach-Object { $_.title } }
}

# 3. Create, then close, one issue per story
$created = 0
foreach ($s in $stories) {
    if ($existing -contains $s.Title) { Write-Host "skip (exists): $($s.Title)"; continue }
    $bodyFile = Join-Path (Join-Path $here "issues") $s.File
    $prio = "MoSCoW: " + $s.Priority
    if ($DryRun) { Write-Host "[dry run] $($s.Title)  [$prio]"; continue }
    $url = gh issue create --repo $Repo --title $s.Title --body-file $bodyFile --label "user-story" --label $prio --label "retrospective"
    Write-Host "created: $url"
    if (-not $KeepOpen) {
        gh issue close $url --repo $Repo --reason completed --comment $s.Comment | Out-Null
    }
    $created++
    Start-Sleep -Milliseconds 700   # stay well under GitHub rate limits
}
Write-Host "Done. Issues created: $created"
