#define MyAppName "Seiren Emote Controller Studio Preview"
#ifndef MyAppVersion
  #error MyAppVersion must be supplied by build_windows.ps1
#endif
#define MyAppExeName "SeirenEmoteController.exe"
[Setup]
AppId={{46C8FB3B-873B-486F-BBE7-FE42E83A2031}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={localappdata}\Programs\SeirenEmoteControllerStudioPreview
DefaultGroupName={#MyAppName}
PrivilegesRequired=lowest
OutputBaseFilename=SeirenEmoteController_StudioPreview_{#MyAppVersion}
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
[Files]
Source: "..\dist\StudioPreview\SeirenEmoteController\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autoprograms}\{#MyAppName} (Tray)"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--tray"
[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Seiren Emote Controller"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Command: String;
begin
  if CurUninstallStep = usUninstall then
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'SeirenEmoteController', Command) then
      if CompareText(Command, '"' + ExpandConstant('{app}\{#MyAppExeName}') + '" --tray') = 0 then
        RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'SeirenEmoteController');
end;
