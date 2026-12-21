# Optional Weekly Skills Hygiene and Library-to-Project Sync Template
# Usage:
#   pwsh -NoProfile -ExecutionPolicy Bypass -File sync_skills_updates.ps1 -ProjectsRoot "C:\path\to\projects"
param(
    [Parameter(Mandatory = $false)]
    [string]$ProjectsRoot = "",
    [int]$MaxCore = 30,
    [int]$MaxDescChars = 350
)

$OutputEncoding = [System.Text.Encoding]::UTF8

$agentsSkills = Join-Path $HOME ".agents\skills"
$coreSkills   = Join-Path $HOME ".gemini\config\skills"
$libSkills    = Join-Path $HOME ".gemini\config\skills-library"

Write-Host "=== Antigravity Skills Audit & Sync ==="

# 1. Warn on stray global duplicates in ~/.agents/skills/
if (Test-Path $agentsSkills) {
    $stray = @(Get-ChildItem -Path $agentsSkills -Directory -ErrorAction SilentlyContinue)
    if ($stray.Count -gt 0) {
        Write-Warning "Found $($stray.Count) stray skill(s) in $agentsSkills (these cause global duplication!): $($stray.Name -join ', ')"
    } else {
        Write-Host "[OK] ~/.agents/skills/ is empty (0 global duplicates)."
    }
}

# 2. Check global core ceiling
if (Test-Path $coreSkills) {
    $coreDirs = @(Get-ChildItem -Path $coreSkills -Directory -ErrorAction SilentlyContinue)
    if ($coreDirs.Count -gt $MaxCore) {
        Write-Warning "Global core has $($coreDirs.Count) skills (recommended max: $MaxCore). Move domain skills to skills-library."
    } else {
        Write-Host "[OK] Global core: $($coreDirs.Count) / $MaxCore skills."
    }
}

# 3. Sync newer skills from skills-library -> matching project .agents/skills/
$synced = 0
if ($ProjectsRoot -and (Test-Path $libSkills) -and (Test-Path $ProjectsRoot)) {
    $libMap = @{}
    Get-ChildItem -Path $libSkills -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        $md = Join-Path $_.FullName "SKILL.md"
        if (Test-Path $md) {
            $libMap[$_.Name] = @{ Dir = $_.FullName; MTime = (Get-Item $md).LastWriteTimeUtc }
        }
    }
    Get-ChildItem -Path $ProjectsRoot -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        $projSkills = Join-Path $_.FullName ".agents\skills"
        if (-not (Test-Path $projSkills)) { return }
        Get-ChildItem -Path $projSkills -Directory -ErrorAction SilentlyContinue | ForEach-Object {
            if (-not $libMap.ContainsKey($_.Name)) { return }
            $projMd = Join-Path $_.FullName "SKILL.md"
            if (-not (Test-Path $projMd)) { return }
            $projMTime = (Get-Item $projMd).LastWriteTimeUtc
            if ($libMap[$_.Name].MTime -gt $projMTime.AddSeconds(2)) {
                Copy-Item -Path (Join-Path $libMap[$_.Name].Dir "*") -Destination $_.FullName -Recurse -Force
                $synced++
            }
        }
    }
    Write-Host "[OK] Synced $synced updated skill folder(s) from skills-library to projects."
} elseif (-not $ProjectsRoot) {
    Write-Host "[INFO] -ProjectsRoot not set; skipping library-to-project sync."
}

# 4. Flag bloated SKILL.md descriptions (> $MaxDescChars chars)
$bloated = @()
foreach ($root in @($coreSkills, $libSkills)) {
    if (-not (Test-Path $root)) { continue }
    Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue | ForEach-Object {
        $md = Join-Path $_.FullName "SKILL.md"
        if (-not (Test-Path $md)) { return }
        $raw = Get-Content -Path $md -Raw -Encoding UTF8
        if ($raw -match "(?s)^---\r?\n(.*?)\r?\n---") {
            $fm = $matches[1]
            if ($fm -match "(?ms)^description:\s*(.+?)(?=\r?\n[a-zA-Z_-]+:|\z)") {
                $desc = ($matches[1].Trim().Trim('"','''') -replace '\s+', ' ')
                if ($desc.Length -gt $MaxDescChars) {
                    $bloated += "$($_.Name) ($($desc.Length) chars)"
                }
            }
        }
    }
}
if ($bloated.Count -gt 0) {
    Write-Warning "Long descriptions (>$MaxDescChars chars): $($bloated -join '; ')"
} else {
    Write-Host "[OK] All Core/Library SKILL.md descriptions are <= $MaxDescChars chars."
}
