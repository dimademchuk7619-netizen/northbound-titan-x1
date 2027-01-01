# Windows PowerShell 5.1+. Default action is read-only inventory.
[CmdletBinding()]
param(
 [string]$Project,
 [ValidateSet('Large','Balanced','Quality')][string]$Preset='Large',
 [string]$Editor='C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe',
 [string]$Map,
 [switch]$Preview,
 [switch]$Launch
)
$ErrorActionPreference='Stop'
if ($Map -and $Map -notmatch '^/Game/[\w/]+$') { throw 'Expected /Game/Folder/Level' }
if ($Preview -and $Launch) { throw 'Choose Preview or Launch' }
$scale,$level,$shadow = switch ($Preset) {
 Large { 60; 0; 0 }
 Balanced { 75; 1; 0 }
 Quality { 100; 2; 1 }
}
$commands=@(
 "sg.ViewDistanceQuality $level","sg.ShadowQuality $shadow",
 "sg.TextureQuality $level","sg.FoliageQuality $level",
 "sg.EffectsQuality $level","sg.PostProcessQuality $level",
 "sg.GlobalIlluminationQuality $shadow","sg.ReflectionQuality $shadow",
 "r.ScreenPercentage $scale"
)
$commands += 'stat fps','stat unit','stat streaming'
if ($Launch -or $Preview) {
 if (!$Project -or $Project -notmatch '\.uproject$' -or $Project -match '["\r\n]') {
   throw 'Provide a .uproject file'
 }
 if ($Launch) {
   if (!(Test-Path -LiteralPath $Editor -PathType Leaf)) { throw 'UE editor not found' }
   $Project=(Get-Item -LiteralPath $Project).FullName
 }
 $line='"'+$Project+'" '+$Map+' -game -windowed -ResX=1280 -ResY=720 -ExecCmds="'+($commands -join ',')+'"'
 if ($Preview) { return $line }
}
$pc=Get-CimInstance Win32_ComputerSystem
$ram=@(Get-CimInstance Win32_PhysicalMemory | Select-Object DeviceLocator,PartNumber,ConfiguredClockSpeed,
 @{n='GiB';e={$_.Capacity/1GB}})
$inventory=[ordered]@{
 Model=$pc.Model; SKU=$pc.SystemSKUNumber
 Modules=$ram; AutomaticPagefile=$pc.AutomaticManagedPagefile
 GPU=@((Get-CimInstance Win32_VideoController).Name)
}
$inventory | ConvertTo-Json -Depth 4
if (!$Launch) { return }
$log=Join-Path $env:LOCALAPPDATA ('TitanLocal-'+$Preset+'-'+[guid]::NewGuid().ToString('N')+'.csv')
Write-Host "Memory log: $log"
$ue=Start-Process -FilePath $Editor -ArgumentList $line -PassThru
while (!$ue.HasExited) {
 $m=Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory
 $ue.Refresh()
 if ($ue.HasExited) { break }
 $row=[pscustomobject]@{
   UTC=[datetime]::UtcNow.ToString('o')
   AvailableMiB=$m.AvailableMBytes
   CommitFreeMiB=[math]::Round(($m.CommitLimit-$m.CommittedBytes)/1MB)
   UEWorkingMiB=[math]::Round($ue.WorkingSet64/1MB)
 }
 $row | Export-Csv -LiteralPath $log -Append -NoTypeInformation
 if ($row.AvailableMiB -lt 1536 -or $row.CommitFreeMiB -lt 2048) {
   Write-Warning 'Low memory headroom. Reduce loaded regions or close unused applications.'
 }
 Start-Sleep -Seconds 5
}
