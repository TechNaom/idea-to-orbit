# Idea to Orbit installer for Windows (PowerShell 5.1 or 7), for any Claude Code surface
# (terminal, VS Code, desktop) where `/plugin install` is not available. Copies the skills, the
# agent files and the /orbit command into your Claude config folder and registers the plugin's hooks
# (hooks/hooks.json: session start, the command guard, saved state, session lessons).
#
#   .\install.ps1               install, or update to this copy (safe to run again)
#   .\install.ps1 --uninstall   remove exactly what it added; your own settings stay
#
# Config folder: $env:CLAUDE_CONFIG_DIR if set, else ~\.claude. Nothing is changed unless every
# check passes first.

# No param block: Windows PowerShell 5.1 does not bind "--uninstall" to a named parameter, it lands in $args.
$Mode = if (($args -contains "--uninstall") -or ($args -contains "-Uninstall")) { "--uninstall" } else { "install" }
$ErrorActionPreference = "Stop"

$src = $PSScriptRoot
$cfg = if ($env:CLAUDE_CONFIG_DIR) { $env:CLAUDE_CONFIG_DIR } else { Join-Path $HOME ".claude" }
$home2 = Join-Path $cfg "idea-to-orbit"
$skillsDir = Join-Path $cfg "skills"
$settingsPath = Join-Path $cfg "settings.json"
$marker = ".idea-to-orbit"                          # a file in every skill folder this installer put there
# The statusMessage that identifies each of our hooks. The first is also the mark of installs before the others came.
$MARKS = @{
    "session-start"   = "Idea to Orbit: reading the product state"
    "pre-tool-guard"  = "Idea to Orbit: checking the command"
    "save-state"      = "Idea to Orbit: saving the product state"
    "collect-lessons" = "Idea to Orbit: collecting lessons"
}
# The hooks come from hooks/hooks.json, so this script can never offer fewer than the plugin.
$hooksText = [System.IO.File]::ReadAllText((Join-Path (Join-Path $src "hooks") "hooks.json"))
$events = @((ConvertFrom-Json -InputObject $hooksText).hooks.PSObject.Properties | ForEach-Object { $_.Name })

function Stop-Install([string]$Message) { [Console]::Error.WriteLine("Stopped: $Message"); exit 1 }

# Read settings.json and check its shape; stop before any change if it is not what Claude Code expects.
function Read-Settings {
    if (-not (Test-Path $settingsPath)) { return $null }
    $text = [System.IO.File]::ReadAllText($settingsPath)   # strips a UTF-8 byte order mark
    if (-not $text.Trim()) { return (New-Object PSObject) }
    try { $s = ConvertFrom-Json -InputObject $text } catch { Stop-Install "$settingsPath is not valid JSON. Fix it first; nothing was changed." }
    $shape = "$settingsPath does not have the shape Claude Code expects (an object, with 'hooks' an object and each of $($events -join ', ') in it a list). Fix it first; nothing was changed."
    if (-not ($s -is [System.Management.Automation.PSCustomObject])) { Stop-Install $shape }
    $h = $s.PSObject.Properties["hooks"]
    if ($h) {
        if (-not ($h.Value -is [System.Management.Automation.PSCustomObject])) { Stop-Install $shape }
        foreach ($event in $events) {
            $e = $h.Value.PSObject.Properties[$event]
            if ($e -and -not ($e.Value -is [System.Array])) { Stop-Install $shape }
        }
    }
    return $s
}

# Add or remove our hooks; every other setting is kept as it is.
# add: $Arg is our folder, and the keys it had to create are returned.
# remove: $Arg lists the keys the installer created; only those are removed again, and only if empty.
function Update-Settings([string]$Action, [string]$Arg) {
    $s = Read-Settings
    if ($null -eq $s) {
        if ($Action -eq "remove") { return "" }
        $s = New-Object PSObject
    }
    $before = ConvertTo-Json -InputObject $s -Depth 32 -Compress
    $created = @()
    $mine = if ($Action -eq "remove") { @($Arg -split "\s+" | Where-Object { $_ }) } else { @() }
    if (-not $s.PSObject.Properties["hooks"]) { $s | Add-Member hooks (New-Object PSObject); $created += "hooks" }
    $wanted = (ConvertFrom-Json -InputObject ($hooksText.Replace('${CLAUDE_PLUGIN_ROOT}', $Arg))).hooks
    foreach ($event in $events) {
        $had = [bool]$s.hooks.PSObject.Properties[$event]
        if (-not $had) { $created += $event }
        $groups = @()
        if ($had) {
            foreach ($g in @($s.hooks.$event)) {
                if ($g.PSObject.Properties["hooks"] -and $g.hooks -is [System.Array]) {
                    $all = @($g.hooks)
                    $kept = @($all | Where-Object { -not ($_.PSObject.Properties["statusMessage"] -and $MARKS.Values -contains $_.statusMessage) })
                    if ($kept.Count -eq 0 -and $all.Count -gt 0) { continue }   # the group held nothing but ours
                    $g.hooks = $kept
                }
                $groups += $g
            }
        }
        if ($Action -eq "add") {
            foreach ($g in @($wanted.$event)) {
                foreach ($h in @($g.hooks)) { $h | Add-Member statusMessage $MARKS[($h.command -split " ")[-1]] }
                $groups += $g
            }
        }
        if ($Action -eq "remove" -and (-not $had -or ($groups.Count -eq 0 -and $mine -contains $event))) {
            $s.hooks.PSObject.Properties.Remove($event)
        } elseif ($had) {
            $s.hooks.$event = [object[]]$groups   # in place, so the owner's order of keys stays
        } else {
            $s.hooks | Add-Member $event ([object[]]$groups)
        }
    }
    if (@($s.hooks.PSObject.Properties).Count -eq 0 -and $Action -eq "remove" -and $mine -contains "hooks") {
        $s.PSObject.Properties.Remove("hooks")
    }
    $result = ($created -join " ")
    if ((ConvertTo-Json -InputObject $s -Depth 32 -Compress) -eq $before) { return $result }
    New-Item -ItemType Directory -Force $cfg | Out-Null
    $json = ConvertTo-Json -InputObject $s -Depth 32
    [System.IO.File]::WriteAllText($settingsPath, $json + "`n", (New-Object System.Text.UTF8Encoding($false)))
    return $result
}

$skills = @(Get-ChildItem (Join-Path $src "skills") -Directory | ForEach-Object { $_.Name })

# Every check before any change.
$null = Read-Settings
$cmdPath = Join-Path (Join-Path $cfg "commands") "orbit.md"
$ourCmd = Join-Path $home2 "orbit.md"
function Test-SameFile($a, $b) {
    (Test-Path $a) -and (Test-Path $b) -and ((Get-FileHash $a).Hash -eq (Get-FileHash $b).Hash)
}
# An agent file is ours if it is the same as the copy we kept (or as this version's file).
$agentsDir = Join-Path $cfg "agents"
$ourAgents = Join-Path $home2 "agents"
$srcAgents = Join-Path $src "agents"
$agents = @(Get-ChildItem $srcAgents -Filter "*.md" | ForEach-Object { $_.Name })
function Test-OurAgent([string]$Name) {
    $f = Join-Path $agentsDir $Name
    (Test-SameFile $f (Join-Path $ourAgents $Name)) -or (Test-SameFile $f (Join-Path $srcAgents $Name))
}
function Remove-OurAgents {
    if (-not (Test-Path $ourAgents)) { return }
    foreach ($a in @(Get-ChildItem $ourAgents -Filter "*.md")) {
        $f = Join-Path $agentsDir $a.Name
        if (Test-SameFile $f $a.FullName) { Remove-Item -Force $f }
    }
}
if ($Mode -ne "--uninstall") {
    if ((Test-Path $cmdPath) -and -not (Test-SameFile $cmdPath $ourCmd) -and -not (Test-SameFile $cmdPath (Join-Path (Join-Path $src "commands") "orbit.md"))) {
        Stop-Install "$cmdPath is not from this installer (it may be yours). Rename or remove it first; nothing was changed."
    }
    foreach ($name in $agents) {
        if ((Test-Path (Join-Path $agentsDir $name)) -and -not (Test-OurAgent $name)) {
            Stop-Install "$(Join-Path $agentsDir $name) is not from this installer, or you changed it. Rename or remove it first; nothing was changed."
        }
    }
    foreach ($name in $skills) {
        $dir = Join-Path $skillsDir $name
        if ((Test-Path $dir) -and -not (Test-Path (Join-Path $dir $marker))) {
            Stop-Install "$dir is not from this installer (it may be yours). Rename or remove it first; nothing was changed."
        }
    }
}

# Skill folders of ours, from this version or an older one: they carry the marker file.
function Get-OurSkills {
    if (-not (Test-Path $skillsDir)) { return @() }
    @(Get-ChildItem $skillsDir -Directory | Where-Object { Test-Path (Join-Path $_.FullName $marker) })
}

if ($Mode -eq "--uninstall") {
    $keysFile = Join-Path $home2 "created-keys"
    $keys = if (Test-Path $keysFile) { [System.IO.File]::ReadAllText($keysFile) } else { "" }
    $null = Update-Settings "remove" $keys
    foreach ($d in Get-OurSkills) { Remove-Item -Recurse -Force $d.FullName }
    if (Test-SameFile $cmdPath $ourCmd) { Remove-Item -Force $cmdPath }
    Remove-OurAgents
    if (Test-Path $home2) { Remove-Item -Recurse -Force $home2 }
    Write-Output "Idea to Orbit removed from $cfg."
    exit 0
}

foreach ($d in @($skillsDir, (Join-Path $cfg "commands"), $agentsDir, $home2)) { New-Item -ItemType Directory -Force $d | Out-Null }
foreach ($d in Get-OurSkills) { Remove-Item -Recurse -Force $d.FullName }   # ours, from any version
foreach ($name in $skills) {
    $dest = Join-Path $skillsDir $name
    if (Test-Path $dest) { Remove-Item -Recurse -Force $dest }
    Copy-Item -Recurse (Join-Path (Join-Path $src "skills") $name) $dest
    [System.IO.File]::WriteAllText((Join-Path $dest $marker), "Installed by Idea to Orbit. Remove with install.ps1 --uninstall.`n")
}
Copy-Item -Force (Join-Path (Join-Path $src "commands") "orbit.md") $cmdPath
Copy-Item -Force (Join-Path (Join-Path $src "commands") "orbit.md") $ourCmd
Remove-OurAgents   # from any version
if (Test-Path $ourAgents) { Remove-Item -Recurse -Force $ourAgents }
Copy-Item -Recurse $srcAgents $ourAgents
foreach ($name in $agents) { Copy-Item -Force (Join-Path $srcAgents $name) (Join-Path $agentsDir $name) }
$hooks = Join-Path $home2 "hooks"
if (Test-Path $hooks) { Remove-Item -Recurse -Force $hooks }
Copy-Item -Recurse (Join-Path $src "hooks") $hooks
$created = Update-Settings "add" ($home2 -replace "\\", "/")
$keysFile = Join-Path $home2 "created-keys"
$old = if (Test-Path $keysFile) { [System.IO.File]::ReadAllText($keysFile).Trim() } else { "" }
[System.IO.File]::WriteAllText($keysFile, "$old $created`n")   # every key we ever created

Write-Output "Idea to Orbit installed in ${cfg}: $($skills.Count) skills, $($agents.Count) agents, /orbit and the hooks."
Write-Output "The command guard is on in every project: it stops commands that are hard to undo, such as a force-push, until you say yes."
Write-Output "To turn it off, set ORBIT_GUARD=off."
Write-Output "Start a new Claude Code session and type /orbit."
# The hooks run with Git Bash (shell: bash). Claude Code finds it in Program Files; anywhere else
# it needs CLAUDE_CODE_GIT_BASH_PATH, or the hooks fail with "Git Bash was not found".
$userBash = Join-Path $env:LOCALAPPDATA "Programs\Git\bin\bash.exe"
if (-not (Test-Path (Join-Path $env:ProgramFiles "Git\bin\bash.exe")) -and -not $env:CLAUDE_CODE_GIT_BASH_PATH) {
    if (Test-Path $userBash) {
        Write-Output "Git Bash is installed for your user only. So that Claude Code can run the hooks, add this to $cfg\settings.json and start a new session:"
        Write-Output ('  "env": { "CLAUDE_CODE_GIT_BASH_PATH": "' + ($userBash -replace '\\', '\\') + '" }')
    } else {
        Write-Output "Git for Windows was not found. The hooks need Git Bash, so the command guard is NOT working yet: install Git from https://git-scm.com/downloads/win."
    }
}
