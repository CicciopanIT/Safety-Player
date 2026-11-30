param([Parameter(Mandatory=$true)][string]$InstallDir)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$InstallDir = [IO.Path]::GetFullPath($InstallDir)
$temp = Join-Path $env:TEMP ('SP_' + [guid]::NewGuid().ToString('N').Substring(0,8))
$liveRuntime = Join-Path $InstallDir 'runtime\python'
$runtime = Join-Path $InstallDir ('runtime\s_' + [guid]::NewGuid().ToString('N').Substring(0,8))
$backup = "$runtime.backup"
$oldMoved = $false
$newMoved = $false
$dllChanged = $false
$dllBackup = Join-Path $temp 'old-libmpv.dll'
$liveDll = Join-Path $InstallDir 'app\lib\mpv\libmpv-2.dll'
$mpvDir = Join-Path $InstallDir 'app\lib\mpv'
$log = Join-Path $InstallDir 'installation.log'
function Log($message) { Write-Host $message; Add-Content -LiteralPath $log -Value "$(Get-Date -Format s) $message" -Encoding UTF8 }
function Download($url,$path,$hash) {
    for ($attempt = 1; $attempt -le 3; $attempt++) {
        try {
            Invoke-WebRequest -Uri $url -OutFile $path -UseBasicParsing -TimeoutSec 600
            if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $hash) { throw "SHA256 mismatch: $url" }
            return
        } catch {
            Remove-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
            if ($attempt -eq 3) { throw }
            Log "Download failed; retry $attempt/2"
            Start-Sleep -Seconds 3
        }
    }
}
try {
    New-Item -ItemType Directory -Force -Path $InstallDir,$temp | Out-Null
    New-Item -ItemType Directory -Force -Path $runtime,$mpvDir | Out-Null
    Log 'Downloading Python 3.14.10'
    $zip = Join-Path $temp 'python.zip'
    Download 'https://www.python.org/ftp/python/3.14.10/python-3.14.10-embed-amd64.zip' $zip '90905e64a840557d8c1bc4f5b74db3d7ee85e3ffb217611cac1c7813acea4159'
    Expand-Archive -LiteralPath $zip -DestinationPath $runtime
    $site = Join-Path $runtime 'Lib\site-packages'
    New-Item -ItemType Directory -Force -Path $site | Out-Null
    $packages = @(
        @{name='shiboken6'; version='6.11.2'; wheel='shiboken6-6.11.2-cp310-abi3-win_amd64.whl'},
        @{name='PySide6_Essentials'; version='6.11.2'; wheel='pyside6_essentials-6.11.2-cp310-abi3-win_amd64.whl'},
        @{name='PySide6_Addons'; version='6.11.2'; wheel='pyside6_addons-6.11.2-cp310-abi3-win_amd64.whl'},
        @{name='PySide6'; version='6.11.2'; wheel='pyside6-6.11.2-cp310-abi3-win_amd64.whl'},
        @{name='mpv'; version='1.0.8'; wheel='mpv-1.0.8-py3-none-any.whl'}
    )
    foreach ($p in $packages) {
        Log "Downloading $($p.name) $($p.version)"
        $meta = Invoke-RestMethod -Uri "https://pypi.org/pypi/$($p.name)/$($p.version)/json"
        $asset = @($meta.urls | Where-Object { $_.filename -eq $p.wheel })
        if ($asset.Count -ne 1 -or $asset[0].digests.sha256 -notmatch '^[a-fA-F0-9]{64}$' -or $asset[0].url -notmatch '^https://files\.pythonhosted\.org/') { throw "Wheel metadata invalid: $($p.name)" }
        $wheel = Join-Path $temp $p.wheel
        Download $asset[0].url $wheel $asset[0].digests.sha256
        $wheelZip = "$wheel.zip"
        Move-Item -LiteralPath $wheel -Destination $wheelZip
        $stage = Join-Path $temp $p.name
        Expand-Archive -LiteralPath $wheelZip -DestinationPath $stage
        if (Get-ChildItem -LiteralPath $stage -Directory -Filter '*.data') { throw "Wheel requires additional installation handling: $($p.name)" }
        Get-ChildItem -LiteralPath $stage -Force | Copy-Item -Destination $site -Recurse -Force
    }
    @('python314.zip','.','Lib\site-packages','..\..') | Set-Content -LiteralPath (Join-Path $runtime 'python314._pth') -Encoding ASCII
    Log 'Downloading MPV'
    $archive = Join-Path $temp 'mpv.7z'
    Download 'https://github.com/zhongfly/mpv-winbuild/releases/download/2026-11-27-1eab28e7b5/mpv-dev-x86_64-20261127-git-1eab28e7b5.7z' $archive '93665B2C835588B2F3CEA5E2567A4031C4C06E3AACF3B6F2444B02D98CFC30DA'
    & "$env:SystemRoot\System32\tar.exe" -xf $archive -C $temp libmpv-2.dll
    if ($LASTEXITCODE -ne 0) { throw 'MPV extraction failed' }
    $dll = Join-Path $temp 'libmpv-2.dll'
    if ((Get-FileHash -LiteralPath $dll -Algorithm SHA256).Hash -ne 'E74538BB92D78E0985218588B3861AB19254421C0E79449552A12C71A8E6470B') { throw 'MPV DLL hash mismatch' }
    & (Join-Path $runtime 'python.exe') -c "from PySide6.QtCore import qVersion; from PySide6.QtWidgets import QApplication; app=QApplication([]); print('Qt:',qVersion())"
    if ($LASTEXITCODE -ne 0) { throw 'Qt verification failed' }
    if (Test-Path $liveDll) { Copy-Item -LiteralPath $liveDll -Destination $dllBackup }
    if (Test-Path $liveRuntime) {
        Move-Item -LiteralPath $liveRuntime -Destination $backup
        $oldMoved = $true
    }
    Move-Item -LiteralPath $runtime -Destination $liveRuntime
    $newMoved = $true
    $dllChanged = $true
    Copy-Item -LiteralPath $dll -Destination $liveDll -Force
    & (Join-Path $liveRuntime 'python.exe') -c "import os,sys; p=os.path.join(sys.argv[1],'app','lib','mpv'); os.environ['PATH']=p+os.pathsep+os.environ['PATH']; h=os.add_dll_directory(p); import mpv; from PySide6.QtCore import qVersion; print('Qt:',qVersion())" $InstallDir
    if ($LASTEXITCODE -ne 0) { throw 'Final dependency verification failed' }
    Log 'Installation completed successfully'
    if ($oldMoved) { Remove-Item -LiteralPath $backup -Recurse -Force -ErrorAction SilentlyContinue }
    exit 0
} catch {
    Write-Host $_ -ForegroundColor Red
    try { Log "ERROR: $($_.Exception.Message)" } catch {}
    try {
        if ($dllChanged) {
            if (Test-Path $dllBackup) { Copy-Item -LiteralPath $dllBackup -Destination $liveDll -Force }
            elseif (Test-Path $liveDll) { Remove-Item -LiteralPath $liveDll -Force }
        }
        if ($newMoved) { Remove-Item -LiteralPath $liveRuntime -Recurse -Force }
        if ($oldMoved) { Move-Item -LiteralPath $backup -Destination $liveRuntime }
    } catch { Write-Host "Rollback failed: $_" -ForegroundColor Red }
    exit 1
} finally {
    if (Test-Path $runtime) { Remove-Item -LiteralPath $runtime -Recurse -Force -ErrorAction SilentlyContinue }
    if (Test-Path $temp) { Remove-Item -LiteralPath $temp -Recurse -Force -ErrorAction SilentlyContinue }
}
