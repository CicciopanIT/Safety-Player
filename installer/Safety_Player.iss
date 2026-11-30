
#define MyAppName "Safety Player"
#define MyAppVersion "1.0.0"
#define MyAppURL "https://github.com/CicciopanIT/Safety-Player"

[Setup]
AppId=SafetyPlayer.CicciopanIT
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=CicciopanIT
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={localappdata}\Programs\Safety Player
DefaultGroupName=Safety Player
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=output
OutputBaseFilename=Safety_Player_Setup_1.0.0
SetupIconFile=payload\assets\Safety_Player.ico
UninstallDisplayIcon={app}\assets\Safety_Player.ico
LicenseFile=payload\LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "italian"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "payload\app\*"; DestDir: "{app}\app"; Excludes: "lib\*,__pycache__\*,*.pyc"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "payload\assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs
Source: "payload\launcher.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "payload\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "payload\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "payload\THIRD_PARTY_LICENSES.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "scripts\Install_Dependencies.ps1"; DestDir: "{tmp}"; Flags: deleteafterinstall

[Icons]
Name: "{group}\Safety Player"; Filename: "{app}\runtime\python\pythonw.exe"; Parameters: """{app}\launcher.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\Safety_Player.ico"
Name: "{autodesktop}\Safety Player"; Filename: "{app}\runtime\python\pythonw.exe"; Parameters: """{app}\launcher.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\Safety_Player.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\runtime\python\pythonw.exe"; Parameters: """{app}\launcher.py"""; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Safety Player}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\app\lib\mpv"
Type: filesandordirs; Name: "{app}\app\__pycache__"
Type: filesandordirs; Name: "{app}\app\gui\__pycache__"
Type: files; Name: "{app}\installation.log"
Type: dirifempty; Name: "{app}\app\gui"
Type: dirifempty; Name: "{app}\app\lib"
Type: dirifempty; Name: "{app}\app"
Type: dirifempty; Name: "{app}"

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
  Params: String;
begin
  if CurStep = ssPostInstall then
  begin
    WizardForm.StatusLabel.Caption :=
      'Downloading and installing dependencies...';

    Params :=
      '-NoProfile -ExecutionPolicy Bypass -File "' +
      ExpandConstant('{tmp}\Install_Dependencies.ps1') +
      '" -InstallDir "' + ExpandConstant('{app}') + '"';

    if not Exec(
      ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
      Params,
      ExpandConstant('{app}'),
      SW_SHOW,
      ewWaitUntilTerminated,
      ResultCode
    ) then
      RaiseException('Unable to start dependency installation.');

    if ResultCode <> 0 then
      RaiseException(
        'Dependency installation failed. Error: ' +
        IntToStr(ResultCode)
      );
  end;
end;
