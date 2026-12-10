; Script Inno Setup per DICOM Viewer Pro.
; Compila l'output di PyInstaller (dist\DICOM Viewer Pro) in un installer Windows
; con collegamenti nel menu Start/Desktop e disinstallazione pulita.
#define MyAppName "DICOM Viewer Pro"
#define MyAppVersion "2.0.0"
#define MyAppPublisher "DICOM Viewer Pro"
#define MyAppExeName "DICOM Viewer Pro.exe"
#define MyDistDir "..\dist\DICOM Viewer Pro"

[Setup]
AppId={{B6E9B9B0-2E6B-4E6B-9B7B-3F1C2A7C9D10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=..\installer_output
OutputBaseFilename=DICOM_Viewer_Pro_Setup_{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
SetupIconFile=..\assets\app_icon.ico
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Languages]
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#MyDistDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
