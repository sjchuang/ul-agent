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
SetupIconFile=..\icon\ulbot.ico
CloseApplications=yes
; 解除安裝會改使用者的 PATH（移除 ulbot 指令的資料夾）：結束時通知系統
ChangesEnvironment=yes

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

[Registry]
; 「登入時自動開啟 ulbot」是 ulbot 自己寫的（ulbot/autostart.py）：這裡只負責移除時清掉
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "ulbot"; Flags: uninsdeletevalue dontcreatekey

[Run]
Filename: "{app}\ulbot.exe"; Description: "{cm:LaunchProgram,ulbot}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; 移除前先停止背景執行中的機器人（解除遊戲輸入鎖定）
Filename: "{app}\ulbot-cli.exe"; Parameters: "stop"; Flags: runhidden waituntilterminated; RunOnceId: "StopBot"

[Code]
// 解除安裝時清掉 install.ps1 建立的終端機 ulbot 指令：
// %LOCALAPPDATA%\ul-agent\bin\ulbot.cmd，以及使用者 PATH 裡的這個資料夾。
// （ul-agent 資料夾裡的執行紀錄 runs\ 不動。）

function CliDir(): String;
begin
  Result := ExpandConstant('{localappdata}\ul-agent\bin');
end;

procedure RemovePathEntry(Dir: String);
var
  Path, Rest, Item, NewPath: String;
  P: Integer;
begin
  // RegQueryStringValue 不會展開 %USERPROFILE% 之類的寫法，寫回時也保持 REG_EXPAND_SZ
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Path) then
    Exit;
  NewPath := '';
  Rest := Path + ';';
  while Rest <> '' do
  begin
    P := Pos(';', Rest);
    Item := Copy(Rest, 1, P - 1);
    Rest := Copy(Rest, P + 1, Length(Rest));
    if (Item <> '') and (CompareText(RemoveBackslashUnlessRoot(Item), Dir) <> 0) then
    begin
      if NewPath <> '' then
        NewPath := NewPath + ';';
      NewPath := NewPath + Item;
    end;
  end;
  if NewPath <> Path then
    RegWriteExpandStringValue(HKCU, 'Environment', 'Path', NewPath);
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DeleteFile(CliDir() + '\ulbot.cmd');
    RemoveDir(CliDir());          // 只有空資料夾才會被刪
    RemovePathEntry(CliDir());
  end;
end;
