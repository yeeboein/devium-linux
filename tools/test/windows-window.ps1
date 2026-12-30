# Uses the window of build-on-windows.cmd the way a person does: opens it, picks Xfce, starts, looks, stops, tries again, closes it.
# It stops before an ISO is made. Pictures go to the log as text.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Windows.Forms, System.Drawing
$A = [Windows.Automation.AutomationElement]; $bad = 0
function Say($ok, $what) { if ($ok) { "ok     $what" } else { "WRONG  $what"; $script:bad = 1 } }
function Pic($name) {
    $s = [Windows.Forms.SystemInformation]::VirtualScreen; $b = New-Object Drawing.Bitmap $s.Width, $s.Height
    $g = [Drawing.Graphics]::FromImage($b); $g.CopyFromScreen($s.X, $s.Y, 0, 0, $b.Size)
    $m = New-Object IO.MemoryStream; $b.Save($m, [Drawing.Imaging.ImageFormat]::Jpeg); "@@ $name"; [Convert]::ToBase64String($m.ToArray())
}
function Find($from, $prop, $value, $seconds) {
    $c = New-Object Windows.Automation.PropertyCondition $prop, $value; $until = (Get-Date).AddSeconds($seconds)
    do { $e = $from.FindFirst('Descendants', $c); if ($e) { return $e }; Start-Sleep -Milliseconds 300 } while ((Get-Date) -lt $until)
}
function Click($id) { $e = Find $w $A::AutomationIdProperty $id 5; if (-not $e) { throw "no $id" }; $e.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke() }
function Text($id) { $e = Find $w $A::AutomationIdProperty $id 3; if ($e) { $e.Current.Name } }
function Answer($word) {      # the button of the question, not the words on it
    $q = Find $w $A::ClassNameProperty '#32770' 6; if (-not $q) { $q = Find $A::RootElement $A::ClassNameProperty '#32770' 2 }; if (-not $q) { throw "no question" }
    $c = New-Object Windows.Automation.AndCondition (New-Object Windows.Automation.PropertyCondition $A::NameProperty, $word), (New-Object Windows.Automation.PropertyCondition $A::ControlTypeProperty, ([Windows.Automation.ControlType]::Button))
    $e = $q.FindFirst('Descendants', $c); if (-not $e) { throw "no $word" }
    $e.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()
}
function Wait-For($pattern, $minutes) {
    $until = (Get-Date).AddMinutes($minutes)
    while ((Get-Date) -lt $until) {
        Start-Sleep 2
        $s = [IO.File]::Open("$env:TEMP\devium-build.txt", 'Open', 'Read', 'ReadWrite, Delete'); $script:log = (New-Object IO.StreamReader $s).ReadToEnd(); $s.Close()
        if ($log -match $pattern) { return $true }
        if ($log -match 'Stopped: ') { return $false }
    }
    return $false
}
try {
    cmd.exe /c "$PWD\build-on-windows.cmd"
    Say ($LASTEXITCODE -eq 0) 'the black window goes away by itself'
    foreach ($i in 1..40) { $w = Find $A::RootElement $A::NameProperty 'Build Devium' 1; if ($w) { break } }
    Say $w 'the window opens'
    $e = Find $w $A::AutomationIdProperty 'Start' 5; Say $e.Current.IsEnabled 'it can start right away'
    Start-Sleep 9; Pic '1-choose'
    Say (Find $w $A::NameProperty 'Newest' 5) 'it can build the newest'
    Say ($null -ne ($w.FindAll('Descendants', [Windows.Automation.Condition]::TrueCondition) | Where-Object { $_.Current.Name -match '^Gamma \d' })) 'and the named versions'
    "drive and speed: $(Text 'Facts') $(Text 'SlowText')"
    (Find $w $A::AutomationIdProperty 'Xfce' 5).GetCurrentPattern([Windows.Automation.SelectionItemPattern]::Pattern).Select()
    Click 'Start'; Start-Sleep 8; Pic '2-starts'
    Say (Wait-For '==> Getting the build tools' 12) "Linux starts: $(Text 'Percent'), $(Text 'Time')"
    Start-Sleep 12; (Find $w $A::AutomationIdProperty 'More' 3).GetCurrentPattern([Windows.Automation.ExpandCollapsePattern]::Pattern).Expand(); Start-Sleep 1; Pic '3-details'
    Say (Wait-For '==> Installing build tools' 8) "it gets Devium: $(Text 'Percent'), $(Text 'Time')"; Start-Sleep 2; Pic '4-further'
    Click 'Stop'; Start-Sleep 1; Pic '5-sure'; Answer 'Yes'; Start-Sleep 3; Pic '6-stopped'
    Say ((Text 'Title') -eq 'Stopped') "it says: $(Text 'Title'). $(Text 'Under')"
    Say (-not (Get-Process qemu-system-x86_64 -ErrorAction SilentlyContinue)) 'and the virtual machine is gone'
    Click 'Again'
    Say (Wait-For 'Packages kept from last time: [1-9]' 12) "the second time it has packages already: $([regex]::Match($log, 'Packages kept.*').Value)"
    $w.GetCurrentPattern([Windows.Automation.WindowPattern]::Pattern).Close(); Answer 'Yes'; Start-Sleep 4
    Say (-not (Get-Process qemu-system-x86_64 -ErrorAction SilentlyContinue) -and -not (Find $A::RootElement $A::NameProperty 'Build Devium' 1)) 'closing it stops everything'
    "a version that doesn't exist, in the console:"
    $said = cmd.exe /c "$PWD\build-on-windows.cmd -Edition xfce -Version nothere99 -Yes 2>&1" | Out-String
    Say ($LASTEXITCODE -eq 1 -and $said -match 'Stopped: That version does not exist') "a clear reason: $([regex]::Match($said, 'Stopped:.*').Value)"
} catch { "WRONG  $_ $($_.ScriptStackTrace)"; $bad = 1; Pic '9-wrong' }
"the end of the log:"; if ($log) { ($log -replace '\x1b\[[0-9;?]*[a-zA-Z]', '') -split "[\r\n]+" | Select-Object -Last 12 }; Get-Content "$env:TEMP\devium-build.txt.2" -ErrorAction SilentlyContinue | Select-String -NotMatch '#|%' | Select-Object -Last 8
Get-ChildItem "$env:LOCALAPPDATA\DeviumBuild" -ErrorAction SilentlyContinue | Format-Table Name, Length
exit $bad
