# Seeds a Jira site for the BuildReady demo: a Scrum project (default key HW), and an issue with a
# build date and the sample ESP32 BOM attached. Needs FORGE_EMAIL / FORGE_API_TOKEN in .env.
# Usage: .\scripts\seed-demo-issue.ps1 -Site https://your-site.atlassian.net [-ProjectKey HW] [-DueDate 2027-03-31]
param(
  [Parameter(Mandatory = $true)][string]$Site,
  [string]$ProjectKey = "HW",
  [string]$ProjectName = "Hardware builds",
  [string]$Summary = "Flood sensor node rev B: pilot build of 25 units",
  [string]$DueDate = (Get-Date).AddMonths(3).ToString("yyyy-MM-dd"),
  [string]$Bom = (Join-Path $PSScriptRoot "..\samples\esp32-sensor-node-bom.csv")
)
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "forge-env.ps1") | Out-Null
$Site = $Site.TrimEnd('/')
$pair = [Convert]::ToBase64String([Text.Encoding]::ASCII.GetBytes("$($env:FORGE_EMAIL):$($env:FORGE_API_TOKEN)"))
$h = @{ Authorization = "Basic $pair"; Accept = "application/json" }

function Invoke-Jira($Method, $Path, $Body) {
  $req = @{ Method = $Method; Uri = "$Site$Path"; Headers = $h }
  if ($Body) { $req.Body = ($Body | ConvertTo-Json -Depth 20); $req.ContentType = "application/json" }
  Invoke-RestMethod @req
}

$me = Invoke-Jira GET "/rest/api/3/myself"

# 1. The project (company-managed Scrum, so sub-tasks are on by default).
$project = $null
try { $project = Invoke-Jira GET "/rest/api/3/project/$ProjectKey" } catch { }
if (-not $project) {
  Invoke-Jira POST "/rest/api/3/project" @{
    key = $ProjectKey; name = $ProjectName; projectTypeKey = "software"
    projectTemplateKey = "com.pyxis.greenhopper.jira:gh-simplified-scrum-classic"
    leadAccountId = $me.accountId; assigneeType = "UNASSIGNED"
  } | Out-Null
  $project = Invoke-Jira GET "/rest/api/3/project/$ProjectKey"
  Write-Host "Created project $ProjectKey ($ProjectName)"
} else { Write-Host "Project $ProjectKey already exists" }

# 2. The issue: a Task (or the first standard type) with the build date as its due date.
$types = $project.issueTypes | Where-Object { -not $_.subtask }
$type = ($types | Where-Object { $_.name -eq "Task" } | Select-Object -First 1)
if (-not $type) { $type = $types | Select-Object -First 1 }
$issue = Invoke-Jira POST "/rest/api/3/issue" @{ fields = @{
  project = @{ key = $ProjectKey }; issuetype = @{ id = $type.id }; summary = $Summary; duedate = $DueDate
  description = @{ type = "doc"; version = 1; content = @(@{ type = "paragraph"; content = @(@{ type = "text"
    text = "Pilot build for the flood sensor node. The BOM is attached; check it with BuildReady before ordering." }) }) }
} }
Write-Host "Created issue $($issue.key), due $DueDate"

# 3. Attach the BOM (multipart upload; Jira needs the no-check header).
Add-Type -AssemblyName System.Net.Http
$client = New-Object System.Net.Http.HttpClient
$client.DefaultRequestHeaders.Authorization = New-Object System.Net.Http.Headers.AuthenticationHeaderValue("Basic", $pair)
$client.DefaultRequestHeaders.Add("X-Atlassian-Token", "no-check")
$form = New-Object System.Net.Http.MultipartFormDataContent
$bytes = [System.IO.File]::ReadAllBytes((Resolve-Path $Bom))
$file = New-Object System.Net.Http.ByteArrayContent(, $bytes)
$file.Headers.ContentType = [System.Net.Http.Headers.MediaTypeHeaderValue]::Parse("text/csv")
$form.Add($file, "file", [System.IO.Path]::GetFileName($Bom))
$resp = $client.PostAsync("$Site/rest/api/3/issue/$($issue.key)/attachments", $form).Result
if (-not $resp.IsSuccessStatusCode) { throw "Attachment upload failed: $([int]$resp.StatusCode) $($resp.Content.ReadAsStringAsync().Result)" }
Write-Host "Attached $([System.IO.Path]::GetFileName($Bom))"
Write-Host "Open: $Site/browse/$($issue.key)"
