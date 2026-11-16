<#
.SYNOPSIS
    Lance l'ensemble du Moteur d'Orchestration Narratif : ComfyUI (optionnel), backend FastAPI
    (qui démarre ou adopte llama-server) et frontend Vite.

.DESCRIPTION
    Chaque service tourne en arrière-plan. Ses journaux sont écrits dans data/logs/.
    Un service dont le port est déjà occupé est considéré comme déjà lancé et réutilisé tel quel.
    Ctrl+C dans cette fenêtre arrête tout ce que le script a lancé (llama-server compris).

.EXAMPLE
    .\start.ps1                 # tout lancer et ouvrir le navigateur
    .\start.ps1 -NoComfy        # sans ComfyUI (pas de Pause & Forge)
    .\start.ps1 -NoLlama        # sans llama-server local (usage Cloud)
    .\start.ps1 -Stop           # arrêter les services lancés par un précédent appel
#>
[CmdletBinding()]
param(
    [switch]$NoComfy,
    [switch]$NoLlama,
    [switch]$NoBrowser,
    [switch]$Stop
)

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$LogDir = Join-Path $Root "data\logs"
$PidFile = Join-Path $LogDir "launcher_pids.json"
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$BackendPort = 8000
$FrontendPort = 5173
$Started = New-Object System.Collections.ArrayList

# --------------------------------------------------------------------------- utilitaires
function Write-Step([string]$Text) { Write-Host "==> $Text" -ForegroundColor Cyan }
function Write-Ok([string]$Text) { Write-Host "    $Text" -ForegroundColor Green }
function Write-Warn([string]$Text) { Write-Host "    $Text" -ForegroundColor Yellow }

function Get-EnvValue([string]$Name, [string]$Default) {
    $envFile = Join-Path $Root ".env"
    if (Test-Path $envFile) {
        foreach ($line in Get-Content $envFile) {
            if ($line -match "^\s*$Name\s*=\s*(.*)$") {
                $value = $Matches[1].Trim()
                if ($value) { return $value }
            }
        }
    }
    return $Default
}

function Get-UrlPort([string]$Url, [int]$Default) {
    try { $port = ([Uri]$Url).Port; if ($port -gt 0) { return $port } } catch { }
    return $Default
}

function Test-Port([int]$Port) {
    # Écoute sur n'importe quelle adresse : Vite (Node 20) se lie à « localhost » = ::1 en IPv6.
    return [bool](Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
}

function Wait-Port([string]$Name, [int]$Port, [int]$TimeoutS, $Proc) {
    $deadline = (Get-Date).AddSeconds($TimeoutS)
    while ((Get-Date) -lt $deadline) {
        if (Test-Port $Port) { return $true }
        if ($Proc -and $Proc.HasExited) {
            Write-Warn "$Name s'est arrêté pendant le démarrage (code $($Proc.ExitCode))."
            Show-LogTail $Name
            return $false
        }
        Start-Sleep -Seconds 1
    }
    Write-Warn "$Name n'écoute pas sur le port $Port après $TimeoutS s."
    Show-LogTail $Name
    return $false
}

function Test-Http([string]$Url) {
    try {
        $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 3
        return $response.StatusCode -eq 200
    } catch { return $false }
}

function Show-LogTail([string]$Name) {
    foreach ($suffix in @("err", "out")) {
        $log = Join-Path $LogDir "$Name.$suffix.log"
        if ((Test-Path $log) -and (Get-Item $log).Length -gt 0) {
            Write-Host "    --- $Name.$suffix.log (dernières lignes) ---" -ForegroundColor DarkGray
            Get-Content $log -Tail 25 -Encoding UTF8 | ForEach-Object { Write-Host "    $_" -ForegroundColor DarkGray }
        }
    }
}

function Start-Managed([string]$Name, [string]$File, [string[]]$Arguments, [string]$WorkDir) {
    $out = Join-Path $LogDir "$Name.out.log"
    $err = Join-Path $LogDir "$Name.err.log"
    $proc = Start-Process -FilePath $File -ArgumentList $Arguments -WorkingDirectory $WorkDir `
        -RedirectStandardOutput $out -RedirectStandardError $err -WindowStyle Hidden -PassThru
    [void]$Started.Add([pscustomobject]@{ name = $Name; pid = $proc.Id; process = $proc })
    Save-Pids
    Write-Ok "$Name lancé (pid $($proc.Id)), journaux : data\logs\$Name.*.log"
    return $proc
}

function Save-Pids {
    $entries = @($Started | ForEach-Object { [pscustomobject]@{ name = $_.name; pid = $_.pid } })
    ConvertTo-Json -InputObject $entries | Set-Content -Path $PidFile -Encoding utf8
}

function Stop-Tree([string]$Name, [int]$ProcessId) {
    if (Get-Process -Id $ProcessId -ErrorAction SilentlyContinue) {
        # /T : arbre complet (lanceur python du venv, llama-server enfant du backend, node de Vite…)
        & cmd.exe /c "taskkill /PID $ProcessId /T /F >nul 2>&1"
        Write-Ok "$Name arrêté (pid $ProcessId)"
    }
}

function Stop-All {
    if ($Started.Count -eq 0) { return }
    Write-Step "Arrêt des services lancés par ce script"
    for ($i = $Started.Count - 1; $i -ge 0; $i--) { Stop-Tree $Started[$i].name $Started[$i].pid }
    $Started.Clear()
    Remove-Item $PidFile -ErrorAction SilentlyContinue
}

function Wait-Http([string]$Name, [string]$Url, [int]$TimeoutS, $Proc) {
    $deadline = (Get-Date).AddSeconds($TimeoutS)
    while ((Get-Date) -lt $deadline) {
        if (Test-Http $Url) { return $true }
        if ($Proc -and $Proc.HasExited) {
            Write-Warn "$Name s'est arrêté pendant le démarrage (code $($Proc.ExitCode))."
            Show-LogTail $Name
            return $false
        }
        Start-Sleep -Seconds 2
    }
    Write-Warn "$Name ne répond pas sur $Url après $TimeoutS s."
    Show-LogTail $Name
    return $false
}

# --------------------------------------------------------------------------- -Stop
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

if ($Stop) {
    if (-not (Test-Path $PidFile)) { Write-Host "Aucun service enregistré par le lanceur."; exit 0 }
    Write-Step "Arrêt des services du lanceur"
    foreach ($entry in (Get-Content $PidFile -Raw | ConvertFrom-Json)) { Stop-Tree $entry.name ([int]$entry.pid) }
    Remove-Item $PidFile -ErrorAction SilentlyContinue
    exit 0
}

# --------------------------------------------------------------------------- vérifications
Write-Step "Vérifications"
if (-not (Test-Path $Python)) {
    Write-Host "Environnement virtuel introuvable (.venv). Voir README.md, section 1.2." -ForegroundColor Red
    exit 1
}
if (-not (Test-Path (Join-Path $Root ".env"))) {
    Copy-Item (Join-Path $Root ".env.example") (Join-Path $Root ".env")
    Write-Warn ".env absent : copié depuis .env.example (à compléter, voir README.md section 1.6)."
}
if (Test-Path $PidFile) {
    Write-Warn "Un lancement précédent n'a pas été arrêté proprement : nettoyage."
    foreach ($entry in (Get-Content $PidFile -Raw | ConvertFrom-Json)) { Stop-Tree $entry.name ([int]$entry.pid) }
    Remove-Item $PidFile -ErrorAction SilentlyContinue
}
if (-not (Test-Path (Join-Path $Root "frontend\node_modules"))) {
    Write-Warn "Dépendances du frontend absentes : npm install"
    Push-Location (Join-Path $Root "frontend")
    try { & npm.cmd install } finally { Pop-Location }
}
Write-Ok "OK"

$ComfyUrl = Get-EnvValue "COMFYUI_URL" "http://127.0.0.1:8188"
$ComfyPort = Get-UrlPort $ComfyUrl 8188
$LlamaUrl = Get-EnvValue "LLAMA_SERVER_URL" "http://127.0.0.1:8080"
$LlamaPort = Get-UrlPort $LlamaUrl 8080
$ComfyDir = Join-Path $Root "tools\ComfyUI"

try {
    # ----------------------------------------------------------------------- 1. ComfyUI
    $comfyProc = $null
    if ($NoComfy) {
        Write-Step "ComfyUI : ignoré (-NoComfy)"
    } elseif (Test-Port $ComfyPort) {
        Write-Step "ComfyUI : déjà à l'écoute sur le port $ComfyPort, réutilisé"
    } elseif (-not (Test-Path (Join-Path $ComfyDir "main.py"))) {
        Write-Step "ComfyUI : absent de tools\ComfyUI, ignoré (Pause & Forge indisponible)"
    } else {
        Write-Step "ComfyUI : démarrage sur le port $ComfyPort"
        $comfyProc = Start-Managed "comfyui" $Python @("main.py", "--port", "$ComfyPort") $ComfyDir
    }

    # ----------------------------------------------------------------------- 2. Backend (+ llama-server)
    if (Test-Port $BackendPort) {
        Write-Step "Backend : déjà à l'écoute sur le port $BackendPort, réutilisé"
        $backendProc = $null
    } else {
        Write-Step "Backend : démarrage sur le port $BackendPort"
        $llamaConfigured = (Get-EnvValue "LLAMA_SERVER_EXE" "") -and (Get-EnvValue "LLAMA_MODEL_PATH" "")
        if ($NoLlama) {
            $env:LLAMA_SERVER_AUTOSTART = "false"
            Write-Ok "llama-server local désactivé (-NoLlama)"
        } elseif (-not $llamaConfigured -and -not (Test-Port $LlamaPort)) {
            $NoLlama = $true
            Write-Warn "llama-server non configuré (LLAMA_SERVER_EXE / LLAMA_MODEL_PATH vides dans .env) : pas de LLM local"
        } elseif (Test-Port $LlamaPort) {
            $env:LLAMA_SERVER_AUTOSTART = "true"
            Write-Ok "llama-server déjà à l'écoute sur le port $LlamaPort : adopté par le backend"
        } else {
            $env:LLAMA_SERVER_AUTOSTART = "true"
            Write-Ok "Le backend lance llama-server (chargement du modèle : 15 à 60 s environ)"
        }
        $env:PYTHONIOENCODING = "utf-8"
        $backendProc = Start-Managed "backend" $Python `
            @("-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$BackendPort") $Root
    }

    # ----------------------------------------------------------------------- 3. Frontend
    if (Test-Port $FrontendPort) {
        Write-Step "Frontend : déjà à l'écoute sur le port $FrontendPort, réutilisé"
        $frontProc = $null
    } else {
        Write-Step "Frontend : démarrage sur le port $FrontendPort"
        $frontProc = Start-Managed "frontend" "npm.cmd" @("run", "dev") (Join-Path $Root "frontend")
    }

    # ----------------------------------------------------------------------- attente de disponibilité
    Write-Step "Attente du backend (et de llama-server)"
    if (-not (Wait-Http "backend" "http://127.0.0.1:$BackendPort/health" 300 $backendProc)) { throw "backend indisponible" }
    $health = Invoke-RestMethod "http://127.0.0.1:$BackendPort/health" -TimeoutSec 5
    Write-Ok "Backend v$($health.version) prêt (mémoire RAG : $($health.rag_memory), TTS : $($health.tts))"
    if (-not $NoLlama) {
        if (Test-Http "http://127.0.0.1:$LlamaPort/health") { Write-Ok "llama-server prêt sur le port $LlamaPort" }
        else { Write-Warn "llama-server ne répond pas : voir data\logs\backend.err.log et data\llama_server.log" }
    }

    Write-Step "Attente du frontend"
    if (-not (Wait-Port "frontend" $FrontendPort 60 $frontProc)) { throw "frontend indisponible" }
    Write-Ok "Frontend prêt"

    if ($comfyProc) {
        Write-Step "Attente de ComfyUI"
        if (Wait-Http "comfyui" "http://127.0.0.1:$ComfyPort/system_stats" 120 $comfyProc) { Write-Ok "ComfyUI prêt" }
        else { Write-Warn "ComfyUI indisponible : le jeu fonctionne, sans Pause & Forge." }
    }

    Write-Host ""
    Write-Host "  Moteur d'Orchestration Narratif prêt : http://localhost:$FrontendPort" -ForegroundColor Green
    Write-Host "  Journaux : data\logs\   —   Ctrl+C pour tout arrêter" -ForegroundColor Green
    Write-Host ""
    if (-not $NoBrowser) { Start-Process "http://localhost:$FrontendPort" }

    if ($Started.Count -eq 0) { Write-Host "Aucun service lancé par ce script : tout tournait déjà."; return }

    # ----------------------------------------------------------------------- surveillance
    while ($true) {
        Start-Sleep -Seconds 3
        foreach ($svc in $Started) {
            if ($svc.process.HasExited) {
                Write-Warn "$($svc.name) s'est arrêté (code $($svc.process.ExitCode))."
                Show-LogTail $svc.name
                if ($svc.name -eq "comfyui") { $Started.Remove($svc); Save-Pids; break }
                throw "$($svc.name) arrêté"
            }
        }
    }
} catch {
    Write-Host "Échec : $($_.Exception.Message)" -ForegroundColor Red
} finally {
    Stop-All
}
