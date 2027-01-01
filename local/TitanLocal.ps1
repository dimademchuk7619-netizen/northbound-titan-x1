# Windows PowerShell 5.1+. Default action is read-only inventory.
[CmdletBinding()]
param(
 [string]$Project,
 [string]$Editor='C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe',
 [string]$Map,
 [switch]$Preview,
 [switch]$Launch
)
$ErrorActionPreference='Stop'
if ($Map -and $Map -notmatch '^/Game/[\w/]+$') { throw 'Expected /Game/Folder/Level' }
if ($Preview -and $Launch) { throw 'Choose Preview or Launch' }
# Preserve user settings. Do not inject rendering commands or overlays.
$Preset='Original'
if ($Launch -or $Preview) {
 if (!$Project -or $Project -notmatch '\.uproject$' -or $Project -match '["\r\n]') {
   throw 'Provide a .uproject file'
 }
 if ($Launch) {
   if (!(Test-Path -LiteralPath $Editor -PathType Leaf)) { throw 'UE editor not found' }
   $Project=(Get-Item -LiteralPath $Project).FullName
 }
 $line='"'+$Project+'"'
 if($Map){ $line+=' '+$Map }
 $line+=' -game'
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
   Write-Warning 'Low memory headroom. Consider closing unused applications.'
 }
 Start-Sleep -Seconds 5
}
