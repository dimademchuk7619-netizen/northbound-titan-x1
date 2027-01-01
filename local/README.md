# TITAN LOCAL R04

Run from the extracted folder in Windows PowerShell. Use a trusted UE 5.8 project.
No quality presets or overlay commands are supplied. Preview first.

```powershell
.\Titan60.ps1 -Project 'C:\Games\Example\Example.uproject' -Preview
.\Titan60.ps1 -Project 'C:\Games\Example\Example.uproject'
```

Replace the example path. Optionally add -Map /Game/Maps/Example and -Editor with the full UnrealEditor.exe path.
Warm up the level, open the UE console and enter `csvprofile start`.
Repeat a 60-second route. Enter `csvprofile stop`, wait for the file to finish writing, then exit.
The launcher expects one new uncompressed CSV under Saved/Profiling/CSV.
To analyze existing captures without starting UE, use `.\Titan60.ps1 -Csv .\before.csv,.\after.csv`.

FrameTime must be positive milliseconds, with decimal point. WorstFrame is one-based.
WorstStartSec is relative to capture start. OverBudget counts frames over 1000/60 ms.
Compare P99ms and LongestOverBudgetFrames over repeated runs on the same route.
The console prints paths under LOCALAPPDATA for the frame report and separate system CSV.
System samples cover the entire session, roughly every two seconds plus collection time.
Blank optional counters are unavailable. These machine-wide counters cannot attribute individual stalls to UE.
This is a diagnostic tool. No Windows tuning, graphics overrides or FPS guarantees.
