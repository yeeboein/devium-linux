<# :
@echo off
rem Build a Devium ISO on Windows 10 or 11. Double-click this file, or see docs/BUILDING.md.
setlocal
set "DEVIUM_SELF=%~f0"
rem started from PowerShell 7, its list of modules would reach the older PowerShell below, which can't load them
set "PSModulePath="
if "%~1"=="" start "" powershell.exe -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -Command "& ([scriptblock]::Create([IO.File]::ReadAllText($env:DEVIUM_SELF))) -Window"
if "%~1"=="" exit /b 0
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "& ([scriptblock]::Create([IO.File]::ReadAllText($env:DEVIUM_SELF))) %*"
exit /b %ERRORLEVEL%
#>
# Double-clicked, it opens a window. With any option, or -Ask, it works in the console.
# It starts a small virtual machine with Arch Linux (no WSL, nothing to install), builds the ISO in there and puts it in your
# Downloads folder. Everything it needs is in one folder, %LOCALAPPDATA%\DeviumBuild, which it can remove afterwards.
param(
    [string]$Edition = '',   # empty: ask
    [string]$Version = 'main',                                           # a branch or a release, like gamma5.5
    [string]$Repo = 'https://github.com/yeeboein/devium-linux',          # or your own copy (fork)
    [string]$Out = '',                                                   # empty: Downloads\Devium
    [string]$Work = '',                                                  # where it works; empty: your own app folder
    [switch]$Yes,                                                        # don't ask anything
    [switch]$Ask,                                                        # ask in the console, no window
    [switch]$Window,
    [switch]$Cleanup                                                     # remove the build system afterwards
)
if (-not $Work) { $Work = Join-Path $env:LOCALAPPDATA 'DeviumBuild' }
$NeedGB = 30
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

function Get-Downloads {
    $downloads = (New-Object -ComObject Shell.Application).NameSpace('shell:Downloads')
    if ($downloads) { return $downloads.Self.Path }
    return Join-Path $env:USERPROFILE 'Downloads'
}
function Get-Problem {      # why this computer can't do it, or nothing
    if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { return 'This needs a 64-bit Intel or AMD computer.' }
    if ([Environment]::OSVersion.Version.Build -lt 17763) { return 'This needs Windows 11, or Windows 10 version 1809 or newer. Run Windows Update first.' }
}
function Test-Fast {      # the part of Windows that makes virtual machines fast. It works without, only much slower
    if ($env:DEVIUM_BUILD_SLOW) { return $false }      # for tests: do as if that part is off
    return (Get-CimInstance Win32_OptionalFeature -Filter "Name='HypervisorPlatform'").InstallState -eq 1
}
function Start-TurnOnFast { return Start-Process dism.exe -ArgumentList '/online', '/enable-feature', '/featurename:HypervisorPlatform', '/all', '/norestart' -Verb RunAs -PassThru }
function Read-New($file, [long]$from) {      # what came into a file that is still being written
    if (-not (Test-Path -LiteralPath $file)) { return '', $from }
    $s = [IO.File]::Open($file, 'Open', 'Read', 'ReadWrite, Delete')
    try {
        if ($s.Length -le $from) { return '', $from }
        $s.Position = $from
        $b = New-Object byte[] ([math]::Min(4MB, $s.Length - $from))
        $n = $s.Read($b, 0, $b.Length)
        return ([Text.Encoding]::UTF8.GetString($b, 0, $n) -replace '\x1b\[[0-9;?]*[@-~]', ''), ($from + $n)
    } finally { $s.Close() }
}
function Get-Reason($log) {      # the reason in normal words
    $from = $log.LastIndexOf('==> Getting the build tools'); if ($from -ge 0) { $log = $log.Substring($from) }      # not what Linux says while it starts
    if ($log -match 'Remote branch .* not found') { return 'That version does not exist.' }
    if ($log -match 'No space left on device|not enough free disk space|I/O error') { return 'The drive is full. Make some room and try again.' }
    if ($log -match 'invalid or corrupted (package|database)|is unknown trust') { return 'A download was damaged, or Arch Linux is updating its servers right now. Try again in an hour.' }
    if ($log -match 'Could not resolve host|failed retrieving file|failed to synchronize|Connection timed out|Failed to connect|Failure while downloading|Operation too slow') { return "A download didn't work. Check your internet and try again. What you already have is kept." }
    if ($log -match 'Out of memory|oom-kill') { return 'There was not enough memory. Close other programs and try again.' }
    $last = @($log -split "[\r\n]+" | Where-Object { $_ -match '(?i)\berror\b' }) | Select-Object -Last 1
    if ($last) { return "The build stopped at: $($last.Trim())" }
    return 'The build stopped.'
}

if ($Window) {
    Add-Type -Namespace Devium -Name Native -MemberDefinition '[DllImport("kernel32.dll")] public static extern System.IntPtr GetConsoleWindow(); [DllImport("user32.dll")] public static extern bool ShowWindow(System.IntPtr h, int how); [DllImport("dwmapi.dll")] public static extern int DwmSetWindowAttribute(System.IntPtr h, int what, ref int value, int size);'
    [Devium.Native]::ShowWindow([Devium.Native]::GetConsoleWindow(), 0) | Out-Null
    Add-Type -AssemblyName PresentationFramework, PresentationCore, WindowsBase, System.Windows.Forms
    [xml]$look = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation" xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="Build Devium" Width="820" Height="720" MinWidth="680" MinHeight="460" WindowStartupLocation="CenterScreen"
        Background="#1d2129" Foreground="#e6e9ef" FontFamily="Segoe UI" FontSize="14" UseLayoutRounding="True">
  <Window.TaskbarItemInfo><TaskbarItemInfo x:Name="Task"/></Window.TaskbarItemInfo>
  <Window.Resources>
    <LinearGradientBrush x:Key="Glow" StartPoint="0,0" EndPoint="1,0"><GradientStop Color="#8fb4d8" Offset="0"/><GradientStop Color="#b4a7e0" Offset="1"/></LinearGradientBrush>
    <Style TargetType="Button">
      <Setter Property="Foreground" Value="#e6e9ef"/><Setter Property="Background" Value="#2c323d"/><Setter Property="Padding" Value="18,9"/>
      <Setter Property="Margin" Value="0,0,10,0"/><Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="Button">
        <Border x:Name="b" CornerRadius="10" Background="{TemplateBinding Background}" Padding="{TemplateBinding Padding}" BorderThickness="2" BorderBrush="Transparent">
          <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/></Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Opacity" Value="0.85"/></Trigger>
          <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#ffffff"/></Trigger>
          <Trigger Property="IsEnabled" Value="False"><Setter TargetName="b" Property="Opacity" Value="0.4"/></Trigger>
        </ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter>
    </Style>
    <Style x:Key="Main" TargetType="Button" BasedOn="{StaticResource {x:Type Button}}">
      <Setter Property="Background" Value="{StaticResource Glow}"/><Setter Property="Foreground" Value="#14171d"/><Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Padding" Value="28,11"/>
    </Style>
    <Style x:Key="Card" TargetType="RadioButton">
      <Setter Property="Foreground" Value="#e6e9ef"/><Setter Property="Margin" Value="0,0,10,0"/><Setter Property="Cursor" Value="Hand"/>
      <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="RadioButton">
        <Border x:Name="b" CornerRadius="12" Background="#262b35" Padding="16,12" BorderThickness="2" BorderBrush="#323945"><ContentPresenter/></Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Background" Value="#2d333f"/></Trigger>
          <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#ffffff"/></Trigger>
          <Trigger Property="IsChecked" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="{StaticResource Glow}"/><Setter TargetName="b" Property="Background" Value="#2d3542"/></Trigger>
        </ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter>
    </Style>
    <Style x:Key="Pill" TargetType="RadioButton" BasedOn="{StaticResource Card}">
      <Setter Property="Margin" Value="0,0,8,8"/>
      <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="RadioButton">
        <Border x:Name="b" CornerRadius="16" Background="#262b35" Padding="14,6" BorderThickness="2" BorderBrush="#323945"><ContentPresenter/></Border>
        <ControlTemplate.Triggers>
          <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Background" Value="#2d333f"/></Trigger>
          <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="#ffffff"/></Trigger>
          <Trigger Property="IsChecked" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="{StaticResource Glow}"/><Setter TargetName="b" Property="Background" Value="#2d3542"/></Trigger>
        </ControlTemplate.Triggers></ControlTemplate></Setter.Value></Setter>
    </Style>
    <Style x:Key="Head" TargetType="TextBlock"><Setter Property="FontWeight" Value="SemiBold"/><Setter Property="FontSize" Value="15"/><Setter Property="Margin" Value="0,20,0,8"/></Style>
    <Style x:Key="Soft" TargetType="TextBlock"><Setter Property="Foreground" Value="#9aa3b2"/><Setter Property="TextWrapping" Value="Wrap"/></Style>
    <Style TargetType="ScrollBar">
      <Setter Property="Width" Value="10"/><Setter Property="MinWidth" Value="10"/>
      <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="ScrollBar">
        <Track x:Name="PART_Track" IsDirectionReversed="True"><Track.Thumb><Thumb><Thumb.Template><ControlTemplate TargetType="Thumb">
          <Border CornerRadius="4" Background="#4a5363" Margin="2,0"/></ControlTemplate></Thumb.Template></Thumb></Track.Thumb></Track>
      </ControlTemplate></Setter.Value></Setter>
    </Style>
    <Style TargetType="ProgressBar">
      <Setter Property="Template"><Setter.Value><ControlTemplate TargetType="ProgressBar">
        <Grid><Border x:Name="PART_Track" CornerRadius="7" Background="#2c323d"/>
          <Border x:Name="PART_Indicator" CornerRadius="7" HorizontalAlignment="Left" Background="{StaticResource Glow}"/></Grid>
      </ControlTemplate></Setter.Value></Setter>
    </Style>
  </Window.Resources>
  <Grid Margin="30,24,30,22">
    <DockPanel x:Name="Choose">
      <StackPanel DockPanel.Dock="Bottom" Orientation="Horizontal" Margin="0,18,0,0">
        <Button x:Name="Start" Style="{StaticResource Main}" IsDefault="True">Start</Button>
        <Button x:Name="Clean" Visibility="Collapsed">Remove the build system</Button>
      </StackPanel>
      <ScrollViewer VerticalScrollBarVisibility="Auto"><StackPanel>
        <TextBlock FontSize="28" FontWeight="Bold">Build Devium</TextBlock>
        <TextBlock Style="{StaticResource Soft}" Margin="0,4,0,0">Makes the file (ISO) that you put on a USB stick. It installs nothing on your computer and doesn't use WSL.</TextBlock>
        <Border x:Name="Trouble" Visibility="Collapsed" CornerRadius="12" Background="#4a2a30" Padding="16,12" Margin="0,16,0,0"><TextBlock x:Name="TroubleText" TextWrapping="Wrap"/></Border>
        <Border x:Name="Slow" Visibility="Collapsed" CornerRadius="12" Background="#3a3424" Padding="16,12" Margin="0,16,0,0"><StackPanel>
          <TextBlock x:Name="SlowText" TextWrapping="Wrap"/>
          <Button x:Name="TurnOn" HorizontalAlignment="Left" Margin="0,10,0,0">Turn on the fast mode</Button></StackPanel></Border>
        <TextBlock Style="{StaticResource Head}">Which one?</TextBlock>
        <UniformGrid Rows="1">
          <RadioButton x:Name="Kde" GroupName="edition" IsChecked="True" Style="{StaticResource Card}"><StackPanel><TextBlock FontWeight="SemiBold">KDE Plasma</TextBlock><TextBlock Style="{StaticResource Soft}">The main one. Take this if you are not sure.</TextBlock></StackPanel></RadioButton>
          <RadioButton x:Name="Xfce" GroupName="edition" Style="{StaticResource Card}"><StackPanel><TextBlock FontWeight="SemiBold">Xfce</TextBlock><TextBlock Style="{StaticResource Soft}">Lighter, for old computers.</TextBlock></StackPanel></RadioButton>
          <RadioButton x:Name="Mac" GroupName="edition" Style="{StaticResource Card}" Margin="0"><StackPanel><TextBlock FontWeight="SemiBold">Mac (beta)</TextBlock><TextBlock Style="{StaticResource Soft}">For Intel MacBooks.</TextBlock></StackPanel></RadioButton>
        </UniformGrid>
        <TextBlock Style="{StaticResource Head}">Which version?</TextBlock>
        <WrapPanel x:Name="Versions"/>
        <TextBlock Style="{StaticResource Soft}">Newest has everything made so far, also things that aren't finished. The others are the test versions with a name.</TextBlock>
        <TextBlock Style="{StaticResource Head}">Where should the ISO go?</TextBlock>
        <DockPanel><Button x:Name="Browse" DockPanel.Dock="Right" Margin="10,0,0,0">Change...</Button>
          <Border CornerRadius="10" Background="#262b35" Padding="14,9"><TextBlock x:Name="Where" TextTrimming="CharacterEllipsis"/></Border></DockPanel>
        <StackPanel x:Name="DriveBox" Visibility="Collapsed"><TextBlock Style="{StaticResource Head}">Which drive may it use while it builds?</TextBlock><WrapPanel x:Name="Drives"/></StackPanel>
        <TextBlock x:Name="Facts" Style="{StaticResource Soft}" Margin="0,16,0,0"/>
      </StackPanel></ScrollViewer>
    </DockPanel>
    <DockPanel x:Name="Busy" Visibility="Collapsed">
      <StackPanel DockPanel.Dock="Bottom" Orientation="Horizontal" Margin="0,18,0,0">
        <Button x:Name="Again" Style="{StaticResource Main}" Visibility="Collapsed">Try again</Button>
        <Button x:Name="Folder" Style="{StaticResource Main}" Visibility="Collapsed">Show the ISO</Button>
        <Button x:Name="Usb" Visibility="Collapsed">How to put it on a USB stick</Button>
        <Button x:Name="Stop">Stop</Button>
        <Button x:Name="Back" Visibility="Collapsed">Back</Button>
        <Button x:Name="Copy">Copy the details</Button>
      </StackPanel>
      <StackPanel DockPanel.Dock="Top">
        <TextBlock x:Name="Title" FontSize="28" FontWeight="Bold" TextWrapping="Wrap"/>
        <TextBlock x:Name="Under" Style="{StaticResource Soft}" Margin="0,4,0,16" MinHeight="38"/>
        <Grid><ProgressBar x:Name="Bar" Height="14" Maximum="100"/></Grid>
        <DockPanel Margin="0,8,0,14"><TextBlock x:Name="Time" DockPanel.Dock="Right" Style="{StaticResource Soft}"/><TextBlock x:Name="Percent" FontWeight="SemiBold"/></DockPanel>
        <StackPanel x:Name="Steps"/>
      </StackPanel>
      <Expander x:Name="More" Header="Details" Foreground="#9aa3b2" Margin="0,12,0,0">
        <TextBox x:Name="Log" IsReadOnly="True" Background="#14171d" Foreground="#c5ccd8" BorderThickness="0" FontFamily="Consolas" FontSize="12" Padding="10" Margin="0,8,0,0"
                 VerticalScrollBarVisibility="Auto" TextWrapping="Wrap"/>
      </Expander>
    </DockPanel>
  </Grid>
</Window>
'@
    $win = [Windows.Markup.XamlReader]::Load((New-Object Xml.XmlNodeReader $look))
    $ui = @{}
    $look.SelectNodes('//*') | ForEach-Object { $n = $_.GetAttribute('Name', 'http://schemas.microsoft.com/winfx/2006/xaml'); if ($n -and $win.FindName($n)) { $ui[$n] = $win.FindName($n) } }
    function Show($name, $yes) { $ui[$name].Visibility = if ($yes) { 'Visible' } else { 'Collapsed' } }
    # what the build says when a step begins, from how much to how much it goes, and how many minutes it usually takes
    $steps = @(
        @{ name = 'Get the tools'; when = '==> Downloading QEMU'; from = 0; to = 3; minutes = 1 },
        @{ name = ''; when = '==> Downloading a small Arch'; from = 3; to = 7; minutes = 2 },
        @{ name = 'Start a small Linux'; when = '==> Building \w+ \('; from = 7; to = 9; minutes = 2 },
        @{ name = ''; when = '==> Getting the build tools'; from = 9; to = 16; minutes = 4 },
        @{ name = 'Get Devium'; when = '==> Getting Devium \('; from = 16; to = 19; minutes = 2 },
        @{ name = 'Make the installer'; when = '==> Building the Devium installer'; from = 19; to = 42; minutes = 9 },
        @{ name = 'Put all the apps in'; when = '==> Building the ISO \('; from = 42; to = 62; minutes = 7 },
        @{ name = 'Pack it'; when = 'Parallel mksquashfs'; from = 62; to = 95; minutes = 9 },
        @{ name = 'Check it and save it'; when = '==> Copying the ISO'; from = 95; to = 100; minutes = 2 })
    $now = @{ asked = $null; asker = $null; speed = $null; iso = ''; job = $null; at = 0; step = -1; since = (Get-Date); start = (Get-Date); share = 0.0; most = 0.0; tail = ''; file = ''; size = 0; dism = $null; note = ''; out = $(if ($Out) { $Out } else { Join-Path (Get-Downloads) 'Devium' }) }
    $logFile = Join-Path $env:TEMP 'devium-build.txt'
    foreach ($s in $steps) {
        if (-not $s.name) { continue }
        $t = New-Object Windows.Controls.TextBlock; $t.Margin = '0,3,0,3'; $t.FontSize = 15; $s.line = $t
        [void]$ui.Steps.Children.Add($t)
    }
    function Show-Steps($bad) {
        for ($i = 0; $i -lt $steps.Count; $i++) {
            if (-not $steps[$i].line) { continue }
            $end = $i; while ($end + 1 -lt $steps.Count -and -not $steps[$end + 1].name) { $end++ }      # a step can have two parts
            $here = $now.step -ge $i -and $now.step -le $end
            $sign, $colour = if ($now.step -gt $end) { [char]0x2713, '#8fd6a4' } elseif ($here -and $bad) { [char]0x2715, '#ff9aa5' } elseif ($here) { [char]0x25CF, '#b4a7e0' } else { [char]0x25CB, '#6d7686' }
            $steps[$i].line.Text = "$sign   $($steps[$i].name)"
            $steps[$i].line.Foreground = $colour
            $steps[$i].line.FontWeight = if ($here) { 'SemiBold' } else { 'Normal' }
        }
    }
    function New-Pill($panel, $group, $text, $value, $on) {
        $r = New-Object Windows.Controls.RadioButton
        $r.Style = $win.FindResource('Pill'); $r.GroupName = $group; $r.Content = $text; $r.Tag = $value; $r.IsChecked = $on
        [void]$panel.Children.Add($r)
    }
    function Get-Pill($panel) { foreach ($r in $panel.Children) { if ($r.IsChecked) { return $r.Tag } } }
    function Get-WorkFolder { $d = Get-Pill $ui.Drives; if ($d) { return $d }; return $Work }
    function Show-Choose {
        Show 'Busy' $false; Show 'Choose' $true
        $ui.Where.Text = $now.out
        Show 'Clean' ((Test-Path (Join-Path (Get-WorkFolder) 'arch.qcow2')) -or (Test-Path (Join-Path (Get-WorkFolder) 'lock')))
        $win.TaskbarItemInfo.ProgressState = 'None'
    }
    function Read-Computer {
        $home1 = $Work.Substring(0, 1)
        $ui.Drives.Children.Clear()
        $enough = $false
        foreach ($d in [IO.DriveInfo]::GetDrives()) {
            if ($d.DriveType -ne 'Fixed' -or -not $d.IsReady -or $d.DriveFormat -ne 'NTFS') { continue }
            $own, $gb = ($d.Name.Substring(0, 1) -eq $home1), [math]::Floor($d.AvailableFreeSpace / 1GB)
            if ($gb -lt $NeedGB) { continue }
            New-Pill $ui.Drives 'drive' "$($d.Name.Substring(0, 2))  $gb GB free" $(if ($own) { $Work } else { Join-Path $d.Name 'DeviumBuild' }) ($own -or -not $enough)
            $enough = $true
        }
        Show 'DriveBox' ($ui.Drives.Children.Count -gt 1 -or ($ui.Drives.Children.Count -eq 1 -and (Get-Pill $ui.Drives) -ne $Work))
        $problem = Get-Problem
        if (-not $problem -and -not $enough) { $problem = "Building needs about $NeedGB GB of free space, and no drive has that much. Make some room and open this again." }
        Show 'Trouble' $problem; $ui.TroubleText.Text = "$problem"; $ui.Start.IsEnabled = -not $problem
        $ui.Facts.Text = 'Looking at how fast this computer can do it...'
        if (-not $now.asked) {      # Windows takes some seconds to answer this, so not while you wait
            $now.asker = [PowerShell]::Create().AddScript("function Test-Fast {$(${function:Test-Fast})}; Test-Fast; (Get-CimInstance Win32_ComputerSystem).HypervisorPresent")
            $now.asked = $now.asker.BeginInvoke()
            $look2.Start()
        } elseif ($now.speed) { Show-Speed }
    }
    function Show-Speed {
        $fast, $on = $now.speed
        $ui.SlowText.Text = if (-not $fast) { 'It will be slow (many hours), because a part of Windows is off: "Windows Hypervisor Platform". Windows asks for permission to turn it on, and you restart once.' }
            else { 'It may be slow: virtualization looks turned off in your BIOS. It is called Intel VT-x, AMD-V or SVM Mode there.' }
        Show 'Slow' ($ui.Start.IsEnabled -and (-not $fast -or -not $on))
        Show 'TurnOn' (-not $fast)
        $ui.Facts.Text = "It takes about $(if ($fast) { 'half an hour on a fast computer, and a few hours on an old one' } else { 'a night this way' }). You can keep using your computer, and it won't fall asleep."
    }
    $look2 = New-Object Windows.Threading.DispatcherTimer; $look2.Interval = [TimeSpan]::FromMilliseconds(300)
    $look2.Add_Tick({
        if (-not $now.asked.IsCompleted) { return }
        $look2.Stop()
        try { $a = @($now.asker.EndInvoke($now.asked)) } catch { $a = @() }
        $now.speed = if ($a.Count -eq 2) { [bool]$a[0], [bool]$a[1] } else { $true, $true }      # no answer: don't say anything
        Show-Speed
    })
    function Ask($text, $yes, $no) {      # a question in the window's own look
        $d = New-Object Windows.Window; $d.Title = 'Build Devium'; $d.Owner = $win; $d.WindowStartupLocation = 'CenterOwner'; $d.ShowInTaskbar = $false
        $d.WindowStyle = 'None'; $d.AllowsTransparency = $true; $d.Background = [Windows.Media.Brushes]::Transparent; $d.SizeToContent = 'WidthAndHeight'
        $d.Resources = $win.Resources; $d.Foreground = $win.Foreground; $d.FontFamily = $win.FontFamily; $d.FontSize = 14
        $b = New-Object Windows.Controls.Border; $b.CornerRadius = 16; $b.Padding = 26; $b.Background = '#2a303b'; $b.BorderBrush = '#4a5363'; $b.BorderThickness = 1
        $all = New-Object Windows.Controls.StackPanel; $t = New-Object Windows.Controls.TextBlock; $t.Text = $text; $t.TextWrapping = 'Wrap'; $t.MaxWidth = 400; $t.Margin = '0,0,0,20'; $t.FontSize = 15
        $row = New-Object Windows.Controls.StackPanel; $row.Orientation = 'Horizontal'
        $y = New-Object Windows.Controls.Button; $y.Name = 'Yes'; $y.Content = $yes; $y.Style = $win.FindResource('Main'); $y.Add_Click({ $d.DialogResult = $true })
        $n = New-Object Windows.Controls.Button; $n.Name = 'No'; $n.Content = $no; $n.IsCancel = $true
        [void]$row.Children.Add($y); [void]$row.Children.Add($n); [void]$all.Children.Add($t); [void]$all.Children.Add($row); $b.Child = $all; $d.Content = $b
        $n.Focus() | Out-Null
        return $d.ShowDialog() -eq $true
    }
    function Start-Build {
        $env:DEVIUM_DO_EDITION = if ($ui.Xfce.IsChecked) { 'xfce' } elseif ($ui.Mac.IsChecked) { 'mac' } else { 'kdeplasma' }
        $env:DEVIUM_DO_VERSION = Get-Pill $ui.Versions
        $env:DEVIUM_DO_OUT, $env:DEVIUM_DO_WORK, $env:DEVIUM_DO_REPO = $now.out, (Get-WorkFolder), $Repo
        $do = '& ([scriptblock]::Create([IO.File]::ReadAllText($env:DEVIUM_SELF))) -Yes -Edition $env:DEVIUM_DO_EDITION -Version $env:DEVIUM_DO_VERSION -Out $env:DEVIUM_DO_OUT -Work $env:DEVIUM_DO_WORK -Repo $env:DEVIUM_DO_REPO'
        $now.job = Start-Process powershell.exe -ArgumentList "-NoProfile -ExecutionPolicy Bypass -Command `"$do`"" -WindowStyle Hidden -PassThru -RedirectStandardOutput $logFile -RedirectStandardError "$logFile.2"
        $null = $now.job.Handle
        $now.at, $now.step, $now.share, $now.most, $now.tail, $now.file, $now.note, $now.start, $now.since = 0, 0, 0.0, 0.0, '', '', '', (Get-Date), (Get-Date)
        $ui.Log.Clear(); $ui.Bar.Value = 0
        $ui.Title.Text = 'Building Devium'
        $ui.Under.Text = 'You can keep using your computer. If it stops halfway, what was downloaded is kept.'
        foreach ($b in 'Again', 'Folder', 'Usb', 'Back') { Show $b $false }
        Show 'Stop' $true; Show 'Choose' $false; Show 'Busy' $true; Show-Steps
        $win.TaskbarItemInfo.ProgressState = 'Normal'
        $clock.Start()
    }
    function Stop-Build { if ($now.job -and -not $now.job.HasExited) { & taskkill.exe /f /t /pid $now.job.Id 2>&1 | Out-Null; $now.job.WaitForExit() } }
    function End-Build($title, $under, $good) {
        $clock.Stop()
        $ui.Title.Text, $ui.Under.Text = $title, $under
        Show 'Stop' $false; Show 'Back' $true
        foreach ($b in 'Folder', 'Usb') { Show $b $good }
        Show 'Again' (-not $good)
        if ($good) { $now.step = $steps.Count; $ui.Bar.Value = 100; $ui.Percent.Text = '100%' }
        Show-Steps (-not $good)
        $win.TaskbarItemInfo.ProgressState = if ($good) { 'None' } else { 'Error' }
        if ($good) { [Media.SystemSounds]::Asterisk.Play() } else { [Media.SystemSounds]::Exclamation.Play() }
        $now.job = $null
        [void]$win.Activate()
    }
    function Read-Build {
        $over = $now.job.HasExited
        do {
            $new, $now.at = Read-New $logFile $now.at
            if (-not $new) { break }
            $now.tail += $new
            for ($i = $now.step; $i -lt $steps.Count; $i++) {      # did a next step begin?
                if ($i -lt 0) { continue }
                $m = [regex]::Matches($now.tail, $steps[$i].when)
                if ($m.Count -and ($i -gt $now.step)) { $now.step, $now.since, $now.share = $i, (Get-Date), 0.0; $now.tail = $now.tail.Substring($m[0].Index) }
            }
            if ($now.tail -match "didn't start\. Building") { $now.note = "It didn't start the fast way, so it goes on the slower and safer way." }
            if ($now.tail -match 'Size: (\d+) (\S+)') { $now.size, $now.file = [long]$Matches[1], $Matches[2] }
            if ($now.step -ge 2) { $now.file = '' }
            $how = switch ($now.step) { 7 { '\]\s*(\d+)/(\d+)\s+\d+%' } 5 { '\[\s*(\d+)(%)\]' } default { '\(\s*(\d+)/(\d+)\) (?:installing|upgrading)' } }
            $m = [regex]::Matches($now.tail, $how)
            if ($m.Count) { $g = $m[$m.Count - 1].Groups; $now.share = [double]$g[1].Value / $(if ($g[2].Value -eq '%') { 100 } else { [math]::Max(1, [double]$g[2].Value) }) }
            if ($now.tail.Length -gt 40000) { $now.tail = $now.tail.Substring($now.tail.Length - 20000) }
            $clean = $new -replace '\r+\n', "`n" -replace '[^\r\n]*\r(?!\n)', ''      # only the last of a line that counts up
            if ($ui.Log.Text.Length -gt 400000) { $ui.Log.Text = $ui.Log.Text.Substring(200000) }
            $ui.Log.AppendText($clean); $ui.Log.ScrollToEnd()
        } while ($true)
        if ($now.file -and $now.size) {
            $part = Join-Path $env:DEVIUM_DO_WORK "$($now.file).part"
            if (Test-Path -LiteralPath $part) { $now.share = [math]::Min(1, (New-Object IO.FileInfo $part).Length / $now.size) }
        }
        $s = $steps[[math]::Min([math]::Max(0, $now.step), $steps.Count - 1)]
        $usual = 0.9 * (1 - [math]::Exp(-((Get-Date) - $now.since).TotalMinutes / $s.minutes))      # when a step doesn't count, go by time
        $share = if ($now.share -gt 0) { $now.share } else { $usual }
        $now.most = [math]::Max($now.most, $s.from + ($s.to - $s.from) * $share)
        $ui.Bar.Value = $now.most; $ui.Percent.Text = "$([math]::Floor($now.most))%"
        $win.TaskbarItemInfo.ProgressValue = $now.most / 100
        $t = (Get-Date) - $now.start
        $ui.Time.Text = if ($t.TotalHours -ge 1) { "$([math]::Floor($t.TotalHours)) h $($t.Minutes) min so far" } else { "$($t.Minutes) min $($t.Seconds) s so far" }
        if ($now.note) { $ui.Under.Text = $now.note }
        Show-Steps
        if (-not $over) { return }
        if ($now.job.ExitCode -eq 0 -and $now.tail -match 'ISO: (devium-[A-Za-z0-9._-]+\.iso)') { $now.iso = $Matches[1]; End-Build 'Your ISO is ready' "$($now.iso) is in $($now.out). Next, put it on a USB stick." $true; return }
        $why = if ($now.tail -match '(?s).*Stopped: ([^\r\n]+)') { $Matches[1] } else { "It stopped without a reason. $((Get-Content -LiteralPath "$logFile.2" -ErrorAction SilentlyContinue | Select-Object -Last 1))" }
        End-Build "It didn't work this time" $why $false
    }
    $clock = New-Object Windows.Threading.DispatcherTimer; $clock.Interval = [TimeSpan]::FromMilliseconds(700)
    $clock.Add_Tick({ try { Read-Build } catch { $ui.Log.AppendText("`n(window: $_)`n") } })
    $wait = New-Object Windows.Threading.DispatcherTimer; $wait.Interval = [TimeSpan]::FromSeconds(1)      # until Windows turned its part on
    $wait.Add_Tick({
        if (-not $now.dism.HasExited) { return }
        $wait.Stop(); $ui.TurnOn.IsEnabled = $true
        if (@(0, 3010) -contains $now.dism.ExitCode) {
            $ui.SlowText.Text = "It's on. Restart your computer, then open this file again."; Show 'TurnOn' $false
            if (Ask "It's on. Windows has to restart once. Save your work first. Restart now?" 'Restart now' 'Later') { & shutdown.exe /r /t 5 }
        } else { $ui.SlowText.Text = "Windows couldn't turn it on (code $($now.dism.ExitCode)). It still works, only slowly." }
    })
    $ui.TurnOn.Add_Click({ try { $now.dism = Start-TurnOnFast; $null = $now.dism.Handle; $ui.TurnOn.IsEnabled = $false; $ui.SlowText.Text = 'Windows is turning it on. This takes a minute.'; $wait.Start() } catch { $ui.SlowText.Text = "It wasn't turned on, so nothing was changed. It still works, only slowly." } })
    $ui.Start.Add_Click({ Start-Build })
    $ui.Again.Add_Click({ Start-Build })
    $ui.Back.Add_Click({ Read-Computer; Show-Choose })
    $ui.Browse.Add_Click({
        $f = New-Object Windows.Forms.FolderBrowserDialog; $f.Description = 'Where should the ISO go?'
        if ($f.ShowDialog() -eq 'OK') { $now.out = $f.SelectedPath; $ui.Where.Text = $now.out }
    })
    $ui.Stop.Add_Click({
        if (Ask 'Stop the build? What was downloaded is kept for next time.' 'Stop it' 'Go on') { Stop-Build; End-Build 'Stopped' 'You stopped it. What was downloaded is kept, so the next time is faster.' $false }
    })
    $ui.Folder.Add_Click({ Start-Process explorer.exe -ArgumentList "/select,`"$(Join-Path $now.out $now.iso)`"" })
    $ui.Usb.Add_Click({ Start-Process 'https://github.com/yeeboein/devium-linux/blob/main/docs/BUILDING.md#put-it-on-a-usb-stick' })
    $ui.Copy.Add_Click({ try { [Windows.Clipboard]::SetText("$($ui.Title.Text): $($ui.Under.Text)`r`n`r`n" + $ui.Log.Text.Substring([math]::Max(0, $ui.Log.Text.Length - 20000))); $ui.Copy.Content = 'Copied' } catch { } })
    $ui.Clean.Add_Click({
        $f = Get-WorkFolder
        if (-not (Ask "Remove $($f)? Your ISOs stay. The next build downloads everything again." 'Remove it' 'Keep it')) { return }
        try { Remove-Item -Recurse -Force -LiteralPath $f; $ui.Facts.Text = 'Removed.' } catch { $ui.Facts.Text = "Couldn't remove all of it: $_" }
        Show-Choose
    })
    $win.Add_Closing({
        if (-not $now.job -or $now.job.HasExited) { return }
        if (Ask 'Stop the build and close? What was downloaded is kept for next time.' 'Stop and close' 'Go on') { Stop-Build } else { $_.Cancel = $true }
    })
    New-Pill $ui.Versions 'version' 'Newest' 'main' $true
    $web = New-Object Net.WebClient; $web.Headers['User-Agent'] = 'devium-builder'
    $web.Add_DownloadStringCompleted({
        if ($_.Error -or $_.Cancelled) { return }      # no internet: Newest is enough
        try { ($_.Result | ConvertFrom-Json) | Where-Object { $_.tag_name -match '^gamma[0-9.]+$' } | Select-Object -First 3 | ForEach-Object { New-Pill $ui.Versions 'version' ($_.tag_name -replace '^gamma', 'Gamma ') $_.tag_name $false } } catch { }
    })
    $win.Add_ContentRendered({
        $dark = 1; [void][Devium.Native]::DwmSetWindowAttribute((New-Object Windows.Interop.WindowInteropHelper $win).Handle, 20, [ref]$dark, 4)
        $web.DownloadStringAsync([Uri]($Repo -replace '^https://github\.com/', 'https://api.github.com/repos/' -replace '\.git$', '' -replace '$', '/releases?per_page=10'))
    })
    # its own icon instead of PowerShell's
    $v = New-Object Windows.Media.DrawingVisual; $c = $v.RenderOpen()
    $c.DrawRoundedRectangle($win.FindResource('Glow'), $null, (New-Object Windows.Rect 4, 4, 56, 56), 15, 15)
    $c.DrawGeometry([Windows.Media.Brushes]::White, $null, [Windows.Media.Geometry]::Parse('M30,14 L36,14 L36,32 L43,32 L33,43 L23,32 L30,32 Z M18,46 L48,46 L48,51 L18,51 Z')); $c.Close()
    $icon = New-Object Windows.Media.Imaging.RenderTargetBitmap 64, 64, 96, 96, ([Windows.Media.PixelFormats]::Pbgra32); $icon.Render($v); $win.Icon = $icon
    $win.Height = [math]::Min($win.Height, [Windows.SystemParameters]::WorkArea.Height)      # small laptops
    Read-Computer; Show-Choose
    trap { [void][Windows.MessageBox]::Show("$_", 'Build Devium'); exit 1 }
    [void]$win.ShowDialog()
    exit 0
}

function Say($text) { Write-Host "==> $text" -ForegroundColor Cyan }
function Finish($code) {
    if (-not $Yes) { Read-Host 'Press Enter to close' | Out-Null }
    exit $code
}
function Stop-Here($text) { Write-Host "Stopped: $text" -ForegroundColor Red; Finish 1 }
function Get-Text($url) { return (Invoke-WebRequest -UseBasicParsing -Uri $url).Content }
# Download a file and check it. $sum: what its checksum has to be. A half-finished or damaged file never gets the real name.
function Get-File($url, $file, $sum, $kind) {
    $size = @(& curl.exe -fsSIL $url | Select-String '^content-length: *(\d+)') | Select-Object -Last 1
    if ($size) { Write-Host "Size: $($size.Matches[0].Groups[1].Value) $file" }
    foreach ($try in 1, 2) {      # goes on where it stopped last time; if that doesn't fit, once more from the start
        & curl.exe -fL -C - --retry 5 --retry-delay 3 --progress-bar -o "$file.part" $url
        $worked = $LASTEXITCODE
        if ((Test-Path "$file.part") -and (Get-FileHash -LiteralPath "$file.part" -Algorithm $kind).Hash -eq $sum) { Move-Item -Force -LiteralPath "$file.part" $file; return }
        if ($worked -notin 0, 22, 33, 36) { Stop-Here "The download didn't work: $url. Check your internet and try again. It goes on where it stopped." }
        Remove-Item -Force -ErrorAction SilentlyContinue "$file.part"
    }
    Stop-Here "The download is damaged: $url. Try again."
}
function Remove-Temp {      # Windows can hold a file for some seconds after a program closed. That's no reason to stop.
    foreach ($f in 'disk.qcow2', 'iso.img', 'result.img', 'seed', 'serial.log', 'qemu-says.txt', 'qemu-out.txt') {
        foreach ($try in 1..20) { if (-not (Test-Path $f)) { break }; try { Remove-Item -Recurse -Force $f; break } catch { Start-Sleep -Milliseconds 500 } }
    }
}

trap { Write-Host "Stopped: $_" -ForegroundColor Red; Finish 1 }
Write-Host ''
Write-Host 'Build a Devium ISO' -ForegroundColor White
Write-Host ''
if ($Version -notmatch '^[A-Za-z0-9._/-]+$' -or $Version.StartsWith('-')) { Stop-Here "That isn't a version name: $Version" }
if ($Repo -notmatch '^https://[A-Za-z0-9._/-]+$') { Stop-Here "That isn't a web address of a repository: $Repo" }
if (@('', 'kdeplasma', 'xfce', 'mac') -notcontains $Edition) { Stop-Here "There is no edition called $Edition. Use kdeplasma, xfce or mac." }
$problem = Get-Problem
if ($problem) { Stop-Here $problem }

if (-not $Edition) {
    if ($Yes) { $Edition = 'kdeplasma' }
    while (-not $Edition) {
        Write-Host '  1  KDE Plasma (the main one)'
        Write-Host '  2  Xfce only (the first one can install Xfce too)'
        Write-Host '  3  Devium for Mac, beta (Intel MacBooks)'
        switch (Read-Host 'Which one? 1, 2 or 3') { '1' { $Edition = 'kdeplasma' } '2' { $Edition = 'xfce' } '3' { $Edition = 'mac' } }
    }
}

# 1. Fast or slow
$fast = Test-Fast
if (-not $fast -and -not $Yes) {
    Write-Host 'Windows can run the build many times faster if "Windows Hypervisor Platform" is on. It is part of Windows.'
    if ((Read-Host 'Turn it on? Windows asks for permission and you have to restart once. y or n') -match '^y') {
        try { $p = Start-TurnOnFast; $p.WaitForExit() }
        catch { Stop-Here "It wasn't turned on, so nothing was changed." }
        if (@(0, 3010) -notcontains $p.ExitCode) { Stop-Here "Windows couldn't turn it on (code $($p.ExitCode))." }
        Write-Host 'Now restart your computer, then open this file again.' -ForegroundColor Yellow
        Finish 2
    }
}
$pc = Get-CimInstance Win32_ComputerSystem
if ($fast -and -not $pc.HypervisorPresent) {
    Write-Host 'Virtualization looks turned off in your BIOS (Intel VT-x or AMD SVM), so this will be slow.' -ForegroundColor Yellow
}

# 2. The virtual machine: QEMU and Arch Linux's own ready-made system
New-Item -ItemType Directory -Force -Path $Work | Out-Null
$Work = (Resolve-Path -LiteralPath $Work).ProviderPath
Set-Location -LiteralPath $Work      # QEMU only gets short names from here on: no trouble with spaces or commas in your user name
try { $lock = [IO.File]::Open((Join-Path $Work 'lock'), 'OpenOrCreate', 'ReadWrite', 'None') } catch { Stop-Here 'Another build is still running. Wait until it is done, or stop it first.' }
# a virtual machine of ours that was left behind by a build that was closed: it would keep the files busy
Get-Process qemu-system-x86_64 -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq (Join-Path $Work 'qemu\qemu-system-x86_64.exe') } | ForEach-Object { $_.Kill(); $_.WaitForExit() }
Remove-Temp
$drive = Get-PSDrive -Name $Work.Substring(0, 1)
$free = [math]::Floor($drive.Free / 1GB)
if ($free -lt $NeedGB) { Stop-Here "Drive $($drive.Name): has $free GB free. Building needs about $NeedGB GB." }
try {      # the computer stays awake while this runs; the screen may still turn off
    Add-Type -Namespace Devium -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);'
    [Devium.Power]::SetThreadExecutionState([uint32]2147483649) | Out-Null
} catch { Write-Host "Your computer might go to sleep by itself. Don't let it." -ForegroundColor Yellow }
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
if (-not $Out) { $Out = Join-Path (Get-Downloads) 'Devium' }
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
    p=/dev/disk/by-id/virtio-devium-packages      # packages of the last time, so a second build downloads much less
    if [[ -e $p ]]; then
        mkdir -p /var/cache/pacman/pkg
        [[ $(blkid -o value -s TYPE $p) == ext4 ]] || mkfs.ext4 -q -F $p
        e2fsck -p $p >/dev/null || true
        mount $p /var/cache/pacman/pkg || { mkfs.ext4 -q -F $p; mount $p /var/cache/pacman/pkg; }
        [[ $(df --output=pcent /var/cache/pacman/pkg | tail -n1 | tr -dc 0-9) -lt 80 ]] || rm -f /var/cache/pacman/pkg/*.pkg.tar.*
        echo "Packages kept from last time: $(find /var/cache/pacman/pkg -name '*.pkg.tar.zst' | wc -l)"
    fi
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
if (-not (Test-Path 'packages.qcow2')) { & .\qemu\qemu-img.exe create -q -f qcow2 packages.qcow2 20G; if ($LASTEXITCODE -ne 0) { Stop-Here "Couldn't make a disk for the packages." } }
$total = [math]::Floor($pc.TotalPhysicalMemory / 1MB)
$unused = [math]::Floor((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1KB) - 1024
$memory = [int][math]::Max(3072, [math]::Min(8192, [math]::Min([math]::Floor($total / 2), $unused)))
$cores = [math]::Max(1, [math]::Min(16, [int]$pc.NumberOfLogicalProcessors))

function Start-Machine($fast) {      # returns what the machine said, or 'stuck' when Linux didn't start
    Remove-Temp
    New-Item -ItemType Directory -Path 'seed' | Out-Null
    [IO.File]::WriteAllText((Join-Path $Work 'seed\user-data'), $linux)      # no Windows line ends, no mark at the start
    [IO.File]::WriteAllText((Join-Path $Work 'seed\meta-data'), "instance-id: devium-$PID`nlocal-hostname: devium-build`n")
    & .\qemu\qemu-img.exe create -q -f qcow2 -b arch.qcow2 -F qcow2 disk.qcow2 60G
    if ($LASTEXITCODE -ne 0) { Stop-Here "Couldn't make a disk for the virtual machine." }
    foreach ($d in @(@('iso.img', 5GB), @('result.img', 1MB))) {
        $s = [IO.File]::Create((Join-Path $Work $d[0])); $s.SetLength($d[1]); $s.Close()
    }
    $accel = if ($fast) { '-accel whpx,kernel-irqchip=off -accel tcg' } else { '-accel tcg' }
    # -tsc: without it Linux gives its clock 13 ms to prove it works, and on a slow or busy Windows computer that is too short
    # ("Kernel panic: IO-APIC + timer doesn't work"). Now it waits as long as it takes.
    $words = "$accel -cpu qemu64,-tsc -m $memory -smp $cores -display none -monitor none -no-reboot " +
        '-chardev file,id=says,path=serial.log -serial chardev:says ' +
        '-drive file=disk.qcow2,if=none,id=system,discard=unmap,cache=unsafe -device virtio-blk-pci,drive=system,bootindex=1 ' +
        '-drive file=packages.qcow2,if=none,id=packages,discard=unmap -device virtio-blk-pci,drive=packages,serial=devium-packages ' +
        '-drive file=iso.img,format=raw,if=none,id=iso -device virtio-blk-pci,drive=iso,serial=devium-iso ' +
        '-drive file=result.img,format=raw,if=none,id=result -device virtio-blk-pci,drive=result,serial=devium-result ' +
        '-drive driver=vvfat,dir=seed,label=CIDATA,read-only=on,if=none,id=seed -device virtio-blk-pci,drive=seed ' +
        '-device virtio-rng-pci -nic user,model=virtio-net-pci'
    $m = Start-Process -FilePath (Join-Path $Work 'qemu\qemu-system-x86_64.exe') -ArgumentList $words -WorkingDirectory $Work -NoNewWindow -PassThru `
        -RedirectStandardOutput (Join-Path $Work 'qemu-out.txt') -RedirectStandardError (Join-Path $Work 'qemu-says.txt')
    $null = $m.Handle
    $begin, $at, $last, $up, $stuck = (Get-Date), 0, '', $false, $false
    try {
        while ($true) {
            $over = $m.HasExited
            $new, $at = Read-New (Join-Path $Work 'serial.log') $at
            if ($new) {
                [Console]::Write($new)
                $last = ($last + $new); if ($last.Length -gt 60000) { $last = $last.Substring($last.Length - 40000) }
                if ($last -match '==> Getting the build tools') { $up = $true }
                if (-not $up -and $last -match 'Kernel panic - not syncing') { $stuck = $true; break }
            } elseif ($over) { break }
            if ($fast -and -not $up -and ((Get-Date) - $begin).TotalMinutes -gt 10) { $stuck = $true; break }
            if (-not $new) { Start-Sleep -Milliseconds 400 }
        }
    } finally { if (-not $m.HasExited) { $m.Kill(); $m.WaitForExit() } }
    if ($stuck -or -not $up) {
        $says = "$(Get-Content -Raw 'qemu-says.txt')".Trim()
        if ($says) { Write-Host $says }
        if ($says -match 'cannot allocate|[Nn]ot enough|[Pp]aging file|No space') { Stop-Here 'There was not enough memory for the virtual machine. Close other programs and try again.' }
        return 'stuck', $last
    }
    return ([Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes((Join-Path $Work 'result.img')), 0, 400) -split "`n")[0].Trim([char]0), $last
}
Say "Building $Edition ($Version). This takes about half an hour on a fast computer, and a few hours on an older one. You can keep using your computer."
$result, $log = Start-Machine $fast
if ($result -eq 'stuck') {
    Write-Host ''
    Say "The small Linux didn't start. Building $Edition ($Version) again, the slower and safer way."
    $result, $log = Start-Machine $false
}
if ($result -eq 'stuck') { Remove-Temp; Stop-Here "The small Linux didn't start, two times. Restart your computer and try again." }
if ($result -notmatch '^OK (\d+) ([0-9a-f]{64}) (devium-[A-Za-z0-9._-]+\.iso)$') {
    Remove-Temp
    Write-Host ''
    Stop-Here (Get-Reason $log)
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
Write-Host "ISO: $iso"
Write-Host "Done. Your ISO is in $Out" -ForegroundColor Green
if (-not $Yes) { Start-Process explorer.exe -ArgumentList "`"$Out`"" }

# 4. Give the space back
if (-not $Yes -and -not $Cleanup) { $Cleanup = (Read-Host 'Remove the build system to free up space? Your ISO stays. y or n') -match '^y' }
if ($Cleanup) { Say 'Removing the build system'; $lock.Close(); Set-Location $env:TEMP; try { Remove-Item -Recurse -Force -LiteralPath $Work } catch { Say "Some of it is still in use. You can delete $Work later." } }
Finish 0
