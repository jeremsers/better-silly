<#
.SYNOPSIS
    Orchestrateur One-Click v2.0.0 (serveurs, tests, campagnes d'audit, rapports HTML).

.DESCRIPTION
    Lance de manière modulaire et reproductible les workflows de validation v2.0.0 :
      - pytest       : Tests Sprint 1 (+ couverture) + non-régression backend (0 serveur, 0 Mo VRAM).
      - audit-cpu    : Campagne CPU (sprint1_cpu_calibration.yaml) + ouverture auto de report.html (0 Mo VRAM).
      - audit-gemma4 : Vérifie /health sur llama-server, le démarre si besoin, exécute la Passe 2
                       (sprint1_gemma4_blind_ab.yaml), ouvre report.html, puis coupe llama-server
                       UNIQUEMENT s'il a été lancé par ce script (sauf -KeepServers).
      - all          : Enchaîne pytest (fail-fast) -> audit-cpu -> audit-gemma4.
      - dry-run      : Affiche le devis de tous les profils sous audits/profiles/*.yaml (< 1 s, 0 serveur).
      - self-check   : Vérifie la résolution .env, la détection /health et le cleanup try/finally (0 Mo VRAM).

    Registre de services modulaire (prêt pour Sprints 2–4) :
      - Actif dès Sprint 1 : llama_server
      - Emplacements prêts (désactivés par défaut) : backend_api, frontend_ui, comfyui, tts

.EXAMPLE
    .\scripts\run_v2.ps1
    .\scripts\run_v2.ps1 -Mode dry-run
    .\scripts\run_v2.ps1 -Mode pytest
    .\scripts\run_v2.ps1 -Mode audit-cpu -Embedder bge_m3
    .\scripts\run_v2.ps1 -Mode audit-gemma4 -KeepServers
#>
[CmdletBinding()]
param(
    [ValidateSet("", "pytest", "boundaries", "exocortex", "e2e", "audit-cpu", "audit-gemma4", "audit-civ01", "audit-lazy01", "audit-sprint4", "audit-v21-s2", "audit-v21-s3", "audit-v21-s4", "all", "dry-run", "export-md", "handoff", "self-check")]
    [string]$Mode = "",

    [ValidateSet("mock", "bge_m3")]
    [string]$Embedder = "mock",

    [string]$Version = "v2",
    [string]$SprintDir = "",

    [switch]$KeepServers,
    [switch]$NoOpenReport,
    [int]$HealthTimeoutS = 0
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$LogDir = Join-Path $Root "data\logs"
$ProfilesDir = Join-Path $Root "audits\profiles"
$RunsDir = Join-Path $Root "audits\runs"
$ManagedServices = New-Object System.Collections.ArrayList

# ---------------------------------------------------------------------------
# Utilitaires console & lecture .env
# ---------------------------------------------------------------------------
function Write-Step([string]$Text) { Write-Host "`n==> $Text" -ForegroundColor Cyan }
function Write-Ok([string]$Text)   { Write-Host "    [OK] $Text" -ForegroundColor Green }
function Write-Warn([string]$Text) { Write-Host "    [WARN] $Text" -ForegroundColor Yellow }
function Write-Err([string]$Text)  { Write-Host "    [ERR] $Text" -ForegroundColor Red }

function Get-DotEnvMap([string]$EnvPath) {
    $map = @{}
    if (-not (Test-Path $EnvPath)) { return $map }
    foreach ($line in Get-Content $EnvPath -Encoding UTF8) {
        if ($line -match "^\s*#" -or $line -match "^\s*$") { continue }
        if ($line -match "^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$") {
            $k = $Matches[1].Trim()
            $v = $Matches[2].Trim()
            if (($v.StartsWith('"') -and $v.EndsWith('"')) -or ($v.StartsWith("'") -and $v.EndsWith("'"))) {
                $v = $v.Substring(1, $v.Length - 2)
            }
            $map[$k] = $v
        }
    }
    return $map
}

$DotEnv = Get-DotEnvMap (Join-Path $Root ".env")

function Get-EnvSetting([string]$Name, [string]$Default = "") {
    $procVal = [Environment]::GetEnvironmentVariable($Name)
    if (-not [string]::IsNullOrWhiteSpace($procVal)) { return $procVal.Trim() }
    if ($DotEnv.ContainsKey($Name) -and -not [string]::IsNullOrWhiteSpace($DotEnv[$Name])) {
        return $DotEnv[$Name].Trim()
    }
    return $Default
}

function Resolve-RepoPath([string]$RawPath) {
    if ([string]::IsNullOrWhiteSpace($RawPath)) { return "" }
    if ([System.IO.Path]::IsPathRooted($RawPath)) { return $RawPath }
    return (Join-Path $Root $RawPath)
}

function Split-ExtraArgs([string]$RawArgs) {
    if ([string]::IsNullOrWhiteSpace($RawArgs)) { return @() }
    return @([regex]::Matches($RawArgs, '"[^"]*"|\S+') | ForEach-Object { $_.Value.Trim('"') })
}

function Format-ProcessArgs([string[]]$ArgList) {
    return @($ArgList | ForEach-Object {
        if ($_ -match '\s' -and -not ($_.StartsWith('"') -and $_.EndsWith('"'))) {
            '"' + ($_ -replace '"', '\"') + '"'
        } else {
            $_
        }
    })
}

function Show-LogTail([string]$ServiceName, [int]$Lines = 25) {
    foreach ($suffix in @("err", "out")) {
        $logPath = Join-Path $LogDir "v2_$ServiceName.$suffix.log"
        if ((Test-Path $logPath) -and ((Get-Item $logPath).Length -gt 0)) {
            Write-Host "    --- v2_$ServiceName.$suffix.log (dernières lignes) ---" -ForegroundColor DarkGray
            Get-Content $logPath -Tail $Lines -Encoding UTF8 | ForEach-Object {
                Write-Host "    $_" -ForegroundColor DarkGray
            }
        }
    }
}

# ---------------------------------------------------------------------------
# Registre déclaratif des services (modulaire Sprints 1 -> 4)
# ---------------------------------------------------------------------------
function Get-ServiceRegistry {
    $llamaUrl = (Get-EnvSetting "LLAMA_SERVER_URL" "http://127.0.0.1:8080").TrimEnd("/")
    $llamaUri = [Uri]$llamaUrl
    $llamaHost = if ($llamaUri.Host) { $llamaUri.Host } else { "127.0.0.1" }
    $llamaPort = if ($llamaUri.Port -gt 0) { $llamaUri.Port } else { 8080 }
    $llamaTimeout = if ($HealthTimeoutS -gt 0) { $HealthTimeoutS } else { [int](Get-EnvSetting "LLAMA_READY_TIMEOUT_S" "180") }

    $comfyUrl = (Get-EnvSetting "COMFYUI_URL" "http://127.0.0.1:8188").TrimEnd("/")
    $comfyUri = [Uri]$comfyUrl
    $comfyPort = if ($comfyUri.Port -gt 0) { $comfyUri.Port } else { 8188 }

    return @{
        llama_server = @{
            Name        = "llama_server"
            Enabled     = $true
            Sprint      = "Sprint 1"
            HealthUrl   = "$llamaUrl/health"
            Host        = $llamaHost
            Port        = $llamaPort
            TimeoutS    = $llamaTimeout
            PollDelayS  = 2
            BuildSpec   = {
                param($Svc)
                $exeRaw = Get-EnvSetting "LLAMA_SERVER_EXE" ""
                $modelRaw = Get-EnvSetting "LLAMA_MODEL_PATH" ""
                if ([string]::IsNullOrWhiteSpace($exeRaw) -or [string]::IsNullOrWhiteSpace($modelRaw)) {
                    throw "Configuration llama-server absente dans .env : définissez LLAMA_SERVER_EXE et LLAMA_MODEL_PATH (voir .env.example)."
                }
                $exePath = Resolve-RepoPath $exeRaw
                $modelPath = Resolve-RepoPath $modelRaw
                if (-not (Test-Path $exePath)) {
                    throw "Exécutable llama-server introuvable : $exePath (vérifiez LLAMA_SERVER_EXE dans .env)."
                }
                if (-not (Test-Path $modelPath)) {
                    throw "Modèle GGUF introuvable : $modelPath (vérifiez LLAMA_MODEL_PATH dans .env)."
                }

                # Reprend exactement les arguments de ProcessLifecycleManager.command() (backend/multimodal/comfy_bridge.py)
                $ctxPerSlot = [int](Get-EnvSetting "CONTEXT_TOKENS_PER_SLOT" "12288")
                $parallel = 2
                $ctxTotal = $ctxPerSlot * $parallel
                $swaFull = (Get-EnvSetting "LLAMA_SWA_FULL" "false").ToLowerInvariant() -eq "true"
                $extra = @(Split-ExtraArgs (Get-EnvSetting "LLAMA_SERVER_EXTRA_ARGS" ""))

                $argsList = @(
                    "--model", $modelPath,
                    "--ctx-size", "$ctxTotal",
                    "--parallel", "$parallel",
                    "--n-gpu-layers", "99",
                    "--cont-batching",
                    "--cache-type-k", "q8_0",
                    "--cache-type-v", "q8_0",
                    "--host", "$($Svc.Host)",
                    "--port", "$($Svc.Port)"
                )
                if ($swaFull) { $argsList += "--swa-full" }
                if (@($extra).Count -gt 0) { $argsList += $extra }

                return @{
                    FilePath  = $exePath
                    Arguments = $argsList
                    WorkDir   = $Root
                }
            }
        }

        # --- Services E2E Playwright (FIN-01.2 — 0 Mo VRAM, moteurs mockés + arrêt garanti dans finally) ---
        e2e_mock_engines = @{
            Name       = "e2e_mock_engines"
            Enabled    = $true
            Sprint     = "v2.1 Sprint 1"
            HealthUrl  = "http://127.0.0.1:8091/health"
            Host       = "127.0.0.1"
            Port       = 8091
            TimeoutS   = 45
            PollDelayS = 1
            BuildSpec  = {
                param($Svc)
                return @{
                    FilePath  = $Python
                    Arguments = @("e2e/servers/mock_engines.py")
                    WorkDir   = (Join-Path $Root "frontend")
                }
            }
        }
        e2e_backend = @{
            Name       = "e2e_backend"
            Enabled    = $true
            Sprint     = "v2.1 Sprint 1"
            HealthUrl  = "http://127.0.0.1:8010/health"
            Host       = "127.0.0.1"
            Port       = 8010
            TimeoutS   = 90
            PollDelayS = 1
            BuildSpec  = {
                param($Svc)
                return @{
                    FilePath  = $Python
                    Arguments = @("e2e/servers/backend.py")
                    WorkDir   = (Join-Path $Root "frontend")
                }
            }
        }
        e2e_frontend = @{
            Name       = "e2e_frontend"
            Enabled    = $true
            Sprint     = "v2.1 Sprint 1"
            HealthUrl  = "http://127.0.0.1:5174"
            Host       = "127.0.0.1"
            Port       = 5174
            TimeoutS   = 60
            PollDelayS = 1
            BuildSpec  = {
                param($Svc)
                return @{
                    FilePath  = "npx.cmd"
                    Arguments = @("vite", "--port", "5174", "--strictPort", "--host", "127.0.0.1")
                    WorkDir   = (Join-Path $Root "frontend")
                }
            }
        }

        # --- Emplacements prêts pour Sprints 2, 3 et 4 (désactivés par défaut en Sprint 1) ---
        backend_api = @{
            Name       = "backend_api"
            Enabled    = $false
            Sprint     = "Sprint 2+"
            HealthUrl  = "http://127.0.0.1:8000/health"
            Host       = "127.0.0.1"
            Port       = 8000
            TimeoutS   = 60
            PollDelayS = 1
            BuildSpec  = {
                param($Svc)
                return @{
                    FilePath  = $Python
                    Arguments = @("-m", "uvicorn", "backend.main:app", "--host", "$($Svc.Host)", "--port", "$($Svc.Port)")
                    WorkDir   = $Root
                }
            }
        }
        frontend_ui = @{
            Name       = "frontend_ui"
            Enabled    = $false
            Sprint     = "Sprint 4"
            HealthUrl  = ""
            Host       = "127.0.0.1"
            Port       = 5173
            TimeoutS   = 60
            PollDelayS = 1
            BuildSpec  = {
                param($Svc)
                return @{
                    FilePath  = "npm.cmd"
                    Arguments = @("run", "dev")
                    WorkDir   = (Join-Path $Root "frontend")
                }
            }
        }
        comfyui = @{
            Name       = "comfyui"
            Enabled    = $false
            Sprint     = "Sprint 4"
            HealthUrl  = "$comfyUrl/system_stats"
            Host       = "127.0.0.1"
            Port       = $comfyPort
            TimeoutS   = 120
            PollDelayS = 2
            BuildSpec  = {
                param($Svc)
                $comfyDir = Join-Path $Root "tools\ComfyUI"
                $mainPy = Join-Path $comfyDir "main.py"
                if (-not (Test-Path $mainPy)) {
                    throw "ComfyUI introuvable : $mainPy"
                }
                return @{
                    FilePath  = $Python
                    Arguments = @("main.py", "--port", "$($Svc.Port)")
                    WorkDir   = $comfyDir
                }
            }
        }
        tts = @{
            Name       = "tts"
            Enabled    = $false
            Sprint     = "Sprint 4"
            HealthUrl  = ""
            Host       = ""
            Port       = 0
            TimeoutS   = 10
            PollDelayS = 1
            BuildSpec  = {
                param($Svc)
                $modelPath = Resolve-RepoPath (Get-EnvSetting "TTS_MODEL_PATH" "models/tts/kokoro-v1.0.onnx")
                $voicesPath = Resolve-RepoPath (Get-EnvSetting "TTS_VOICES_PATH" "models/tts/voices-v1.0.bin")
                if (-not (Test-Path $modelPath) -or -not (Test-Path $voicesPath)) {
                    throw "Assets Kokoro TTS introuvables ($modelPath / $voicesPath)."
                }
                return @{ InProcess = $true }
            }
        }
    }
}

# ---------------------------------------------------------------------------
# Primitives de gestion de services : Test / Wait / Ensure / Stop
# ---------------------------------------------------------------------------
function Test-ServiceHealth([hashtable]$Service) {
    if (-not [string]::IsNullOrWhiteSpace($Service.HealthUrl)) {
        try {
            $resp = Invoke-WebRequest -Uri $Service.HealthUrl -UseBasicParsing -TimeoutSec 3
            return ($resp.StatusCode -eq 200)
        } catch {
            return $false
        }
    }
    if ($Service.Port -gt 0) {
        return [bool](Get-NetTCPConnection -State Listen -LocalPort $Service.Port -ErrorAction SilentlyContinue)
    }
    return $true
}

function Wait-ServiceHealth([hashtable]$Service, $Proc) {
    $deadline = (Get-Date).AddSeconds([int]$Service.TimeoutS)
    while ((Get-Date) -lt $deadline) {
        if (Test-ServiceHealth $Service) { return $true }
        if ($Proc -and $Proc.HasExited) {
            Write-Err "$($Service.Name) s'est arrêté prématurément (code $($Proc.ExitCode))."
            Show-LogTail $Service.Name
            return $false
        }
        Start-Sleep -Seconds ([int]$Service.PollDelayS)
    }
    Write-Err "$($Service.Name) n'est pas prêt après $($Service.TimeoutS) s ($($Service.HealthUrl))."
    Show-LogTail $Service.Name
    return $false
}

function Ensure-Service([string]$ServiceName, [hashtable]$Registry) {
    if (-not $Registry.ContainsKey($ServiceName)) {
        throw "Service inconnu dans le registre : $ServiceName"
    }
    $svc = $Registry[$ServiceName]
    if (-not $svc.Enabled) {
        throw "Le service '$ServiceName' est réservé à $($svc.Sprint) et désactivé par défaut."
    }

    Write-Step "Vérification du service : $ServiceName ($($svc.HealthUrl))"
    if (Test-ServiceHealth $svc) {
        Write-Ok "$ServiceName répond déjà : réutilisé tel quel (ne sera PAS arrêté en fin d'exécution)."
        return $false
    }

    New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
    $spec = & $svc.BuildSpec $svc
    if ($spec.ContainsKey("InProcess") -and $spec.InProcess) {
        Write-Ok "$ServiceName vérifié (in-process CPU)."
        return $false
    }

    $outLog = Join-Path $LogDir "v2_$ServiceName.out.log"
    $errLog = Join-Path $LogDir "v2_$ServiceName.err.log"
    Write-Host "    Démarrage en arrière-plan : $($spec.FilePath)" -ForegroundColor DarkCyan
    Write-Host "    Journaux : data\logs\v2_$ServiceName.*.log" -ForegroundColor DarkGray

    $quotedArgs = Format-ProcessArgs $spec.Arguments
    $proc = Start-Process -FilePath $spec.FilePath `
        -ArgumentList $quotedArgs `
        -WorkingDirectory $spec.WorkDir `
        -RedirectStandardOutput $outLog `
        -RedirectStandardError $errLog `
        -WindowStyle Hidden `
        -PassThru

    [void]$ManagedServices.Add([pscustomobject]@{
        name    = $ServiceName
        pid     = $proc.Id
        process = $proc
    })
    Write-Host "    PID $($proc.Id) lancé — attente de /health (timeout $($svc.TimeoutS) s)..." -ForegroundColor DarkCyan

    if (-not (Wait-ServiceHealth $svc $proc)) {
        throw "Impossible de démarrer le service $ServiceName."
    }
    Write-Ok "$ServiceName prêt (PID $($proc.Id), géré par ce script)."
    return $true
}

function Stop-ManagedServices {
    if ($ManagedServices.Count -eq 0) { return }
    if ($KeepServers) {
        Write-Warn "Option -KeepServers active : les services démarrés par ce script restent actifs."
        foreach ($entry in $ManagedServices) {
            Write-Host "    - $($entry.name) (PID $($entry.pid))" -ForegroundColor Yellow
        }
        return
    }
    Write-Step "Arrêt propre des services démarrés par ce script"
    for ($i = $ManagedServices.Count - 1; $i -ge 0; $i--) {
        $entry = $ManagedServices[$i]
        if (Get-Process -Id $entry.pid -ErrorAction SilentlyContinue) {
            & cmd.exe /c "taskkill /PID $($entry.pid) /T /F >nul 2>&1"
            Write-Ok "$($entry.name) arrêté proprement (PID $($entry.pid))."
        }
    }
    $ManagedServices.Clear()
}

# ---------------------------------------------------------------------------
# Exécuteurs de modes
# ---------------------------------------------------------------------------
function Assert-Venv {
    if (-not (Test-Path $Python)) {
        throw "Environnement virtuel Python introuvable : $Python (exécutez install.ps1)."
    }
}

function Invoke-BoundariesMode {
    Assert-Venv
    $checker = Join-Path $Root "scripts\check_boundaries.py"
    if (-not (Test-Path $checker)) {
        Write-Warn "scripts/check_boundaries.py absent — vérification ignorée."
        return
    }
    Write-Step "Vérification AST des frontières monorepo (scripts/check_boundaries.py — 0 Mo VRAM)"
    & $Python $checker
    if ($LASTEXITCODE -ne 0) { throw "Violation des frontières monorepo détectée (code $LASTEXITCODE)." }
    Write-Ok "Frontières monorepo 100 % valides."
}

function Invoke-PytestMode {
    Assert-Venv
    Invoke-BoundariesMode

    $pkgTestsDir = Join-Path $Root "tests\packages"
    if (Test-Path $pkgTestsDir) {
        Write-Step "Exécution pytest — Suite packages/ monorepo (0 Mo VRAM)"
        & $Python -m pytest tests/packages/ -q
        if ($LASTEXITCODE -ne 0) { throw "Échec des tests packages/ (code $LASTEXITCODE)." }
    }

    Write-Step "Exécution pytest — Tests v2.0.0 / v2.1 (Sprints 1 à 4) avec couverture (0 Mo VRAM)"
    $v2Tests = @(
        "tests/packages/",
        "tests/test_v2_tax01_taxonomy_and_solver.py",
        "tests/test_v2_tax01_pipeline_and_transmission.py",
        "tests/test_v2_audit01_harness.py"
    )
    $civTests = @(Get-ChildItem -Path (Join-Path $Root "tests") -Filter "test_v2_civ01_*.py" -File -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object { "tests/$($_.Name)" })
    if (@($civTests).Count -gt 0) { $v2Tests += $civTests }
    $lazyTests = @(Get-ChildItem -Path (Join-Path $Root "tests") -Filter "test_v2_lazy01_*.py" -File -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object { "tests/$($_.Name)" })
    if (@($lazyTests).Count -gt 0) { $v2Tests += $lazyTests }
    $s4Tests = @(Get-ChildItem -Path (Join-Path $Root "tests") -Filter "test_v2_ui02_*.py" -File -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object { "tests/$($_.Name)" })
    $s4Tests += @(Get-ChildItem -Path (Join-Path $Root "tests") -Filter "test_v2_audit02_*.py" -File -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object { "tests/$($_.Name)" })
    if (@($s4Tests).Count -gt 0) { $v2Tests += $s4Tests }

    & $Python -m pytest @v2Tests `
        --cov=packages.schemas --cov=packages.cognitive_core --cov=packages.memory_topology `
        --cov=packages.llm_runtime --cov=packages.audit_harness --cov=apps.rpg_engine `
        --cov-report=term-missing
    if ($LASTEXITCODE -ne 0) { throw "Échec des tests v2.0.0 (code $LASTEXITCODE)." }

    Write-Step "Exécution pytest — Non-régression backend complète (0 Mo VRAM)"
    & $Python -m pytest -q --ignore=tests/e2e --ignore=tests/test_real_llama.py
    if ($LASTEXITCODE -ne 0) { throw "Échec de la non-régression backend (code $LASTEXITCODE)." }
    Write-Ok "Suite pytest complète verte."
}

function Invoke-DryRunMode {
    Assert-Venv
    Write-Step "Dry-Run de tous les profils d'audit configurés (0 serveur, 0 Mo VRAM)"
    $profiles = @(Get-ChildItem -Path $ProfilesDir -Filter "*.yaml" -File -ErrorAction SilentlyContinue | Sort-Object Name)
    if ($profiles.Count -eq 0) {
        throw "Aucun profil YAML trouvé dans $ProfilesDir"
    }
    foreach ($prof in $profiles) {
        Write-Host "`n--- Profil : $($prof.Name) ---" -ForegroundColor DarkCyan
        & $Python -m backend.audit.cli --profile $prof.FullName --dry-run
        if ($LASTEXITCODE -ne 0) { throw "Dry-run échoué sur $($prof.Name) (code $LASTEXITCODE)." }
    }
    Write-Ok "$($profiles.Count) profil(s) vérifiés en dry-run."
}

function Invoke-AuditCampaign([string]$ProfileName, [string[]]$ExtraCliArgs = @()) {
    Assert-Venv
    $profilePath = Join-Path $ProfilesDir $ProfileName
    if (-not (Test-Path $profilePath)) {
        throw "Profil d'audit introuvable : $profilePath"
    }

    $beforeDirs = @()
    if (Test-Path $RunsDir) {
        $beforeDirs = @(Get-ChildItem -Path $RunsDir -Directory | Select-Object -ExpandProperty FullName)
    }

    $cliArgs = @("-m", "backend.audit.cli", "--profile", $profilePath) + $ExtraCliArgs
    Write-Step "Exécution de la campagne : $ProfileName"
    & $Python @cliArgs
    if ($LASTEXITCODE -ne 0) { throw "Échec de la campagne $ProfileName (code $LASTEXITCODE)." }

    $afterDirs = @(Get-ChildItem -Path $RunsDir -Directory | Sort-Object LastWriteTime -Descending)
    $created = $afterDirs | Where-Object { $beforeDirs -notcontains $_.FullName } | Select-Object -First 1
    if (-not $created) { $created = $afterDirs | Select-Object -First 1 }

    if ($created) {
        $reportPath = Join-Path $created.FullName "report.html"
        Write-Ok "Dossier généré : $($created.FullName)"
        if (Test-Path $reportPath) {
            if (-not $NoOpenReport) {
                Write-Ok "Ouverture automatique du rapport : $reportPath"
                Start-Process $reportPath
            } else {
                Write-Ok "Rapport généré (ouverture ignorée via -NoOpenReport) : $reportPath"
            }
        }
    }
}

function Invoke-AuditCpuMode {
    Invoke-AuditCampaign "sprint1_cpu_calibration.yaml" @("--cpu-only", "--embedder", $Embedder)
}

function Invoke-AuditGemma4Mode([hashtable]$Registry) {
    [void](Ensure-Service "llama_server" $Registry)
    Invoke-AuditCampaign "sprint1_gemma4_blind_ab.yaml" @("--llm")
}

function Invoke-AuditCiv01Mode {
    Invoke-AuditCampaign "sprint2_civ01_audit.yaml" @("--cpu-only")
}

function Invoke-AuditLazy01Mode {
    Invoke-AuditCampaign "sprint3_lazy01_audit.yaml" @("--cpu-only", "--embedder", $Embedder)
}

function Invoke-AuditSprint4Mode {
    Invoke-AuditCampaign "sprint4_audit02_blind_and_multimodal.yaml" @("--cpu-only")
}

function Invoke-AuditV21S2Mode {
    Invoke-AuditCampaign "v21_sprint2_psy_audit.yaml" @("--cpu-only")
}

function Invoke-AuditV21S3Mode {
    Invoke-AuditCampaign "v21_sprint3_exocortex_audit.yaml" @("--cpu-only")
}

function Invoke-AuditV21S4Mode([hashtable]$Registry) {
    [void](Ensure-Service "llama_server" $Registry)
    Invoke-AuditCampaign "v21_sprint4_steering_blind_ab.yaml" @("--llm")
}

function Invoke-ExocortexMode {
    Assert-Venv
    Invoke-BoundariesMode
    Write-Step "Exécution pytest — Verticale apps/exocortex/ (ContextCompiler AMPLIFICATION & runtime, 0 Mo VRAM)"
    & $Python -m pytest tests/apps/test_exocortex_runtime.py tests/apps/test_context_compiler.py tests/packages/test_handoff_export.py -v
    if ($LASTEXITCODE -ne 0) { throw "Échec des tests Exocortex (code $LASTEXITCODE)." }
    Write-Ok "Verticale Exocortex 100 % verte."
}

function Invoke-HandoffMode {
    Assert-Venv
    $gen = if ($Version.StartsWith("v2")) { "v2" } elseif ($Version.StartsWith("v1")) { "v1" } else { $Version }
    Write-Step "Génération du handoff universel monorepo audits/LATEST_HANDOFF.md (<= 150 Ko, 0 Mo VRAM)"
    & $Python -m backend.audit.md_exporter --version $gen --universal-handoff
    if ($LASTEXITCODE -ne 0) { throw "Échec de la génération du handoff universel (code $LASTEXITCODE)." }
    $handoff = Join-Path $Root "audits\LATEST_HANDOFF.md"
    if (Test-Path $handoff) {
        Write-Ok "Handoff universel prêt : $handoff"
    }
}

function Invoke-ExportMdMode {
    Assert-Venv
    $gen = if ($Version.StartsWith("v2")) { "v2" } elseif ($Version.StartsWith("v1")) { "v1" } else { $Version }
    if (-not [string]::IsNullOrWhiteSpace($SprintDir)) {
        Write-Step "Génération du dossier unifié de sortie de sprint ($SprintDir — 0 Mo VRAM)"
        & $Python -m backend.audit.md_exporter --version $gen --sprint-output-dir $SprintDir
        if ($LASTEXITCODE -ne 0) { throw "Échec de l'export unifié de sprint (code $LASTEXITCODE)." }
    } else {
        Write-Step "Génération du pack unique de transmission Markdown ($gen — 0 Mo VRAM)"
        & $Python -m backend.audit.md_exporter --version $gen
        if ($LASTEXITCODE -ne 0) { throw "Échec de l'export Markdown (code $LASTEXITCODE)." }
    }

    $latestMd = Join-Path $Root "roadmap\audit\$gen\TRANSMISSION_LATEST.md"
    if (Test-Path $latestMd) {
        Write-Ok "Fichier unique prêt à transmettre : $latestMd"
        if (-not $NoOpenReport) {
            Start-Process "explorer.exe" -ArgumentList "/select,`"$latestMd`""
        }
    }
}

function Invoke-E2eMode([hashtable]$Registry) {
    Assert-Venv
    Write-Step "Exécution E2E Playwright réel (v2_civilizational_seed.spec.ts — 0 Mo VRAM)"
    $prevApiTarget = $env:VITE_API_TARGET
    $prevReuse = $env:PLAYWRIGHT_REUSE_SERVERS
    $env:VITE_API_TARGET = "http://127.0.0.1:8010"
    $env:PLAYWRIGHT_REUSE_SERVERS = "1"

    try {
        [void](Ensure-Service "e2e_mock_engines" $Registry)
        [void](Ensure-Service "e2e_backend" $Registry)
        [void](Ensure-Service "e2e_frontend" $Registry)

        Push-Location (Join-Path $Root "frontend")
        try {
            & npx.cmd playwright test e2e/v2_civilizational_seed.spec.ts
            if ($LASTEXITCODE -ne 0) { throw "Échec du scénario E2E Playwright (code $LASTEXITCODE)." }
            Write-Ok "Scénario E2E Playwright v2_civilizational_seed.spec.ts PASS."
        } finally {
            Pop-Location
        }
    } finally {
        if ($null -eq $prevReuse) {
            Remove-Item Env:PLAYWRIGHT_REUSE_SERVERS -ErrorAction SilentlyContinue
        } else {
            $env:PLAYWRIGHT_REUSE_SERVERS = $prevReuse
        }
        if ($null -eq $prevApiTarget) {
            Remove-Item Env:VITE_API_TARGET -ErrorAction SilentlyContinue
        } else {
            $env:VITE_API_TARGET = $prevApiTarget
        }
    }
}

function Invoke-SelfCheckMode([hashtable]$Registry) {
    Write-Step "Self-Check du lanceur One-Click (0 Mo VRAM)"
    Assert-Venv
    Write-Ok "Python venv détecté : $Python"

    # 1. Vérifie le registre de services et la construction de commande llama-server depuis .env
    $llama = $Registry["llama_server"]
    $spec = & $llama.BuildSpec $llama
    Write-Ok "Registre llama_server résolu depuis .env : $($spec.FilePath)"
    Write-Host "    Args : $($spec.Arguments -join ' ')" -ForegroundColor DarkGray

    $disabled = @($Registry.Values | Where-Object { -not $_.Enabled } | ForEach-Object { "$($_.Name) ($($_.Sprint))" })
    Write-Ok "Emplacements Sprints 2-4 prêts (désactivés par défaut) : $($disabled -join ', ')"

    # 2. Vérifie la sonde /health (non bloquante, renvoie booléen propre)
    $isUp = Test-ServiceHealth $llama
    Write-Ok "Sonde $($llama.HealthUrl) opérationnelle (actif actuellement : $isUp)."

    # 3. Vérifie le cycle Ensure-Service + Stop-ManagedServices (try/finally) sur un mini serveur HTTP Python éphémère (0 VRAM)
    New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
    $testPort = 18765
    $tmpServerPy = Join-Path $LogDir "_v2_selfcheck_http.py"
    @"
from http.server import HTTPServer, BaseHTTPRequestHandler
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")
    def log_message(self, *args):
        pass
HTTPServer(("127.0.0.1", $testPort), H).serve_forever()
"@ | Set-Content -Path $tmpServerPy -Encoding UTF8

    $mockSvc = @{
        Name       = "selfcheck_http"
        Enabled    = $true
        Sprint     = "SelfCheck"
        HealthUrl  = "http://127.0.0.1:$testPort/health"
        Host       = "127.0.0.1"
        Port       = $testPort
        TimeoutS   = 10
        PollDelayS = 1
        BuildSpec  = {
            param($Svc)
            return @{
                FilePath  = $Python
                Arguments = @($tmpServerPy)
                WorkDir   = $Root
            }
        }
    }
    $mockReg = @{ selfcheck_http = $mockSvc }

    try {
        # 3a. Démarre via Ensure-Service -> doit être marqué géré ($true)
        $startedByUs = Ensure-Service "selfcheck_http" $mockReg
        if (-not $startedByUs) { throw "SelfCheck échec : selfcheck_http aurait dû être démarré par le script." }
        # 3b. Second appel alors qu'il répond déjà -> doit réutiliser sans l'ajouter une 2e fois ($false)
        $startedAgain = Ensure-Service "selfcheck_http" $mockReg
        if ($startedAgain) { throw "SelfCheck échec : un service déjà actif ne doit pas être relancé." }
        if ($ManagedServices.Count -ne 1) { throw "SelfCheck échec : attendu 1 service géré, obtenu $($ManagedServices.Count)." }

        # 3c. Cleanup via Stop-ManagedServices -> le service doit être arrêté proprement
        $savedKeep = $KeepServers
        $script:KeepServers = $false
        Stop-ManagedServices
        $script:KeepServers = $savedKeep
        Start-Sleep -Milliseconds 300
        if (Test-ServiceHealth $mockSvc) {
            throw "SelfCheck échec : selfcheck_http répond encore après Stop-ManagedServices."
        }
        Write-Ok "Cycle /health + réutilisation externe + arrêt propre try/finally validé à 100 %."
    } finally {
        Remove-Item $tmpServerPy -ErrorAction SilentlyContinue
    }
}

function Show-InteractiveMenu {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "  LANCEUR ONE-CLICK v2.0.0 (civilizational-seed — Sprints 1-4)" -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "  [1] pytest        - Tests v2.0.0 (Sprints 1-4) + non-régression (0 Mo VRAM)"
    Write-Host "  [2] audit-cpu     - Calibration CPU Sprint 1 + report.html (0 Mo VRAM)"
    Write-Host "  [3] audit-gemma4  - Auto llama-server + Blind A/B + report.html + arrêt propre"
    Write-Host "  [4] audit-civ01   - Audit CPU multi-générationnel Sprint 2 CIV-01 (0 Mo VRAM)"
    Write-Host "  [5] audit-lazy01  - Audit CPU population fermée & réveil Sprint 3 LAZY-01 (0 Mo VRAM)"
    Write-Host "  [6] audit-sprint4 - Audit CPU Blind A/B durci, UI-02 & Adaptateurs Niveau 2 (0 Mo VRAM)"
    Write-Host "  [7] all           - pytest -> audit-cpu -> civ01 -> lazy01 -> sprint4 -> gemma4 -> export-md"
    Write-Host "  [8] dry-run       - Devis de tous les profils d'audit (< 1 s, 0 serveur)"
    Write-Host "  [9] export-md     - Pack unique de transmission Markdown (0 Mo VRAM)"
    Write-Host "  [10] e2e          - Scénario E2E Playwright réel (serveurs gérés + arrêt propre)"
    Write-Host "  [11] audit-v21-s2 - Audit CPU v2.1 Sprint 2 (Sondes 7 & 8 sous bge-m3 réel, 0 Mo VRAM)"
    Write-Host "  [12] audit-v21-s3 - Audit CPU v2.1 Sprint 3 (Sonde 10 Exocortex vs RAG plat, bge-m3 réel)"
    Write-Host "  [13] audit-v21-s4 - Audit LLM v2.1 Sprint 4 (Blind A/B unifié gemma-4 + bge-m3, arrêt propre)"
    Write-Host "  [14] exocortex    - Tests dédiés apps/exocortex/ & ContextCompiler AMPLIFICATION (0 Mo VRAM)"
    Write-Host "  [15] handoff      - Handoff universel audits/LATEST_HANDOFF.md (<= 150 Ko, 0 Mo VRAM)"
    Write-Host "  [Q] Quitter"
    Write-Host "------------------------------------------------------------" -ForegroundColor DarkGray
    $choice = Read-Host "Votre choix [1-15 / Q]"
    switch ($choice.Trim().ToUpperInvariant()) {
        "1" { return "pytest" }
        "2" { return "audit-cpu" }
        "3" { return "audit-gemma4" }
        "4" { return "audit-civ01" }
        "5" { return "audit-lazy01" }
        "6" { return "audit-sprint4" }
        "7" { return "all" }
        "8" { return "dry-run" }
        "9" { return "export-md" }
        "10" { return "e2e" }
        "11" { return "audit-v21-s2" }
        "12" { return "audit-v21-s3" }
        "13" { return "audit-v21-s4" }
        "14" { return "exocortex" }
        "15" { return "handoff" }
        "Q" { return "" }
        default {
            Write-Err "Choix invalide : $choice"
            exit 2
        }
    }
}

# ---------------------------------------------------------------------------
# Point d'entrée principal (garantie try / finally)
# ---------------------------------------------------------------------------
$exitCode = 0
$Registry = Get-ServiceRegistry

if ([string]::IsNullOrWhiteSpace($Mode)) {
    $Mode = Show-InteractiveMenu
    if ([string]::IsNullOrWhiteSpace($Mode)) { exit 0 }
}

Push-Location $Root
try {
    switch ($Mode) {
        "pytest"        { Invoke-PytestMode }
        "boundaries"    { Invoke-BoundariesMode }
        "exocortex"     { Invoke-ExocortexMode }
        "e2e"           { Invoke-E2eMode $Registry }
        "dry-run"       { Invoke-DryRunMode }
        "audit-cpu"    { Invoke-AuditCpuMode }
        "audit-gemma4" { Invoke-AuditGemma4Mode $Registry }
        "audit-civ01"  { Invoke-AuditCiv01Mode }
        "audit-lazy01" { Invoke-AuditLazy01Mode }
        "audit-sprint4" { Invoke-AuditSprint4Mode }
        "audit-v21-s2"  { Invoke-AuditV21S2Mode }
        "audit-v21-s3"  { Invoke-AuditV21S3Mode }
        "audit-v21-s4"  { Invoke-AuditV21S4Mode $Registry }
        "export-md"    { Invoke-ExportMdMode }
        "handoff"      { Invoke-HandoffMode }
        "self-check"   { Invoke-SelfCheckMode $Registry }
        "all" {
            Invoke-PytestMode
            Invoke-AuditCpuMode
            Invoke-AuditCiv01Mode
            Invoke-AuditLazy01Mode
            Invoke-AuditSprint4Mode
            Invoke-AuditGemma4Mode $Registry
            Invoke-ExportMdMode
        }
    }
    Write-Host "`n[TERMINE] Mode '$Mode' exécuté avec succès." -ForegroundColor Green
} catch {
    $exitCode = 1
    Write-Err $_.Exception.Message
} finally {
    Stop-ManagedServices
    Pop-Location
}

exit $exitCode
