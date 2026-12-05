#define MyAppName "Seiren Emote Controller"
#ifndef MyAppVersion
  #error MyAppVersion must be supplied by build_windows.ps1
#endif
#define MyAppExeName "SeirenEmoteController.exe"
[Setup]
AppId={{D2183FF9-7433-495F-A0C5-2A7E84268E7B}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\SeirenEmoteController
DefaultGroupName={#MyAppName}
PrivilegesRequired=lowest
OutputBaseFilename=SeirenEmoteController_Setup_{#MyAppVersion}
OutputDir=..\release
Compression=lzma
SolidCompression=yes
WizardStyle=modern
CloseApplications=no
AppMutex=Local\SEC-Application-D2183FF9
SetupMutex=Local\SEC-Setup-D2183FF9
RestartApplications=no
ArchitecturesInstallIn64BitMode=x64compatible
AppPublisher=Seiren Emote Controller community
AppPublisherURL=https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller
AppSupportURL=https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller/issues
AppUpdatesURL=https://github.com/EudoksjuszSzalony/Razer-Seiren-Emote-Controller/releases
SetupIconFile=..\build_assets\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
DisableProgramGroupPage=yes
[Tasks]
Name: "autostart"; Description: "Start automatically when I sign in"; GroupDescription: "Additional options:"; Flags: unchecked
; Enabled by default; users may deselect it during installation.
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional options:"
[Files]
Source: "..\dist\SeirenEmoteController\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autoprograms}\{#MyAppName} (Tray)"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--tray"
; Point directly to the signed/unsigned packaged EXE: the same static ICO
; is already embedded by PyInstaller and used by the Start Menu shortcuts.
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\{#MyAppExeName}"; Tasks: desktopicon
[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Seiren Emote Controller"; Flags: nowait postinstall skipifsilent

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "SeirenEmoteController"; ValueData: """{app}\{#MyAppExeName}"" --tray"; Tasks: autostart; Flags: uninsdeletevalue

[Code]
// Autostart may be changed from the tray after installation. The uninstaller
// should still remove the obsolete HKCU Run value, not leave a broken shortcut.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'SeirenEmoteController');
end;
