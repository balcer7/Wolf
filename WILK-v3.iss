#define MyAppName "WILK v3.0"
#define MyAppVersion "3.0.0"
#define MyAppPublisher "WILK"
#define MyAppExeName "WILK-v3.exe"

[Setup]
AppId={{A4F07D21-2D88-4D93-A1C5-30F9B8C0D301}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\WILK v3.0
DefaultGroupName=WILK v3.0
DisableDirPage=yes
DisableProgramGroupPage=yes
UninstallDisplayName={#MyAppName}
OutputDir=Output
OutputBaseFilename=WILK-v3-Setup-3.0.0
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64
CloseApplications=yes
RestartApplications=no
Uninstallable=yes

[Files]
Source: "..\dist\WILK-v3\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\WILK v3.0"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\WILK v3.0"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Utwórz ikonę na pulpicie"; GroupDescription: "Dodatkowe opcje:"; Flags: checkedonce

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Uruchom WILK v3.0"; Flags: postinstall nowait skipifsilent
