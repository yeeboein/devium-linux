<# :
@echo off
rem Build a Devium ISO on Windows 10 or 11. Double-click this file, or see docs/BUILDING.md.
setlocal
set "DEVIUM_SELF=%~f0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "& ([scriptblock]::Create([IO.File]::ReadAllText($env:DEVIUM_SELF))) %*"
exit /b %ERRORLEVEL%
#>
# It makes a small, separate Arch Linux inside WSL (Windows' own way to run Linux), builds the ISO in there and puts it
# in your Downloads folder. Other Linux systems you have in WSL are left alone.
param(
    [string]$Edition = '',   # empty: ask
    [string]$Version = 'main',                                           # a branch or a release, like gamma5
    [string]$Repo = 'https://github.com/yeeboein/devium-linux',          # or your own copy (fork)
    [string]$Out = '',                                                   # empty: Downloads\Devium
    [switch]$Yes,                                                        # don't ask anything
    [switch]$Cleanup                                                     # remove the build system afterwards
)
$Name = 'DeviumBuild'
$NeedGB = 25
$env:WSL_UTF8 = '1'

function Say($text) { Write-Host "==> $text" -ForegroundColor Cyan }
function Finish($code) {
    if (-not $Yes) { Read-Host 'Press Enter to close' | Out-Null }
    exit $code
}
function Stop-Here($text) { Write-Host $text -ForegroundColor Red; Finish 1 }
function Test-Wsl { $null | wsl.exe --status | Out-Null; return ($LASTEXITCODE -eq 0) }
function Test-Builder { return @($null | wsl.exe --list --quiet | ForEach-Object { "$_".Trim() }) -contains $Name }

Write-Host ''
Write-Host 'Build a Devium ISO' -ForegroundColor White
Write-Host ''
if ($Version -notmatch '^[A-Za-z0-9._/-]+$' -or $Version.StartsWith('-')) { Stop-Here "That isn't a version name: $Version" }
if ($Repo -notmatch '^https://[A-Za-z0-9._/-]+$') { Stop-Here "That isn't a web address of a repository: $Repo" }
if (@('', 'kdeplasma', 'xfce', 'mac') -notcontains $Edition) { Stop-Here "There is no edition called $Edition. Use kdeplasma, xfce or mac." }
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { Stop-Here 'This needs a 64-bit Intel or AMD computer.' }
if ([Environment]::OSVersion.Version.Build -lt 19041) { Stop-Here 'This needs Windows 11, or Windows 10 version 2004 or newer. Run Windows Update first.' }

if (-not $Edition) {
    if ($Yes) { $Edition = 'kdeplasma' }
    while (-not $Edition) {
        Write-Host '  1  KDE Plasma (the main one)'
        Write-Host '  2  Xfce (lighter, for old laptops)'
        Write-Host '  3  Devium for Mac, beta (Intel MacBooks)'
        switch (Read-Host 'Which one? 1, 2 or 3') { '1' { $Edition = 'kdeplasma' } '2' { $Edition = 'xfce' } '3' { $Edition = 'mac' } }
    }
}

# 1. WSL
if (-not (Test-Wsl)) {
    Say 'Turning on WSL (Linux inside Windows). Windows will ask for permission.'
    try { Start-Process wsl.exe -ArgumentList '--install', '--no-distribution' -Verb RunAs -Wait } catch { Stop-Here "WSL wasn't turned on, so nothing was changed." }
    Write-Host ''
    Write-Host 'Now restart your computer, then open this file again.' -ForegroundColor Yellow
    Write-Host 'Seeing this again after a restart? Turn on virtualization in your BIOS (Intel VT-x or AMD SVM).'
    Finish 2
}

# 2. A Linux system just for building
$drive = Get-PSDrive -Name $env:LOCALAPPDATA.Substring(0, 1)
$free = [math]::Floor($drive.Free / 1GB)
if (-not (Test-Builder)) {
    if ($free -lt $NeedGB) { Stop-Here "Drive $($drive.Name): has $free GB free. Building needs about $NeedGB GB." }
    Say 'Downloading a small Arch Linux to build with'
    wsl.exe --install archlinux --name $Name --no-launch --version 2
    if (-not (Test-Builder)) {
        Say 'Updating WSL and trying again'
        wsl.exe --update
        wsl.exe --install archlinux --name $Name --no-launch --version 2
    }
    if (-not (Test-Builder)) { Stop-Here "Windows couldn't set up Arch Linux. Check your internet, run Windows Update and turn on virtualization in your BIOS, then try again." }
}

# 3. Build in there
if (-not $Out) {
    $downloads = (New-Object -ComObject Shell.Application).NameSpace('shell:Downloads')
    $base = if ($downloads) { $downloads.Self.Path } else { Join-Path $env:USERPROFILE 'Downloads' }
    $Out = Join-Path $base 'Devium'
}
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$Out = (Resolve-Path -LiteralPath $Out).ProviderPath
$linux = @'
set -euo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/bin LANG=C.UTF-8
cd /
if [[ ! -f /var/lib/devium-build-ready ]]; then
    echo "==> Getting the build tools"
    pacman-key --init
    pacman-key --populate archlinux
    printf 'Server = %s\n' 'https://geo.mirror.pkgbuild.com/$repo/os/$arch' 'https://mirrors.kernel.org/archlinux/$repo/os/$arch' \
        'https://mirror.rackspace.com/archlinux/$repo/os/$arch' 'https://fastly.mirror.pkgbuild.com/$repo/os/$arch' > /etc/pacman.d/mirrorlist
fi
pacman -Sy --noconfirm --needed archlinux-keyring
pacman -Su --noconfirm --needed archiso git base-devel
touch /var/lib/devium-build-ready
echo "==> Getting Devium ($DEVIUM_WANT) from $DEVIUM_FROM"
rm -rf /devium
git clone --quiet --depth 1 --branch "$DEVIUM_WANT" "$DEVIUM_FROM" /devium
cd /devium
export DEVIUM_REPO="${DEVIUM_FROM%.git}" DEVIUM_REF="$DEVIUM_WANT"
if [[ -f docs/releases/$DEVIUM_WANT.md ]]; then DEVIUM_VERSION=$DEVIUM_WANT; else DEVIUM_VERSION=$(date +%Y.%m.%d); fi
export DEVIUM_VERSION
bash ./build.sh --clean
name="devium-$EDITION-$DEVIUM_VERSION-x86_64.iso"
echo "==> Copying $name to Windows"
iso=$(ls -t out/devium-*.iso | head -n1)
cp "$iso" "$DEVIUM_OUT/$name.part"
sum=$(sha256sum "$iso" | cut -d' ' -f1)
[[ $(sha256sum "$DEVIUM_OUT/$name.part" | cut -d' ' -f1) == "$sum" ]] || { echo "The copy is damaged. Is the drive full?"; rm -f "$DEVIUM_OUT/$name.part"; exit 1; }
mv -f "$DEVIUM_OUT/$name.part" "$DEVIUM_OUT/$name"
printf '%s  %s\n' "$sum" "$name" > "$DEVIUM_OUT/$name.sha256"
df -h --output=used / | tail -n1 | sed 's/^ */Space used while building: /'
cd /
rm -rf /devium
'@
$script = Join-Path $env:TEMP "devium-build-$PID.sh"
[IO.File]::WriteAllText($script, $linux.Replace("`r", '') + "`n")      # no Windows line ends, no mark at the start
$env:EDITION = $Edition
$env:DEVIUM_WANT = $Version
$env:DEVIUM_FROM = $Repo
$env:DEVIUM_OUT = $Out
$env:DEVIUM_SH = $script
$old = $env:WSLENV
$env:WSLENV = 'EDITION/u:DEVIUM_WANT/u:DEVIUM_FROM/u:DEVIUM_OUT/up:DEVIUM_SH/up'
Say "Building $Edition ($Version). This takes about 20 minutes on a fast computer, and over an hour on an older one. You can keep using your computer, but don't let it sleep."
wsl.exe -d $Name -u root --cd / --exec bash -c 'IFS=; exec bash $DEVIUM_SH'      # IFS=: spaces in the path are fine
$code = $LASTEXITCODE
$env:WSLENV = $old
Remove-Item -LiteralPath $script -ErrorAction SilentlyContinue
if ($code -ne 0) { Stop-Here "The build stopped (code $code). The reason is a few lines up. Open this file again to retry." }

Write-Host ''
Write-Host "Done. Your ISO is in $Out" -ForegroundColor Green
if (-not $Yes) { Start-Process explorer.exe -ArgumentList "`"$Out`"" }

# 4. Give the space back
if (-not $Yes -and -not $Cleanup) { $Cleanup = (Read-Host 'Remove the build system to free up space? Your ISO stays. y or n') -match '^y' }
if ($Cleanup) { Say 'Removing the build system'; wsl.exe --unregister $Name }
Finish 0
