<# :
@echo off
rem Build a Devium ISO on Windows 10 or 11. Double-click this file, or see docs/BUILDING.md.
setlocal
set "DEVIUM_SELF=%~f0"
rem started from PowerShell 7, its list of modules would reach the older PowerShell below, which can't load them
set "PSModulePath="
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "& ([scriptblock]::Create([IO.File]::ReadAllText($env:DEVIUM_SELF))) %*"
exit /b %ERRORLEVEL%
#>
# It starts a small virtual machine with Arch Linux (no WSL, nothing to install), builds the ISO in there and puts it in your
# Downloads folder. Everything it needs is in one folder, %LOCALAPPDATA%\DeviumBuild, which it can remove afterwards.
param(
    [string]$Edition = '',   # empty: ask
    [string]$Version = 'main',                                           # a branch or a release, like gamma5.5
    [string]$Repo = 'https://github.com/yeeboein/devium-linux',          # or your own copy (fork)
    [string]$Out = '',                                                   # empty: Downloads\Devium
    [switch]$Yes,                                                        # don't ask anything
    [switch]$Cleanup                                                     # remove the build system afterwards
)
$Work = Join-Path $env:LOCALAPPDATA 'DeviumBuild'
$NeedGB = 30
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

function Say($text) { Write-Host "==> $text" -ForegroundColor Cyan }
function Finish($code) {
    if (-not $Yes) { Read-Host 'Press Enter to close' | Out-Null }
    exit $code
}
function Stop-Here($text) { Write-Host $text -ForegroundColor Red; Finish 1 }
function Get-Text($url) { return (Invoke-WebRequest -UseBasicParsing -Uri $url).Content }
# Download a file and check it. $sum: what its checksum has to be. A half-finished or damaged file never gets the real name.
function Get-File($url, $file, $sum, $kind) {
    & curl.exe -fL --retry 5 --retry-delay 3 --progress-bar -o "$file.part" $url
    if ($LASTEXITCODE -ne 0) { Stop-Here "The download didn't work: $url. Check your internet and try again." }
    if ((Get-FileHash -LiteralPath "$file.part" -Algorithm $kind).Hash -ne $sum) { Remove-Item -LiteralPath "$file.part"; Stop-Here "The download is damaged: $url. Try again." }
    Move-Item -Force -LiteralPath "$file.part" $file
}
function Remove-Temp { foreach ($f in 'disk.qcow2', 'iso.img', 'result.img', 'seed') { if (Test-Path $f) { Remove-Item -Recurse -Force $f } } }

trap { Write-Host "$_" -ForegroundColor Red; Finish 1 }
Write-Host ''
Write-Host 'Build a Devium ISO' -ForegroundColor White
Write-Host ''
if ($Version -notmatch '^[A-Za-z0-9._/-]+$' -or $Version.StartsWith('-')) { Stop-Here "That isn't a version name: $Version" }
if ($Repo -notmatch '^https://[A-Za-z0-9._/-]+$') { Stop-Here "That isn't a web address of a repository: $Repo" }
if (@('', 'kdeplasma', 'xfce', 'mac') -notcontains $Edition) { Stop-Here "There is no edition called $Edition. Use kdeplasma, xfce or mac." }
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { Stop-Here 'This needs a 64-bit Intel or AMD computer.' }
if ([Environment]::OSVersion.Version.Build -lt 17763) { Stop-Here 'This needs Windows 11, or Windows 10 version 1809 or newer. Run Windows Update first.' }

if (-not $Edition) {
    if ($Yes) { $Edition = 'kdeplasma' }
    while (-not $Edition) {
        Write-Host '  1  KDE Plasma (the main one)'
        Write-Host '  2  Xfce only (the first one can install Xfce too)'
        Write-Host '  3  Devium for Mac, beta (Intel MacBooks)'
        switch (Read-Host 'Which one? 1, 2 or 3') { '1' { $Edition = 'kdeplasma' } '2' { $Edition = 'xfce' } '3' { $Edition = 'mac' } }
    }
}

# 1. The part of Windows that makes virtual machines fast. It works without, only much slower.
$fast = (Get-CimInstance Win32_OptionalFeature -Filter "Name='HypervisorPlatform'").InstallState -eq 1
if ($env:DEVIUM_BUILD_SLOW) { $fast = $false }      # for tests: do as if that part is off
if (-not $fast -and -not $Yes) {
    Write-Host 'Windows can run the build many times faster if "Windows Hypervisor Platform" is on. It is part of Windows.'
    if ((Read-Host 'Turn it on? Windows asks for permission and you have to restart once. y or n') -match '^y') {
        try { $p = Start-Process dism.exe -ArgumentList '/online', '/enable-feature', '/featurename:HypervisorPlatform', '/all', '/norestart' -Verb RunAs -Wait -PassThru }
        catch { Stop-Here "It wasn't turned on, so nothing was changed." }
        if (@(0, 3010) -notcontains $p.ExitCode) { Stop-Here "Windows couldn't turn it on (code $($p.ExitCode))." }
        Write-Host 'Now restart your computer, then open this file again.' -ForegroundColor Yellow
        Finish 2
    }
}
if ($fast -and -not (Get-CimInstance Win32_ComputerSystem).HypervisorPresent) {
    Write-Host 'Virtualization looks turned off in your BIOS (Intel VT-x or AMD SVM), so this will be slow.' -ForegroundColor Yellow
}

# 2. The virtual machine: QEMU and Arch Linux's own ready-made system
New-Item -ItemType Directory -Force -Path $Work | Out-Null
Set-Location -LiteralPath $Work      # QEMU only gets short names from here on: no trouble with spaces or commas in your user name
Remove-Temp                          # of a build that was stopped halfway
$drive = Get-PSDrive -Name $Work.Substring(0, 1)
$free = [math]::Floor($drive.Free / 1GB)
if ($free -lt $NeedGB) { Stop-Here "Drive $($drive.Name): has $free GB free. Building needs about $NeedGB GB." }
if (-not (Test-Path 'qemu\qemu-system-x86_64.exe')) {
    Say 'Downloading QEMU (runs virtual machines)'
    $site = 'https://qemu.weilnetz.de/w64/'
    $setup = [regex]::Matches((Get-Text $site), 'qemu-w64-setup-\d{8}\.exe') | ForEach-Object { $_.Value } | Sort-Object | Select-Object -Last 1
    if (-not $setup) { Stop-Here "Couldn't find QEMU on $site. Try again later." }
    $sum = (& curl.exe -fsSL "$site$($setup -replace 'exe$', 'sha512')") -join ' '
    if ($sum -notmatch '^[0-9a-fA-F]{128}') { Stop-Here "Couldn't check QEMU's download. Try again later." }
    Get-File "$site$setup" 'qemu-setup.exe' $Matches[0] 'SHA512'
    # only unpacked into this folder, for you: it doesn't need an administrator
    $env:__COMPAT_LAYER = 'RunAsInvoker'
    $p = Start-Process -FilePath (Join-Path $Work 'qemu-setup.exe') -ArgumentList "/S /D=$Work\qemu" -Wait -PassThru
    $env:__COMPAT_LAYER = $null
    if (-not (Test-Path 'qemu\qemu-system-x86_64.exe')) { Stop-Here "QEMU couldn't be unpacked (code $($p.ExitCode))." }
    Remove-Item 'qemu-setup.exe'
}
if (-not (Test-Path 'arch.qcow2')) {
    Say 'Downloading a small Arch Linux to build with'
    $image = 'https://geo.mirror.pkgbuild.com/images/latest/Arch-Linux-x86_64-cloudimg.qcow2'
    $sum = (& curl.exe -fsSL "$image.SHA256") -join ' '
    if ($sum -notmatch '^[0-9a-fA-F]{64}') { Stop-Here "Couldn't check Arch Linux's download. Try again later." }
    Get-File $image 'arch.qcow2' $Matches[0] 'SHA256'
}

# 3. Build in there
if (-not $Out) {
    $downloads = (New-Object -ComObject Shell.Application).NameSpace('shell:Downloads')
    $base = if ($downloads) { $downloads.Self.Path } else { Join-Path $env:USERPROFILE 'Downloads' }
    $Out = Join-Path $base 'Devium'
}
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$Out = (Resolve-Path -LiteralPath $Out).ProviderPath
# The virtual machine runs this when it starts. It gets it from a small drive, and gives the ISO back on another one.
$linux = @'
#!/bin/bash
exec >/dev/ttyS0 2>&1 </dev/null
EDITION='@EDITION@' DEVIUM_WANT='@WANT@' DEVIUM_FROM='@FROM@'
export EDITION PATH=/usr/local/sbin:/usr/local/bin:/usr/bin LANG=C.UTF-8 HOME=/root
result=/dev/disk/by-id/virtio-devium-result iso_drive=/dev/disk/by-id/virtio-devium-iso
finish() { printf '%s\n' "$1" | dd of=$result conv=fsync status=none; sync; systemctl poweroff --force; sleep 60; }
build() (
    set -euo pipefail
    cd /
    echo "==> Getting the build tools"
    printf 'Server = %s\n' 'https://geo.mirror.pkgbuild.com/$repo/os/$arch' 'https://mirrors.kernel.org/archlinux/$repo/os/$arch' \
        'https://mirror.rackspace.com/archlinux/$repo/os/$arch' 'https://fastly.mirror.pkgbuild.com/$repo/os/$arch' > /etc/pacman.d/mirrorlist
    systemctl start pacman-init.service 2>/dev/null || { pacman-key --init; pacman-key --populate archlinux; }
    pacman -Sy --noconfirm --needed archlinux-keyring
    pacman -Su --noconfirm --needed archiso git base-devel
    echo "==> Getting Devium ($DEVIUM_WANT) from $DEVIUM_FROM"
    git clone --quiet --depth 1 --branch "$DEVIUM_WANT" "$DEVIUM_FROM" /devium
    cd /devium
    export DEVIUM_REPO="${DEVIUM_FROM%.git}" DEVIUM_REF="$DEVIUM_WANT"
    if [[ -f docs/releases/$DEVIUM_WANT.md ]]; then DEVIUM_VERSION=$DEVIUM_WANT; else DEVIUM_VERSION=$(date +%Y.%m.%d); fi
    export DEVIUM_VERSION
    bash ./build.sh --clean
    iso=$(ls -t out/devium-*.iso | head -n1)
    echo "==> Copying the ISO to Windows"
    dd if="$iso" of=$iso_drive bs=4M conv=fsync status=none
    df -h --output=used / | tail -n1 | sed 's/^ */Space used while building: /'
    echo "OK $(stat -c %s "$iso") $(sha256sum "$iso" | cut -d' ' -f1) devium-$EDITION-$DEVIUM_VERSION-x86_64.iso" > /root/result
)
build      # not "build && ...": bash would then go on after an error in there
[[ -s /root/result ]] && finish "$(cat /root/result)"
finish FAILED
'@
$linux = $linux.Replace('@EDITION@', $Edition).Replace('@WANT@', $Version).Replace('@FROM@', $Repo).Replace("`r", '') + "`n"
New-Item -ItemType Directory -Path 'seed' | Out-Null
[IO.File]::WriteAllText((Join-Path $Work 'seed\user-data'), $linux)      # no Windows line ends, no mark at the start
[IO.File]::WriteAllText((Join-Path $Work 'seed\meta-data'), "instance-id: devium-$PID`nlocal-hostname: devium-build`n")
& .\qemu\qemu-img.exe create -q -f qcow2 -b arch.qcow2 -F qcow2 disk.qcow2 60G
if ($LASTEXITCODE -ne 0) { Stop-Here "Couldn't make a disk for the virtual machine." }
foreach ($d in @(@('iso.img', 5GB), @('result.img', 1MB))) {
    $s = [IO.File]::Create((Join-Path $Work $d[0])); $s.SetLength($d[1]); $s.Close()
}
$pc = Get-CimInstance Win32_ComputerSystem
$memory = [math]::Max(3072, [math]::Min(8192, [math]::Floor($pc.TotalPhysicalMemory / 1MB / 2)))
$cores = [math]::Max(1, [math]::Min(16, [int]$pc.NumberOfLogicalProcessors))
$accel = if ($fast) { @('-accel', 'whpx,kernel-irqchip=off', '-accel', 'tcg') } else { @('-accel', 'tcg') }
Say "Building $Edition ($Version). This takes about half an hour on a fast computer, and a few hours on an older one. You can keep using your computer, but don't let it sleep."
$ErrorActionPreference = 'Continue'      # what QEMU says on the side is not an error
# -tsc: without it Linux gives its clock 13 ms to prove it works, and on a slow or busy Windows computer that is too short
# ("Kernel panic: IO-APIC + timer doesn't work"). Now it waits as long as it takes.
& .\qemu\qemu-system-x86_64.exe @accel -cpu 'qemu64,-tsc' -m $memory -smp $cores -display none -monitor none -serial stdio -no-reboot `
    -drive 'file=disk.qcow2,if=none,id=system,discard=unmap,cache=unsafe' -device 'virtio-blk-pci,drive=system,bootindex=1' `
    -drive 'file=iso.img,format=raw,if=none,id=iso' -device 'virtio-blk-pci,drive=iso,serial=devium-iso' `
    -drive 'file=result.img,format=raw,if=none,id=result' -device 'virtio-blk-pci,drive=result,serial=devium-result' `
    -drive 'driver=vvfat,dir=seed,label=CIDATA,read-only=on,if=none,id=seed' -device 'virtio-blk-pci,drive=seed' `
    -device virtio-rng-pci -nic user,model=virtio-net-pci
$ErrorActionPreference = 'Stop'
$result = ([Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes((Join-Path $Work 'result.img')), 0, 400) -split "`n")[0].Trim([char]0)
if ($result -notmatch '^OK (\d+) ([0-9a-f]{64}) (devium-[A-Za-z0-9._-]+\.iso)$') {
    Remove-Temp
    Stop-Here 'The build stopped. The reason is a few lines up. Open this file again to retry.'
}
$size, $sum, $iso = [long]$Matches[1], $Matches[2], $Matches[3]
$s = [IO.File]::OpenWrite((Join-Path $Work 'iso.img')); $s.SetLength($size); $s.Close()
$to = Join-Path $Out $iso
Copy-Item -LiteralPath 'iso.img' "$to.part"
if ((Get-FileHash -LiteralPath "$to.part").Hash -ne $sum) { Remove-Item -LiteralPath "$to.part"; Stop-Here 'The ISO was damaged on the way out. Is the drive full?' }
Move-Item -Force -LiteralPath "$to.part" $to
[IO.File]::WriteAllText("$to.sha256", "$sum  $iso`n")
Remove-Temp

Write-Host ''
Write-Host "Done. Your ISO is in $Out" -ForegroundColor Green
if (-not $Yes) { Start-Process explorer.exe -ArgumentList "`"$Out`"" }

# 4. Give the space back
if (-not $Yes -and -not $Cleanup) { $Cleanup = (Read-Host 'Remove the build system to free up space? Your ISO stays. y or n') -match '^y' }
if ($Cleanup) { Say 'Removing the build system'; Set-Location $env:TEMP; Remove-Item -Recurse -Force -LiteralPath $Work }
Finish 0
