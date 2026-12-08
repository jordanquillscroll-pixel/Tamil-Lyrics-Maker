; Inno Setup 6 Script for Tamil Lyrics PPT Maker
; Produces: dist_installer\TamilLyricsPPTMaker_Setup.exe

#define MyAppName "Tamil Lyrics PPT Maker"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Tamil Lyrics PPT Maker"
#define MyAppExeName "TamilLyricsPPTMaker.exe"

[Setup]
AppId={{8F3D2A9E-4B1C-4E7A-9C6D-5A2E1B8F0D44}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=dist_installer
OutputBaseFilename=TamilLyricsPPTMaker_Setup
SetupIconFile=assets\app_icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\TamilLyricsPPTMaker\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\_internal\assets\app_icon.ico"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\_internal\assets\app_icon.ico"

[Registry]
; Associate .tlppt project files with Tamil Lyrics PPT Maker
Root: HKA; Subkey: "Software\Classes\.tlppt"; ValueType: string; ValueName: ""; ValueData: "TamilLyricsPPTProject"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\TamilLyricsPPTProject"; ValueType: string; ValueName: ""; ValueData: "Tamil Lyrics PPT Maker Project"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\TamilLyricsPPTProject\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#MyAppExeName},0"
Root: HKA; Subkey: "Software\Classes\TamilLyricsPPTProject\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppExeName}"" ""%1"""

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
