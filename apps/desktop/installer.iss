; Per-user install, no administrator rights. User data in %LOCALAPPDATA%\QuantEvo survives uninstall.
[Setup]
AppId={{6E1C8E54-6F0B-4C0E-9C2E-51E5A7C0B1A1}
AppName=QuantEvo
AppVersion={#Version}
DefaultDirName={localappdata}\Programs\QuantEvo
DefaultGroupName=QuantEvo
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir={#Out}
OutputBaseFilename=QuantEvo-{#Version}-win-x64-setup
SetupIconFile=launcher\quantevo.ico
UninstallDisplayIcon={app}\QuantEvo.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: desktopicon; Description: "创建桌面快捷方式"; GroupDescription: "快捷方式"

[Files]
Source: "{#Source}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\QuantEvo"; Filename: "{app}\QuantEvo.exe"
Name: "{autodesktop}\QuantEvo"; Filename: "{app}\QuantEvo.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\QuantEvo.exe"; Description: "启动 QuantEvo"; Flags: nowait postinstall skipifsilent
