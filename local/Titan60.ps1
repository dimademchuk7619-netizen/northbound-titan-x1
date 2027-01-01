# Windows PowerShell 5.1. Measure original settings using Unreal CSV Profiler captures.
[CmdletBinding(DefaultParameterSetName='Run')]
param(
 [Parameter(ParameterSetName='Run',Mandatory)][string]$Project,
 [Parameter(ParameterSetName='Run')][string]$Map,
 [Parameter(ParameterSetName='Run')][string]$Editor='C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe',
 [Parameter(ParameterSetName='Analyze',Mandatory)][string[]]$Csv,
 [Parameter(ParameterSetName='Run')][switch]$Preview
)
$ErrorActionPreference='Stop'
function Measure-TitanCapture([string]$Path,[string]$Label) {
 $lines=Get-Content -LiteralPath $Path
 $peak=0.0; $peakFrame=0; $elapsed=0.0; $peakAt=0.0
 $streak=0; $longest=0; $hitches=0
 $values=New-Object 'System.Collections.Generic.List[double]'
 $rows=$lines | Where-Object { $_.Trim() -and !$_.TrimStart().StartsWith('[') } | ConvertFrom-Csv
 foreach($entry in $rows) {
   $raw=([string]$entry.FrameTime).Trim()
   if($raw -eq 'FrameTime'){continue}
   $ms=[double]::Parse($raw,[Globalization.NumberStyles]::Float,[Globalization.CultureInfo]::InvariantCulture)
   if(!($ms -gt 0) -or [double]::IsInfinity($ms)){throw 'Invalid frame duration'}
   if($ms -gt $peak){
     $peak=$ms; $peakFrame=$values.Count+1; $peakAt=$elapsed
   }
   if($ms -gt (1000.0/60)){
     $streak++
     if($streak -gt $longest){$longest=$streak}
   }else{$streak=0}
   if($ms -ge 50){$hitches++}
   $elapsed+=$ms
   $values.Add($ms)
 }
 $n=$values.Count
 if($n -lt 60){throw 'Capture at least 60 frames'}
 $values.Sort()
 $sum=($values | Measure-Object -Sum).Sum
 $within=@($values | Where-Object {$_ -le (1000.0/60)}).Count
 [pscustomobject]@{
  Profile=$Label; Frames=$n; Seconds=[math]::Round($sum/1000,2)
  MeanFPS=[math]::Round(1000*$n/$sum,2)
  P95ms=$values[[int][math]::Ceiling(.95*$n)-1]
  P99ms=$values[[int][math]::Ceiling(.99*$n)-1]
  AllFramesWithin60Budget=($within -eq $n)
  Within60Pct=[math]::Round(100*$within/$n,2)
  WorstFrame=$peakFrame; WorstMs=$peak
  WorstStartSec=[math]::Round($peakAt/1000,4)
  LongestOverBudgetFrames=$longest; FramesAtLeast50ms=$hitches
  OverBudget=$n-$within; Source=$Path
 }
}
if($Csv){
 foreach($file in $Csv){ Measure-TitanCapture $file ([IO.Path]::GetFileNameWithoutExtension($file)) }
 return
}
$launcher=Join-Path $PSScriptRoot 'TitanLocal.ps1'
if(!$Preview){
 $Project=(Get-Item -LiteralPath $Project).FullName
 $folder=Join-Path (Split-Path $Project) 'Saved\Profiling\CSV'
 $report=Join-Path $env:LOCALAPPDATA ("Titan60-"+[guid]::NewGuid().ToString('N')+'.csv')
 Write-Host "Frame report: $report"
}
foreach($mode in 'Original'){
 $argsMap=@{Project=$Project;Map=$Map;Editor=$Editor}
 if($Preview){ & $launcher @argsMap -Preview; continue }
 $old=@(Get-ChildItem -LiteralPath $folder -Filter '*.csv' -File -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
 Write-Host "$mode - warm up, run csvprofile start, repeat the route, run csvprofile stop, wait for save, then exit."
 & $launcher @argsMap -Launch
 $new=@(Get-ChildItem -LiteralPath $folder -Filter '*.csv' -File | Where-Object {$_.FullName -notin $old})
 if($new.Count -ne 1){throw "Expected exactly one new capture in $folder. Use -Csv to analyze files manually."}
 $row=Measure-TitanCapture $new[0].FullName $mode
 $row | Export-Csv -LiteralPath $report -NoTypeInformation -Append
 $row | Format-List
}
