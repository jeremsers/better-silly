<#
.SYNOPSIS
    Installation complète du Moteur d'Orchestration Narratif depuis un clone du dépôt.

.DESCRIPTION
    1. Vérifie les prérequis (Python 3.11+, Node.js 20+, git, GPU NVIDIA).
    2. Pour chaque composant (modèles, llama.cpp, ComfyUI, checkpoints), propose :
         [O] la version de référence (téléchargement automatique),
         [P] un choix personnalisé (chemin local ou URL),
         [N] ne pas l'installer.
       Un composant déjà présent est conservé sans question.
    3. Affiche le récapitulatif (tailles, espace disque) et demande validation.
    4. Installe : environnement virtuel Python, dépendances, frontend, téléchargements (reprise automatique en cas
       de coupure : relancez simplement le script), puis écrit le fichier .env.

    Modèles soumis à accord sur Hugging Face : définissez HF_TOKEN avant de lancer le script.

.EXAMPLE
    .\install.ps1            # installation interactive
    .\install.ps1 -Yes       # tout accepter par défaut (installation de référence complète)
    .\install.ps1 -NoComfy   # sans ComfyUI ni checkpoints (pas de Pause & Forge)
#>
[CmdletBinding()]
param(
    [switch]$Yes,
    [switch]$NoComfy
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$Root = $PSScriptRoot
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$ModelsDir = Join-Path $Root "models"
$BgeDir = Join-Path $ModelsDir "bge-m3-onnx"
$TtsDir = Join-Path $ModelsDir "tts"
$LlamaDir = Join-Path $Root "tools\llama.cpp\b12032"
$ComfyDir = Join-Path $Root "tools\ComfyUI"
$CkptDir = Join-Path $ComfyDir "models\checkpoints"
$HF = "https://huggingface.co"
$LlamaRelease = "https://github.com/ggml-org/llama.cpp/releases/download/b12032"

# Versions de référence (tailles exactes, vérifiées après téléchargement)
$Ref = @{
    Gguf     = @{ Name = "gemma-4-26B-A4B-it-UD-IQ4_NL.gguf"; Size = [long]13613037280
                  Url = "$HF/unsloth/gemma-4-26B-A4B-it-GGUF/resolve/main/gemma-4-26B-A4B-it-UD-IQ4_NL.gguf" }
    Kokoro   = @{ Name = "kokoro-v1.0.onnx"; Size = [long]325532387
                  Url = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx" }
    Voices   = @{ Name = "voices-v1.0.bin"; Size = [long]28214398
                  Url = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin" }
    Anima    = @{ Name = "animagine-xl-3.1.safetensors"; Size = [long]6938325776
                  Url = "$HF/cagliostrolab/animagine-xl-3.1/resolve/main/animagine-xl-3.1.safetensors" }
    AceStep  = @{ Name = "ace_step_v1_3.5b.safetensors"; Size = [long]7699743341
                  Url = "$HF/Comfy-Org/ACE-Step_ComfyUI_repackaged/resolve/main/all_in_one/ace_step_v1_3.5b.safetensors" }
    LlamaBin = @{ Name = "llama-b12032-bin-win-cuda-12.4-x64.zip"; Size = [long]279952566 }
    Cudart   = @{ Name = "cudart-llama-bin-win-cuda-12.4-x64.zip"; Size = [long]391443627 }
}
$BgeFiles = @(
    @{ Name = "model.onnx"; Size = [long]724923 },
    @{ Name = "model.onnx_data"; Size = [long]2266820608 },
    @{ Name = "Constant_7_attr__value"; Size = [long]65552 },
    @{ Name = "config.json"; Size = [long]0 },
    @{ Name = "tokenizer.json"; Size = [long]0 },
    @{ Name = "tokenizer_config.json"; Size = [long]0 },
    @{ Name = "special_tokens_map.json"; Size = [long]0 },
    @{ Name = "sentencepiece.bpe.model"; Size = [long]0 }
)

$Plan = New-Object System.Collections.ArrayList        # actions validées, exécutées dans l'ordre
$EnvUpdates = [ordered]@{}                              # clés du .env à écrire
$Notes = New-Object System.Collections.ArrayList        # remarques affichées à la fin

# =========================================================================== utilitaires
function Write-Title([string]$Text) { Write-Host ""; Write-Host "=== $Text ===" -ForegroundColor Magenta }
function Write-Step([string]$Text) { Write-Host "==> $Text" -ForegroundColor Cyan }
function Write-Ok([string]$Text) { Write-Host "    $Text" -ForegroundColor Green }
function Write-Warn([string]$Text) { Write-Host "    $Text" -ForegroundColor Yellow }
function Write-Info([string]$Text) { Write-Host "    $Text" -ForegroundColor Gray }

function Format-Size([long]$Bytes) {
    if ($Bytes -le 0) { return "taille inconnue" }
    if ($Bytes -ge 1GB) { return ("{0:N1} Go" -f ($Bytes / 1GB)) }
    return ("{0:N0} Mo" -f [Math]::Max(1, $Bytes / 1MB))
}

function Read-Choice([string]$Question, [string[]]$Keys, [string]$Default) {
    if ($Yes) { return $Default }
    $hint = ($Keys | ForEach-Object { if ($_ -eq $Default) { $_.ToUpper() } else { $_ } }) -join "/"
    while ($true) {
        $answer = (Read-Host "    $Question [$hint]").Trim().ToLower()
        if (-not $answer) { return $Default }
        if ($Keys -contains $answer) { return $answer }
        Write-Warn "Réponse attendue : $($Keys -join ', ')"
    }
}

function Read-Text([string]$Question, [string]$Default) {
    if ($Yes) { return $Default }
    $suffix = ""
    if ($Default) { $suffix = " [$Default]" }
    $answer = (Read-Host "    $Question$suffix").Trim().Trim('"')
    if (-not $answer) { return $Default }
    return $answer
}

function Test-Url([string]$Value) { return $Value -match '^https?://' }

function Get-UrlFileName([string]$Url) {
    return [Uri]::UnescapeDataString(([Uri]$Url).Segments[-1])
}

function Get-RemoteSize([string]$Url) {
    try {
        $headers = & curl.exe -sIL --max-time 20 @(Get-AuthArgs $Url) $Url
        $lengths = @($headers | Where-Object { $_ -match '^content-length:\s*(\d+)' } |
            ForEach-Object { [long]($_ -replace '^content-length:\s*', '') })
        if ($lengths.Count -gt 0) { return $lengths[-1] }
    } catch { }
    return [long]0
}

function Get-AuthArgs([string]$Url) {
    if ($env:HF_TOKEN -and $Url -match 'huggingface\.co') { return @("-H", "Authorization: Bearer $($env:HF_TOKEN)") }
    return @()
}

function Test-FileSize([string]$Path, [long]$Size) {
    if (-not (Test-Path $Path)) { return $false }
    return ($Size -le 0) -or ((Get-Item $Path).Length -eq $Size)
}

function Get-EnvPath([string]$Path) {
    $full = [IO.Path]::GetFullPath($Path)
    if ($full.StartsWith("$Root\", [StringComparison]::OrdinalIgnoreCase)) { $full = $full.Substring($Root.Length + 1) }
    return $full.Replace("\", "/")
}

function Invoke-Native([string]$File, [string[]]$Arguments, [string]$What) {
    & $File @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$What a échoué (code $LASTEXITCODE)" }
}

function Get-NativeOutput([string]$File, [string[]]$Arguments = @()) {
    # La sortie d'erreur d'un exécutable ne doit jamais interrompre le script (PowerShell 5.1)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { return @(& $File @Arguments 2>$null) } catch { return @() } finally { $ErrorActionPreference = $previous }
}

function Save-File([string]$Url, [string]$Dest, [long]$Size) {
    $name = Split-Path $Dest -Leaf
    if (Test-FileSize $Dest $Size) { Write-Ok "$name : déjà présent"; return }
    New-Item -ItemType Directory -Force -Path (Split-Path $Dest -Parent) | Out-Null
    $part = "$Dest.part"
    if (-not ((Test-Path $part) -and $Size -gt 0 -and (Get-Item $part).Length -eq $Size)) {
        Write-Step "Téléchargement de $name ($(Format-Size $Size))"
        $curlArgs = @(Get-AuthArgs $Url) + @("-L", "--fail", "--retry", "5", "--retry-delay", "5",
            "--progress-bar", "-C", "-", "-o", $part, $Url)
        & curl.exe @curlArgs
        if ($LASTEXITCODE -ne 0) {
            throw "téléchargement de $name interrompu (code curl $LASTEXITCODE) : relancez le script pour reprendre"
        }
    }
    if ($Size -gt 0 -and (Get-Item $part).Length -ne $Size) {
        $actual = (Get-Item $part).Length
        Remove-Item -Force $part   # fichier incohérent : la prochaine tentative repart de zéro
        throw "$name : taille inattendue ($actual octets au lieu de $Size)"
    }
    Move-Item -Force $part $Dest
    Write-Ok "$name : OK"
}

function Add-Action([string]$Label, [long]$Size, [scriptblock]$Run, [hashtable]$Data = @{}) {
    # $Run est exécuté depuis la portée du script (fonctions et variables visibles) et reçoit $Data en paramètre.
    [void]$Plan.Add([pscustomobject]@{ Label = $Label; Size = $Size; Run = $Run; Data = $Data })
}

# Choix d'un fichier personnalisé : URL (téléchargée dans $TargetDir) ou chemin local.
# Renvoie le chemin final du fichier ; $Copy copie un fichier local dans $TargetDir (checkpoints ComfyUI).
function Resolve-CustomFile([string]$Question, [string]$Extension, [string]$TargetDir, [switch]$Copy) {
    while ($true) {
        $value = Read-Text $Question ""
        if (-not $value) { Write-Warn "Saisissez un chemin ou une URL."; continue }
        if (Test-Url $value) {
            $name = Get-UrlFileName $value
            if ($Extension -and -not $name.EndsWith($Extension, [StringComparison]::OrdinalIgnoreCase)) {
                Write-Warn "L'URL doit désigner un fichier $Extension"; continue
            }
            $dest = Join-Path $TargetDir $name
            $size = Get-RemoteSize $value
            Add-Action "Télécharger $name" $size { param($d) Save-File $d.Url $d.Dest $d.Size } @{ Url = $value; Dest = $dest; Size = $size }
            return $dest
        }
        if (-not (Test-Path $value -PathType Leaf)) { Write-Warn "Fichier introuvable : $value"; continue }
        if ($Extension -and -not $value.EndsWith($Extension, [StringComparison]::OrdinalIgnoreCase)) {
            Write-Warn "Le fichier doit être un $Extension"; continue
        }
        $source = (Resolve-Path $value).Path
        if (-not $Copy) { return $source }
        $dest = Join-Path $TargetDir (Split-Path $source -Leaf)
        $size = (Get-Item $source).Length
        Add-Action "Copier $(Split-Path $source -Leaf) dans ComfyUI" 0 {
            param($d)
            New-Item -ItemType Directory -Force -Path (Split-Path $d.Dest -Parent) | Out-Null
            if (-not (Test-FileSize $d.Dest $d.Size)) { Copy-Item $d.Source $d.Dest -Force }
            Write-Ok "$(Split-Path $d.Dest -Leaf) : copié"
        } @{ Source = $source; Dest = $dest; Size = $size }
        return $dest
    }
}

# =========================================================================== 1. prérequis
Write-Title "Moteur d'Orchestration Narratif — installation"
Write-Step "Prérequis"

$BasePython = $null
if (-not (Test-Path $Python)) {
    foreach ($candidate in @(@("py", "-3.11"), @("py", "-3"), @("python"))) {
        $exe = $candidate[0]
        $pre = @($candidate | Select-Object -Skip 1)
        if (-not (Get-Command $exe -ErrorAction SilentlyContinue)) { continue }
        $check = Get-NativeOutput $exe ($pre + @("-c", "import sys;print(int(sys.version_info[:2]>=(3,11)))"))
        if ($check -contains "1") { $BasePython = $candidate; break }
    }
    if (-not $BasePython) {
        Write-Host "Python 3.11+ introuvable. Installez-le depuis https://www.python.org puis relancez." -ForegroundColor Red
        exit 1
    }
    Write-Ok "Python : $((Get-NativeOutput $BasePython[0] (@($BasePython | Select-Object -Skip 1) + @("--version"))) -join ' ')"
} else {
    Write-Ok "Environnement virtuel existant : $((Get-NativeOutput $Python @("--version")) -join ' ')"
}

if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "Node.js 20+ introuvable. Installez-le depuis https://nodejs.org puis relancez." -ForegroundColor Red
    exit 1
}
$nodeVersion = (Get-NativeOutput "node" @("--version")) -join ""
if ([int](($nodeVersion -replace '^v', '').Split('.')[0]) -lt 20) {
    Write-Host "Node.js $nodeVersion trop ancien : la version 20 ou plus est requise." -ForegroundColor Red
    exit 1
}
Write-Ok "Node.js : $nodeVersion"

if (-not (Get-Command curl.exe -ErrorAction SilentlyContinue)) {
    Write-Host "curl.exe introuvable (fourni avec Windows 10 1803+)." -ForegroundColor Red
    exit 1
}
$HasGit = [bool](Get-Command git -ErrorAction SilentlyContinue)
if ($HasGit) { Write-Ok "git : présent" } else { Write-Warn "git absent : ComfyUI ne pourra pas être cloné." }

$GpuVramGb = 0
$CudaVersion = 0.0
$smi = @()
if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
    $smi = @(Get-NativeOutput "nvidia-smi" @("--query-gpu=name,memory.total", "--format=csv,noheader,nounits"))
}
if ($smi.Count -gt 0 -and $smi[0]) {
    $parts = $smi[0].Split(",")
    $GpuVramGb = [Math]::Round([double]$parts[1].Trim() / 1024, 1)
    $banner = (Get-NativeOutput "nvidia-smi") -join "`n"
    # « CUDA Version: » (pilotes ≤ 5xx) ou « CUDA UMD Version: » (pilotes récents)
    if ($banner -match 'CUDA[A-Za-z ]*Version:\s*([\d.]+)') { $CudaVersion = [double]::Parse($Matches[1], [Globalization.CultureInfo]::InvariantCulture) }
    Write-Ok "GPU : $($parts[0].Trim()), $GpuVramGb Go, CUDA $CudaVersion"
} else {
    Write-Warn "Aucun GPU NVIDIA détecté : le LLM local et ComfyUI seront très lents ou indisponibles."
}

# Socle (toujours installé)
Add-Action "Environnement virtuel Python + dépendances (requirements-dev.txt)" 0 {
    if (-not (Test-Path $Python)) {
        Write-Step "Création de .venv"
        $exe = $BasePython[0]
        $pre = @($BasePython | Select-Object -Skip 1)
        Invoke-Native $exe ($pre + @("-m", "venv", (Join-Path $Root ".venv"))) "La création de l'environnement virtuel"
    }
    Write-Step "Dépendances Python"
    Invoke-Native $Python @("-m", "pip", "install", "--upgrade", "pip", "--quiet") "La mise à jour de pip"
    Invoke-Native $Python @("-m", "pip", "install", "-r", (Join-Path $Root "requirements-dev.txt")) "pip install"
}
Add-Action "Dépendances du frontend (npm install)" 0 {
    Write-Step "npm install"
    Push-Location (Join-Path $Root "frontend")
    try { Invoke-Native "npm.cmd" @("install") "npm install" } finally { Pop-Location }
}

# =========================================================================== 2. choix des composants
Write-Title "Composants"
Write-Info "Pour chaque composant : [O] version de référence, [P] personnalisé (chemin ou URL), [N] ne pas installer."

# --- 2.1 bge-m3 -------------------------------------------------------------
Write-Step "Embeddings bge-m3 (mémoire à long terme, choix de la musique) — CPU"
$bgePresent = (Test-FileSize (Join-Path $BgeDir "model.onnx_data") 2266820608) -and (Test-Path (Join-Path $BgeDir "tokenizer.json"))
if ($bgePresent) {
    Write-Ok "déjà installé (models\bge-m3-onnx)"
    $EnvUpdates["BGE_M3_MODEL_DIR"] = "models/bge-m3-onnx"
} else {
    switch (Read-Choice "Télécharger bge-m3 ONNX ($(Format-Size 2290000000)) ?" @("o", "p", "n") "o") {
        "o" {
            $total = [long]0
            foreach ($file in $BgeFiles) { $total += $file.Size }
            Add-Action "bge-m3 ONNX (8 fichiers)" $total {
                foreach ($file in $BgeFiles) {
                    Save-File "$HF/BAAI/bge-m3/resolve/main/onnx/$($file.Name)" (Join-Path $BgeDir $file.Name) $file.Size
                }
            }
            $EnvUpdates["BGE_M3_MODEL_DIR"] = "models/bge-m3-onnx"
        }
        "p" {
            while ($true) {
                $dir = Read-Text "Dossier contenant model.onnx et tokenizer.json" ""
                if ($dir -and (Test-Path (Join-Path $dir "model.onnx")) -and (Test-Path (Join-Path $dir "tokenizer.json"))) { break }
                Write-Warn "model.onnx ou tokenizer.json introuvable dans ce dossier."
            }
            $EnvUpdates["BGE_M3_MODEL_DIR"] = Get-EnvPath $dir
        }
        "n" { [void]$Notes.Add("bge-m3 absent : mémoire à long terme et musique adaptative désactivées.") }
    }
}

# --- 2.2 LLM -----------------------------------------------------------------
Write-Step "LLM narratif (GGUF, llama.cpp) — GPU"
$ggufDefault = Join-Path $ModelsDir $Ref.Gguf.Name
$ggufPresent = Test-FileSize $ggufDefault $Ref.Gguf.Size
$state = "à télécharger, $(Format-Size $Ref.Gguf.Size)"
if ($ggufPresent) { $state = "déjà présent" }
Write-Info "Référence : $($Ref.Gguf.Name) ($state), calibré pour 16 Go de VRAM."
if ($GpuVramGb -gt 0 -and $GpuVramGb -lt 15.5) {
    Write-Warn "Votre GPU a $GpuVramGb Go : le modèle de référence risque de ne pas tenir. Préférez [P] un GGUF plus léger."
}
$UseLocalLlm = $true
switch (Read-Choice "Modèle de référence (O), personnalisé (P) ou aucun / Cloud uniquement (N) ?" @("o", "p", "n") "o") {
    "o" {
        if (-not $ggufPresent) {
            $gguf = $Ref.Gguf
            Add-Action "LLM $($gguf.Name)" $gguf.Size { Save-File $gguf.Url $ggufDefault $gguf.Size }
        }
        $EnvUpdates["LLAMA_MODEL_PATH"] = "models/$($Ref.Gguf.Name)"
    }
    "p" {
        Write-Info "Exemple d'URL : $HF/<auteur>/<depot>-GGUF/resolve/main/<fichier>.gguf"
        $path = Resolve-CustomFile "Chemin local ou URL du fichier .gguf" ".gguf" $ModelsDir
        $EnvUpdates["LLAMA_MODEL_PATH"] = Get-EnvPath $path
        Write-Info "Le contexte total vaut 2 slots × la valeur par slot (référence : 12288, soit --ctx-size 24576)."
        $ctx = Read-Text "Tokens de contexte par slot" "12288"
        while (-not ($ctx -match '^\d+$') -or [int]$ctx -lt 4096) { $ctx = Read-Text "Nombre entier ≥ 4096" "12288" }
        $EnvUpdates["CONTEXT_TOKENS_PER_SLOT"] = $ctx
    }
    "n" {
        $UseLocalLlm = $false
        $EnvUpdates["LLAMA_SERVER_AUTOSTART"] = "false"
        [void]$Notes.Add("Pas de LLM local : renseignez une clé Cloud dans .env (OPENAI_API_KEY, OPENROUTER_API_KEY, ANTHROPIC_API_KEY ou GEMINI_API_KEY) et routez les modules vers ce fournisseur (config/routing_matrix.json ou panneau Modules).")
    }
}

# --- 2.3 llama.cpp -------------------------------------------------------------
if ($UseLocalLlm) {
    Write-Step "llama.cpp (llama-server, build b12032 CUDA 12.4)"
    $serverExe = Join-Path $LlamaDir "llama-server.exe"
    if (Test-Path $serverExe) {
        Write-Ok "déjà installé (tools\llama.cpp\b12032)"
        $EnvUpdates["LLAMA_SERVER_EXE"] = "tools/llama.cpp/b12032/llama-server.exe"
        $EnvUpdates["LLAMA_SERVER_AUTOSTART"] = "true"
    } else {
        $llamaSize = $Ref.LlamaBin.Size + $Ref.Cudart.Size
        if ($CudaVersion -eq 0) { Write-Warn "Build CUDA : nécessite un GPU NVIDIA. Sinon, choisissez [P] avec un build CPU / Vulkan." }
        switch (Read-Choice "Télécharger llama.cpp b12032 ($(Format-Size $llamaSize)) ?" @("o", "p", "n") "o") {
            "o" {
                $bin = $Ref.LlamaBin; $cudart = $Ref.Cudart
                Add-Action "llama.cpp b12032 (binaires + runtime CUDA)" $llamaSize {
                    $dl = Join-Path $Root "tools\llama.cpp\_downloads"
                    foreach ($zip in @($bin, $cudart)) {
                        $dest = Join-Path $dl $zip.Name
                        Save-File "$LlamaRelease/$($zip.Name)" $dest $zip.Size
                        Write-Step "Extraction de $($zip.Name)"
                        New-Item -ItemType Directory -Force -Path $LlamaDir | Out-Null
                        Invoke-Native "tar.exe" @("-xf", $dest, "-C", $LlamaDir) "L'extraction"
                    }
                    if (-not (Test-Path (Join-Path $LlamaDir "llama-server.exe"))) { throw "llama-server.exe absent après extraction" }
                    Remove-Item -Recurse -Force $dl
                    Write-Ok "llama-server.exe installé"
                }
                $EnvUpdates["LLAMA_SERVER_EXE"] = "tools/llama.cpp/b12032/llama-server.exe"
                $EnvUpdates["LLAMA_SERVER_AUTOSTART"] = "true"
            }
            "p" {
                while ($true) {
                    $exe = Read-Text "Chemin de votre llama-server.exe" ""
                    if ($exe -and (Test-Path $exe -PathType Leaf)) { break }
                    Write-Warn "Fichier introuvable."
                }
                $EnvUpdates["LLAMA_SERVER_EXE"] = Get-EnvPath $exe
                $EnvUpdates["LLAMA_SERVER_AUTOSTART"] = "true"
            }
            "n" {
                $EnvUpdates["LLAMA_SERVER_AUTOSTART"] = "false"
                [void]$Notes.Add("llama-server non installé : lancez-le vous-même sur le port 8080 (README, section 1.4). Pause & Forge exige que le backend puisse le relancer (LLAMA_SERVER_EXE).")
            }
        }
    }
}

# --- 2.4 Kokoro TTS --------------------------------------------------------------
Write-Step "Voix de synthèse Kokoro-82M (TTS) — CPU"
$kokoroPath = Join-Path $TtsDir $Ref.Kokoro.Name
$voicesPath = Join-Path $TtsDir $Ref.Voices.Name
if ((Test-FileSize $kokoroPath $Ref.Kokoro.Size) -and (Test-FileSize $voicesPath $Ref.Voices.Size)) {
    Write-Ok "déjà installé (models\tts)"
} else {
    $ttsSize = $Ref.Kokoro.Size + $Ref.Voices.Size
    if ((Read-Choice "Télécharger Kokoro v1.0 + voix ($(Format-Size $ttsSize)) ?" @("o", "n") "o") -eq "o") {
        $kokoro = $Ref.Kokoro; $voices = $Ref.Voices
        Add-Action "Kokoro TTS (modèle + voix)" $ttsSize {
            Save-File $kokoro.Url $kokoroPath $kokoro.Size
            Save-File $voices.Url $voicesPath $voices.Size
        }
    } else {
        [void]$Notes.Add("Kokoro absent : les voix sont désactivées (module TTS coupé).")
    }
}
$EnvUpdates["TTS_MODEL_PATH"] = "models/tts/$($Ref.Kokoro.Name)"
$EnvUpdates["TTS_VOICES_PATH"] = "models/tts/$($Ref.Voices.Name)"

# --- 2.5 ComfyUI + checkpoints ---------------------------------------------------
$ComfyLocal = $false
if ($NoComfy) {
    Write-Step "ComfyUI : ignoré (-NoComfy)"
} else {
    Write-Step "ComfyUI (Pause & Forge : sprites, décors, musique) — GPU"
    if (Test-Path (Join-Path $ComfyDir "main.py")) {
        Write-Ok "déjà installé (tools\ComfyUI)"
        $ComfyLocal = $true
    } else {
        Write-Info "Installe ComfyUI dans tools\ComfyUI et PyTorch CUDA dans le .venv (environ 3 Go)."
        switch (Read-Choice "Installer ComfyUI (O), utiliser un ComfyUI existant (P) ou ignorer (N) ?" @("o", "p", "n") "o") {
            "o" {
                if (-not $HasGit) {
                    Write-Warn "git est requis pour cloner ComfyUI : ComfyUI ignoré."
                    [void]$Notes.Add("ComfyUI non installé (git absent) : installez git puis relancez install.ps1.")
                    break
                }
                $ComfyLocal = $true
                Add-Action "ComfyUI + PyTorch CUDA" ([long]3GB) {
                    if (-not (Test-Path (Join-Path $ComfyDir "main.py"))) {
                        Write-Step "Clonage de ComfyUI"
                        Invoke-Native "git" @("clone", "--depth", "1", "https://github.com/comfyanonymous/ComfyUI", $ComfyDir) "git clone"
                    }
                    $hasTorch = Get-NativeOutput $Python @("-c", "import torch;print(int(torch.cuda.is_available()))")
                    if ($hasTorch -contains "1") {
                        Write-Ok "PyTorch CUDA déjà présent"
                    } else {
                        $index = "cpu"
                        if ($CudaVersion -ge 13.0) { $index = "cu130" } elseif ($CudaVersion -ge 12.8) { $index = "cu128" } elseif ($CudaVersion -ge 12.6) { $index = "cu126" }
                        if ($index -eq "cpu") { Write-Warn "Pilote NVIDIA trop ancien ou absent : PyTorch CPU (forge très lente)." }
                        Write-Step "PyTorch ($index)"
                        Invoke-Native $Python @("-m", "pip", "install", "torch", "torchvision", "torchaudio",
                            "--index-url", "https://download.pytorch.org/whl/$index") "L'installation de PyTorch"
                    }
                    Write-Step "Dépendances de ComfyUI"
                    Invoke-Native $Python @("-m", "pip", "install", "-r", (Join-Path $ComfyDir "requirements.txt")) "pip install (ComfyUI)"
                }
            }
            "p" {
                $url = Read-Text "URL de votre ComfyUI" "http://127.0.0.1:8188"
                $EnvUpdates["COMFYUI_URL"] = $url
                [void]$Notes.Add("ComfyUI externe ($url) : placez-y vous-même les checkpoints $($Ref.Anima.Name) et $($Ref.AceStep.Name) (dossier models/checkpoints).")
            }
            "n" { [void]$Notes.Add("ComfyUI absent : Pause & Forge indisponible, le jeu fonctionne normalement.") }
        }
    }
}

if ($ComfyLocal) {
    Write-Step "Checkpoint image (sprites et décors)"
    $animaPath = Join-Path $CkptDir $Ref.Anima.Name
    if (Test-FileSize $animaPath $Ref.Anima.Size) {
        Write-Ok "déjà installé ($($Ref.Anima.Name))"
        $EnvUpdates["COMFYUI_CHECKPOINT"] = $Ref.Anima.Name
    } else {
        Write-Info "Référence : $($Ref.Anima.Name), SDXL style anime ($(Format-Size $Ref.Anima.Size))."
        switch (Read-Choice "Checkpoint de référence (O), personnalisé SDXL (P) ou aucun (N) ?" @("o", "p", "n") "o") {
            "o" {
                $anima = $Ref.Anima
                Add-Action "Checkpoint $($anima.Name)" $anima.Size { Save-File $anima.Url $animaPath $anima.Size }
                $EnvUpdates["COMFYUI_CHECKPOINT"] = $Ref.Anima.Name
            }
            "p" {
                $path = Resolve-CustomFile "Chemin local ou URL du checkpoint (.safetensors)" ".safetensors" $CkptDir -Copy
                $EnvUpdates["COMFYUI_CHECKPOINT"] = Split-Path $path -Leaf
            }
            "n" { [void]$Notes.Add("Aucun checkpoint image : sprites et décors indisponibles dans Pause & Forge.") }
        }
    }

    Write-Step "Checkpoint musical ACE-Step (boucles d'ambiance)"
    $acePath = Join-Path $CkptDir $Ref.AceStep.Name
    if (Test-FileSize $acePath $Ref.AceStep.Size) {
        Write-Ok "déjà installé ($($Ref.AceStep.Name))"
    } elseif ((Read-Choice "Télécharger ACE-Step v1 3.5B ($(Format-Size $Ref.AceStep.Size)) ?" @("o", "n") "o") -eq "o") {
        $ace = $Ref.AceStep
        Add-Action "Checkpoint $($ace.Name)" $ace.Size { Save-File $ace.Url $acePath $ace.Size }
    } else {
        [void]$Notes.Add("ACE-Step absent : forge musicale indisponible (les pistes déposées dans data/assets/bgm restent utilisables).")
    }
}

# --- 2.6 Playwright ----------------------------------------------------------------
Write-Step "Navigateur de test Playwright (développeurs uniquement)"
if ((Read-Choice "Installer Chromium pour les tests navigateur ?" @("o", "n") "n") -eq "o") {
    Add-Action "Chromium Playwright" ([long]180MB) {
        Push-Location (Join-Path $Root "frontend")
        try { Invoke-Native "npx.cmd" @("playwright", "install", "chromium") "playwright install" } finally { Pop-Location }
    }
}

# =========================================================================== 3. récapitulatif
Write-Title "Récapitulatif"
$totalDownload = [long]0
foreach ($action in $Plan) {
    $size = ""
    if ($action.Size -gt 0) { $size = " — $(Format-Size $action.Size)"; $totalDownload += $action.Size }
    Write-Host "  - $($action.Label)$size"
}
Write-Host "  - Écriture du fichier .env ($($EnvUpdates.Count) réglages)"
$drive = Get-PSDrive -Name ($Root.Substring(0, 1))
Write-Host ""
$downloadText = "aucun"
if ($totalDownload -gt 0) { $downloadText = Format-Size $totalDownload }
Write-Host "  Téléchargements : $downloadText   —   espace libre sur $($drive.Name): : $(Format-Size $drive.Free)"
if ($totalDownload -gt $drive.Free) { Write-Warn "Espace disque insuffisant pour tout télécharger." }
Write-Host ""
if ((Read-Choice "Lancer l'installation ?" @("o", "n") "o") -ne "o") { Write-Host "Installation annulée."; exit 0 }

# =========================================================================== 4. exécution
$start = Get-Date
try {
    foreach ($action in $Plan) {
        Write-Title $action.Label
        & $action.Run $action.Data
    }

    Write-Title "Fichier .env"
    $envFile = Join-Path $Root ".env"
    if (-not (Test-Path $envFile)) {
        Copy-Item (Join-Path $Root ".env.example") $envFile
        Write-Ok ".env créé depuis .env.example"
    }
    $raw = [IO.File]::ReadAllText($envFile)
    $newline = "`n"
    if ($raw.Contains("`r`n")) { $newline = "`r`n" }      # conserve les fins de ligne d'origine
    $lines = New-Object System.Collections.ArrayList
    foreach ($line in ($raw.TrimEnd("`r", "`n") -split "`r?`n")) { [void]$lines.Add($line) }
    foreach ($key in $EnvUpdates.Keys) {
        $value = $EnvUpdates[$key]
        $index = -1
        for ($i = 0; $i -lt $lines.Count; $i++) { if ($lines[$i] -match "^\s*$key\s*=") { $index = $i; break } }
        if ($index -ge 0) { $lines[$index] = "$key=$value" } else { [void]$lines.Add("$key=$value") }
        Write-Ok "$key=$value"
    }
    [IO.File]::WriteAllText($envFile, (([string[]]$lines.ToArray()) -join $newline) + $newline, (New-Object Text.UTF8Encoding($false)))
} catch {
    Write-Host ""
    Write-Host "Échec : $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Corrigez le problème puis relancez install.ps1 : les éléments déjà installés sont conservés et les téléchargements reprennent là où ils s'étaient arrêtés." -ForegroundColor Red
    exit 1
}

Write-Title "Installation terminée en $([int]((Get-Date) - $start).TotalMinutes) min"
foreach ($note in $Notes) { Write-Warn $note }
Write-Host ""
Write-Host "  Lancez le jeu avec start.bat (ou .\start.ps1)." -ForegroundColor Green
Write-Host ""
