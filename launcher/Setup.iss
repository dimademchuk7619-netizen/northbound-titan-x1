[Setup]
AppName=NORTHBOUND TITAN X1
AppVersion=1.1.0
DefaultDirName={localappdata}\Programs\NorthboundTitan
PrivilegesRequired=lowest
OutputDir=out
OutputBaseFilename=TitanSetup
WizardStyle=modern
UninstallDisplayIcon={app}\Titan.exe
[Files]
Source: "Titan.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{userprograms}\NORTHBOUND TITAN X1"; Filename: "{app}\Titan.exe"
