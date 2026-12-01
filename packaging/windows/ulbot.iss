; Inno Setup 6 安裝檔設定。由 packaging\windows\build.ps1 呼叫（ISCC /DAppVersion=x.y.z）。
; 此檔需存成 UTF-8（含 BOM），中文字才不會變亂碼。
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{8C1D6E0B-3F4A-4E7B-9C2D-5A1B7E9F0C34}
AppName=ulbot
AppVersion={#AppVersion}
AppVerName=ulbot {#AppVersion}
AppPublisher=sjchuang
AppPublisherURL=https://github.com/sjchuang/ul-agent
DefaultDirName={autopf}\ulbot
DefaultGroupName=ulbot
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\..\dist
OutputBaseFilename=ulbot-{#AppVersion}-windows-x64-setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\ulbot.exe
CloseApplications=yes

[Languages]
#if FileExists(AddBackslash(CompilerPath) + "Languages\ChineseTraditional.isl")
Name: "zh_tw"; MessagesFile: "compiler:Languages\ChineseTraditional.isl"
#endif
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\dist\windows\ulbot\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "README.txt"; DestDir: "{app}"; DestName: "使用說明.txt"; Flags: ignoreversion isreadme

[Icons]
Name: "{autoprograms}\ulbot"; Filename: "{app}\ulbot.exe"
Name: "{autodesktop}\ulbot"; Filename: "{app}\ulbot.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ulbot.exe"; Description: "{cm:LaunchProgram,ulbot}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; 移除前先停止背景執行中的機器人（解除遊戲輸入鎖定）
Filename: "{app}\ulbot-cli.exe"; Parameters: "stop"; Flags: runhidden waituntilterminated; RunOnceId: "StopBot"
