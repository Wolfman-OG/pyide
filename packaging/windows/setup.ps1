# PyIDE Windows setup. Run by the installer; safe to run again (it repairs and updates).
# Checks what this computer already has and downloads only what is missing.
# NOTE: keep this file ASCII only (Windows PowerShell reads it in the local code page).
param(
    [Parameter(Mandatory = $true)][string]$InstallDir,
    [string]$PythonUrl = "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$log = Join-Path $InstallDir "install.log"

function Say([string]$message) {
    $line = "[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $message
    Write-Host $line
    Add-Content -Path $log -Value $line
}

# Runs a program, shows its output, returns its exit code. pip writes warnings to
# stderr, which must not be treated as a failure.
function Invoke-Native([string]$exe, [string[]]$arguments) {
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        & $exe @arguments 2>&1 | ForEach-Object { Say ("" + $_) }
        $code = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = $previous
    }
    return $code
}

# PySide6 (the window toolkit) has wheels for 64-bit Python 3.10 to 3.13.
function Test-Python([string]$exe) {
    if (-not $exe -or -not (Test-Path $exe)) { return $false }
    $check = "import sys, struct, venv, ensurepip; v = sys.version_info[:2]; sys.exit(0 if (3, 10) <= v <= (3, 13) and struct.calcsize('P') == 8 else 1)"
    & $exe -c $check 2>$null | Out-Null
    return ($LASTEXITCODE -eq 0)
}

function Find-Python {
    $candidates = @()
    foreach ($root in @("HKCU:", "HKLM:")) {
        foreach ($sub in @("SOFTWARE\Python\PythonCore", "SOFTWARE\WOW6432Node\Python\PythonCore")) {
            $key = Join-Path $root $sub
            if (Test-Path $key) {
                foreach ($version in Get-ChildItem $key) {
                    $installPath = Join-Path $version.PSPath "InstallPath"
                    if (Test-Path $installPath) {
                        $folder = (Get-ItemProperty $installPath).'(default)'
                        if ($folder) { $candidates += (Join-Path $folder "python.exe") }
                    }
                }
            }
        }
    }
    foreach ($name in @("python", "python3")) {
        $command = Get-Command $name -ErrorAction SilentlyContinue
        # Skip the Microsoft Store stub in WindowsApps: it is not a real Python.
        if ($command -and $command.Source -notmatch "WindowsApps") { $candidates += $command.Source }
    }
    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (Test-Python $candidate) { return $candidate }
    }
    return $null
}

function Install-Python {
    $file = Join-Path $env:TEMP "python-installer-for-pyide.exe"
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Say "Downloading Python from $PythonUrl"
    Invoke-WebRequest -Uri $PythonUrl -OutFile $file -UseBasicParsing
    $signature = Get-AuthenticodeSignature -FilePath $file
    if ($signature.Status -ne "Valid" -or $signature.SignerCertificate.Subject -notmatch "Python Software Foundation") {
        Remove-Item $file -Force -ErrorAction SilentlyContinue
        throw "The downloaded Python installer failed its signature check, so it was not run."
    }
    Say "Installing Python for your user account (about a minute)..."
    $process = Start-Process -FilePath $file -Wait -PassThru -ArgumentList @(
        "/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_launcher=0",
        "Include_test=0", "Include_doc=0", "Shortcuts=0")
    Remove-Item $file -Force -ErrorAction SilentlyContinue
    if ($process.ExitCode -ne 0) { throw "The Python installer reported error $($process.ExitCode)." }
}

try {
    Say "PyIDE setup started"
    if (-not [Environment]::Is64BitOperatingSystem) { throw "PyIDE needs 64-bit Windows." }

    $python = Find-Python
    if ($python) {
        Say "Found Python: $python"
    } else {
        Say "Python 3.10 to 3.13 (64-bit) was not found on this computer."
        Install-Python
        $python = Find-Python
        if (-not $python) { throw "Python was installed but could not be found afterwards." }
        Say "Python is ready: $python"
    }

    $venv = Join-Path $InstallDir "venv"
    $venvPython = Join-Path $venv "Scripts\python.exe"
    if (-not (Test-Path $venvPython)) {
        if ((Test-Path $venv) -and $venv.StartsWith($InstallDir)) { Remove-Item $venv -Recurse -Force }
        Say "Creating PyIDE's private environment..."
        if ((Invoke-Native $python @("-m", "venv", $venv)) -ne 0) { throw "Could not create the private environment." }
    } else {
        Say "Private environment already present."
    }

    # Lets the environment find PyIDE's own code (no pip build step needed).
    $sitePackages = Join-Path $venv "Lib\site-packages"
    [IO.File]::WriteAllText((Join-Path $sitePackages "pyide_app.pth"), (Join-Path $InstallDir "app"),
        (New-Object Text.UTF8Encoding($false)))

    Say "Checking and downloading PyIDE's components (PySide6, jedi, ruff). This can take a few minutes..."
    $requirements = Join-Path $InstallDir "requirements.txt"
    $pip = @("-m", "pip", "install", "--disable-pip-version-check", "-r", $requirements)
    if ((Invoke-Native $venvPython $pip) -ne 0) {
        throw "Downloading the components failed. Check your internet connection and run the installer again."
    }
    if ((Invoke-Native $venvPython @("-c", "import PySide6, jedi, ruff, pyide")) -ne 0) {
        throw "The components were downloaded but could not be loaded."
    }

    $flag = Join-Path $InstallDir "git-missing.flag"
    if (Get-Command git -ErrorAction SilentlyContinue) {
        Remove-Item $flag -Force -ErrorAction SilentlyContinue
    } else {
        Set-Content -Path $flag -Value "Git is not installed"
        Say "Git was not found (optional; only the Git tab needs it)."
    }

    Say "Setup finished."
    exit 0
} catch {
    Say ("ERROR: " + $_.Exception.Message)
    exit 1
}
