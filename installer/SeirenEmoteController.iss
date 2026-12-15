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
#ifdef SystemVCRuntime
[InstallDelete]
Type: files; Name: "{app}\_internal\VCRUNTIME140.dll"
Type: files; Name: "{app}\_internal\VCRUNTIME140_1.dll"
Type: files; Name: "{app}\_internal\PySide6\MSVCP140.dll"
Type: files; Name: "{app}\_internal\PySide6\MSVCP140_1.dll"
Type: files; Name: "{app}\_internal\PySide6\MSVCP140_2.dll"
Type: files; Name: "{app}\_internal\PySide6\VCRUNTIME140.dll"
Type: files; Name: "{app}\_internal\PySide6\VCRUNTIME140_1.dll"
Type: files; Name: "{app}\_internal\shiboken6\MSVCP140.dll"
Type: files; Name: "{app}\_internal\shiboken6\MSVCP140_1.dll"
Type: files; Name: "{app}\_internal\shiboken6\MSVCP140_2.dll"
Type: files; Name: "{app}\_internal\shiboken6\VCRUNTIME140.dll"
Type: files; Name: "{app}\_internal\shiboken6\VCRUNTIME140_1.dll"
#endif

[Files]
Source: "..\dist\SeirenEmoteController\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autoprograms}\{#MyAppName} (Tray)"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--tray"
[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Seiren Emote Controller"; Flags: nowait postinstall skipifsilent

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "SeirenEmoteController"; ValueData: """{app}\{#MyAppExeName}"" --tray"; Tasks: autostart; Flags: uninsdeletevalue

[Code]
#ifdef SystemVCRuntime
function RuntimeReady: Boolean;
var
  Installed, Major, Minor, Build: Cardinal;
  Key: String;
begin
  Key := 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64';
  Result := False;
  if not RegQueryDWordValue(HKLM64, Key, 'Installed', Installed) then exit;
  if Installed <> 1 then exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Major', Major) then exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Minor', Minor) then exit;
  if not RegQueryDWordValue(HKLM64, Key, 'Bld', Build) then exit;
  Result := (Major = 14) and ((Minor > 52) or ((Minor = 52) and (Build >= 37025))) and
    FileExists(ExpandConstant('{sys}\vcruntime140.dll')) and
    FileExists(ExpandConstant('{sys}\msvcp140.dll'));
end;

function InitializeSetup: Boolean;
begin
  Result := RuntimeReady;
  if not Result then
  begin
    Log('SEC: Microsoft Visual C++ x64 system runtime missing or too old');
    if not WizardSilent then
      MsgBox('Microsoft Visual C++ Redistributable x64 14.52.37025 or later is required. Install it from Microsoft and rerun SEC Setup: https://aka.ms/vc14/vc_redist.x64.exe', mbError, MB_OK);
  end;
end;
#endif
// Autostart may be changed from the tray after installation. The uninstaller
// should still remove the obsolete HKCU Run value, not leave a broken shortcut.
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'SeirenEmoteController');
end;
