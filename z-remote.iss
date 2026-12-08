#ifndef PayloadExe
  #define PayloadExe "dist\z-remote.exe"
#endif
#define AppVersion Trim(FileRead(FileOpen("VERSION")))

[Setup]
AppId={{4CBD9D4A-961C-422C-B67F-A76DA213D005}
AppName=Z-Remote
AppVersion={#AppVersion}
AppVerName=Z-Remote
AppPublisher=Zift Studio
VersionInfoVersion={#AppVersion}
ArchitecturesAllowed=x64compatible
DefaultDirName={localappdata}\Programs\Z-Remote
DefaultGroupName=Z-Remote
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
SetupIconFile=assets\zremote.ico
UninstallDisplayIcon={app}\z-remote.exe
OutputDir=dist
OutputBaseFilename=Z-Remote-Kurulum
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "{#PayloadExe}"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "NOTICE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Z-Remote"; Filename: "{app}\z-remote.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Z-Remote"; Filename: "{app}\z-remote.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\z-remote.exe"; Description: "{cm:LaunchProgram,Z-Remote}"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Command, InstalledExe: String;
begin
  if (CurUninstallStep = usUninstall) and
     RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run',
       'Z-Remote', Command) then
  begin
    InstalledExe := ExpandConstant('{app}\z-remote.exe');
    if (CompareText(Command, InstalledExe) = 0) or
       (CompareText(Command, '"' + InstalledExe + '"') = 0) then
      RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Z-Remote');
  end;
end;
