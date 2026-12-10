; Glintmail's Windows installer (#128). Inno Setup 6.7 (pinned in installer.json).
;
;   python packaging/windows/make_installer_art.py
;   ISCC.exe /DSourceDir=<dist\Glintmail> /DAppVersion=<0.12.1> /O<out folder> packaging\windows\glintmail.iss
;
; - For the current user only, no admin: %LOCALAPPDATA%\Programs\Glintmail. Start menu icon, desktop icon if
;   ticked, an Uninstall entry in Settings > Apps. Uninstall removes the program only: mail, settings, the index
;   and the saved password stay.
; - The app's own look: white and teal in light mode, #191919 and teal in dark mode (app/style.css), the app icon
;   in the header. The pictures come from make_installer_art.py. The way the buttons are drawn (a picture over
;   Inno's own button, which still takes Enter and Esc) follows S2Arm's installer (Apache-2.0).
; - The app updates itself with this file (#76): it downloads the new setup, checks its SHA-256 and runs
;   it with /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /waitpid=<the app's process> /relaunch=1, then quits.
;   Setup waits for that process to end, installs, and opens the new version.

#ifndef SourceDir
  #error Give the built app folder: /DSourceDir=<dist\Glintmail>
#endif
#ifndef AppVersion
  #error Give the version: /DAppVersion=<0.12.1>
#endif
#define AppExe "Glintmail.exe"
; Glintmail's own id since 0.16.2 (#185); the app moves a shortcut pinned to the taskbar to it
#define AppUserModelID "io.github.erict16.glintmail"

[Setup]
; Never change AppId: upgrades and uninstall find the installed copy by it
AppId={{ACF4B70E-6C44-4492-8827-7EE1429EEEEA}
AppName=Glintmail
AppVersion={#AppVersion}
AppVerName=Glintmail {#AppVersion}
AppPublisher=Glintmail
AppPublisherURL=https://erict16.github.io/glintmail/
AppSupportURL=https://github.com/erict16/glintmail/issues
AppUpdatesURL=https://github.com/erict16/glintmail/releases
VersionInfoVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\Glintmail
PrivilegesRequired=lowest
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
DisableWelcomePage=yes
UninstallDisplayName=Glintmail
UninstallDisplayIcon={app}\{#AppExe}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
ChangesEnvironment=yes
CloseApplications=yes
RestartApplications=no
ShowLanguageDialog=no
LanguageDetectionMethod=uilanguage
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes
OutputBaseFilename=glintmail-windows-x64-setup
SetupIconFile=..\..\app\logo.ico
WizardStyle=modern dynamic hidebevels includetitlebar
WizardBackColor=#ffffff
WizardBackColorDynamicDark=#191919
WizardImageFile=
WizardSmallImageFile=

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "zh"; MessagesFile: "compiler:Default.isl,zh-Hans.isl"

[CustomMessages]
en.Title=Install Glintmail
en.Lead=The mail app your AI agent can use. It goes on this computer with a Start menu icon.
en.Where=Install location
en.WhereNote=No admin needed. Your mail, settings and password stay where they are.
en.Desktop=Create a desktop icon
en.Installing=Installing…
en.Slide1=Search every mail in milliseconds, even offline
en.Slide2=Works with Exmail, QQ, 163, Gmail, iCloud and any IMAP mailbox
en.Slide3=Your AI agent writes the draft; you read it and say yes
en.Slide4=Your mail goes only to your own mail server
en.Ready=Glintmail is ready
en.ReadyLead=Open it from the Start menu. New versions install from inside the app.
en.Uninstall=To uninstall
en.UninstallHow=Settings > Apps > Installed apps > Glintmail > Uninstall
en.UninstallNote=Uninstalling keeps your mail, settings and password.
en.LaunchNow=Open Glintmail now
zh.Title=安装 Glintmail
zh.Lead=AI 助手也能用的邮件 App。装到这台电脑上，开始菜单里会有它的图标。
zh.Where=安装位置
zh.WhereNote=不需要管理员权限。邮件、设置和密码都不会动。
zh.Desktop=在桌面放一个图标
zh.Installing=正在安装…
zh.Slide1=搜索每一封邮件，几毫秒出结果，没网也能搜
zh.Slide2=腾讯企业邮箱、QQ、163、Gmail、iCloud 和任何 IMAP 邮箱都能用
zh.Slide3=AI 助手写好草稿，你看过、点头才发
zh.Slide4=邮件只在你和你自己的邮件服务器之间来回
zh.Ready=Glintmail 装好了
zh.ReadyLead=以后从开始菜单打开它。新版本在 App 里就能更新。
zh.Uninstall=卸载
zh.UninstallHow=设置 > 应用 > 已安装的应用 > Glintmail > 卸载
zh.UninstallNote=卸载只删程序，邮件、设置和密码都会留着。
zh.LaunchNow=现在打开 Glintmail

[Files]
Source: "art\*.bmp"; Flags: dontcopy
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; an upgrade: the old version's library folder goes first, so no file of it stays beside the new one
Type: filesandordirs; Name: "{app}\_internal"
; Ragdoll Mail (to 0.15.0, the same AppId and folder): its programs go; its shortcuts go after the install (FromRagdollMail)
Type: files; Name: "{app}\Ragdoll Mail.exe"
Type: files; Name: "{app}\ragdoll.exe"

[Icons]
Name: "{userprograms}\Glintmail"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; AppUserModelID: "{#AppUserModelID}"
Name: "{userdesktop}\Glintmail"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; AppUserModelID: "{#AppUserModelID}"; Check: WantDesktopIcon

[Run]
Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Description: "{cm:LaunchNow}"; Flags: nowait postinstall skipifsilent
; the in-app update (#76) runs Setup silently with /relaunch=1: the new version opens by itself
Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Flags: nowait; Check: RelaunchAfterUpdate

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Code]
const
  OURS = 'made by Glintmail';         { the mark install_cli() in glintmail.py puts in the launcher }
  BM_CLICK = $00F5;
  WM_SETREDRAW = $000B;
  RDW_INVALIDATE = $0001; RDW_ERASE = $0004; RDW_ALLCHILDREN = $0080; RDW_UPDATENOW = $0100; RDW_FRAME = $0400;
  SYNCHRONIZE = $00100000;
  SlideMs = 3500;

var
  Dark, Hi: Boolean;
  Ink, Muted: Integer;
  Face: String;
  DesktopOn, LaunchOn, FinishedBuilt, RedrawLocked, Installed: Boolean;
  DesktopImg, LaunchImg, PrimaryImg, FinishImg, SecondaryImg, Bar: TBitmapImage;
  BtnPanel: TPanel;
  BtnRight, BarWidth, WelcomePageID, SlideIndex: Integer;
  SlideTimer, UnlockTimer: LongWord;
  PathText, SlideText, SlideDots: TNewStaticText;

function SetTimer(hWnd: LongWord; nIDEvent, uElapse: LongWord; lpTimerFunc: LongWord): LongWord; external 'SetTimer@user32.dll stdcall';
function KillTimer(hWnd: LongWord; uIDEvent: LongWord): LongWord; external 'KillTimer@user32.dll stdcall';
function RedrawWindow(hWnd: HWND; lprcUpdate: Longint; hrgnUpdate: Longint; flags: UINT): BOOL; external 'RedrawWindow@user32.dll stdcall';
function OpenProcess(dwDesiredAccess: DWORD; bInheritHandle: BOOL; dwProcessId: DWORD): THandle; external 'OpenProcess@kernel32.dll stdcall';
function WaitForSingleObject(hHandle: THandle; dwMilliseconds: DWORD): DWORD; external 'WaitForSingleObject@kernel32.dll stdcall';
function CloseHandle(hObject: THandle): BOOL; external 'CloseHandle@kernel32.dll stdcall';

{ ---- the in-app update (#76): wait for the app to quit, open the new version after ---- }

function InitializeSetup: Boolean;
var
  Pid: Integer;
  H: THandle;
begin
  Pid := StrToIntDef(ExpandConstant('{param:waitpid|0}'), 0);
  if Pid > 0 then begin
    H := OpenProcess(SYNCHRONIZE, False, Pid);
    if H <> 0 then begin
      WaitForSingleObject(H, 60000);
      CloseHandle(H);
    end;
  end;
  Result := True;
end;

function RelaunchAfterUpdate: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:relaunch|0}') = '1');
end;

function WantDesktopIcon: Boolean;
begin
  { a silent install (the in-app update, winget) leaves the desktop as the person keeps it: an icon they
    deleted does not come back with every update }
  if WizardSilent then
    Result := FileExists(ExpandConstant('{userdesktop}\Glintmail.lnk')) or FileExists(ExpandConstant('{userdesktop}\Ragdoll Mail.lnk'))
  else
    Result := DesktopOn;
end;

{ ---- the look: light or dark as Windows is set (the app reads the same key), 2x pictures above 125% ---- }

procedure PickLook;
var
  V: Cardinal;
begin
  Dark := RegQueryDWordValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize', 'AppsUseLightTheme', V) and (V = 0);
  Hi := ScaleX(100) > 125;
  if Dark then begin Ink := $ECECEC; Muted := $A3A3A3; end
  else begin Ink := $1F1D1D; Muted := $736E6E; end;
  if ActiveLanguage = 'zh' then Face := 'Microsoft YaHei UI' else Face := 'Segoe UI';
end;

function ArtName(Base: String): String;
begin
  if Dark then Result := Base + '_dark' else Result := Base + '_light';
  if Hi then Result := Result + '@2x';
  Result := Result + '.bmp';
end;

function LangArt(Base: String): String;
begin
  Result := ArtName(Base + '_' + ActiveLanguage);
end;

function NewText(Parent: TWinControl; Left, Top, Width, Size, Color: Integer; Bold: Boolean; Caption: String): TNewStaticText;
begin
  Result := TNewStaticText.Create(WizardForm);
  Result.Parent := Parent;
  Result.Left := ScaleX(Left);
  Result.Top := ScaleY(Top);
  Result.AutoSize := False;
  Result.WordWrap := True;
  Result.Width := Width;
  Result.Font.Name := Face;
  Result.Font.Size := Size;
  Result.Font.Color := Color;
  if Bold then Result.Font.Style := [fsBold];
  Result.Caption := Caption;
  Result.Height := ScaleY(Size * 2 + 10);
end;

function NewImage(Parent: TWinControl; FileName: String; Left, Top, Width, Height: Integer): TBitmapImage;
begin
  ExtractTemporaryFile(FileName);
  Result := TBitmapImage.Create(WizardForm);
  Result.Parent := Parent;
  Result.Bitmap.LoadFromFile(ExpandConstant('{tmp}\' + FileName));
  Result.Stretch := True;
  Result.Left := Left;
  Result.Top := Top;
  Result.Width := Width;
  Result.Height := Height;
end;

{ ---- page changes without a left-over frame: drawing stops while the page and the buttons change ---- }

procedure UnlockRedraw;
begin
  if UnlockTimer <> 0 then begin KillTimer(0, UnlockTimer); UnlockTimer := 0; end;
  if not RedrawLocked then exit;
  RedrawLocked := False;
  SendMessage(WizardForm.Handle, WM_SETREDRAW, 1, 0);
  RedrawWindow(WizardForm.Handle, 0, 0, RDW_ERASE or RDW_FRAME or RDW_INVALIDATE or RDW_ALLCHILDREN or RDW_UPDATENOW);
end;

procedure OnUnlockTimer(Wnd: LongWord; Msg: LongWord; IdEvent: LongWord; Time: LongWord);
begin
  UnlockRedraw;
end;

procedure LockRedraw;
begin
  { not when silent: turning drawing back on would show the hidden window }
  if WizardSilent or RedrawLocked then exit;
  RedrawLocked := True;
  SendMessage(WizardForm.Handle, WM_SETREDRAW, 0, 0);
  UnlockTimer := SetTimer(0, 0, 300, CreateCallback(@OnUnlockTimer));
end;

{ ---- buttons: a picture over Inno's own button, which moves out of sight and still takes Enter and Esc ---- }

procedure PressPrimary(Sender: TObject);
begin
  if WizardForm.CurPageID = wpFinished then
    if WizardForm.RunList.Items.Count > 0 then
      WizardForm.RunList.Checked[0] := LaunchOn;
  SendMessage(WizardForm.NextButton.Handle, BM_CLICK, 0, 0);
  UnlockRedraw;
end;

procedure PressSecondary(Sender: TObject);
begin
  SendMessage(WizardForm.CancelButton.Handle, BM_CLICK, 0, 0);
end;

procedure SyncButtons;
begin
  FinishImg.Visible := WizardForm.NextButton.Visible and (Pos(SetupMessage(msgButtonFinish), WizardForm.NextButton.Caption) > 0);
  PrimaryImg.Visible := WizardForm.NextButton.Visible and not FinishImg.Visible;
  SecondaryImg.Visible := WizardForm.CancelButton.Visible;
  PrimaryImg.Left := BtnRight - PrimaryImg.Width;
  FinishImg.Left := PrimaryImg.Left;
  if WizardForm.NextButton.Visible then
    SecondaryImg.Left := PrimaryImg.Left - ScaleX(10) - SecondaryImg.Width
  else
    SecondaryImg.Left := BtnRight - SecondaryImg.Width;
end;

procedure BuildButtons;
var
  N, C: TButton;
  Right, Mid: Integer;
begin
  N := WizardForm.NextButton; C := WizardForm.CancelButton;
  Right := N.Left + N.Width;
  Mid := N.Top + N.Height div 2 - ScaleY(6);
  { on a panel of their own: a picture drawn on the form itself leaves its top edge behind when it hides }
  BtnPanel := TPanel.Create(WizardForm);
  BtnPanel.Parent := WizardForm;
  BtnPanel.BevelOuter := bvNone;
  BtnPanel.Width := ScaleX(112 + 10 + 96);
  BtnPanel.Height := ScaleY(34);
  BtnPanel.Left := Right - BtnPanel.Width;
  BtnPanel.Top := Mid - ScaleY(17);
  BtnPanel.BringToFront;
  BtnRight := BtnPanel.Width;
  { the panel's own colour does not show in a custom style: a picture of the window's colour under the buttons }
  NewImage(BtnPanel, ArtName('bg'), 0, 0, BtnPanel.Width, BtnPanel.Height);
  PrimaryImg := NewImage(BtnPanel, LangArt('btn_install'), 0, 0, ScaleX(112), ScaleY(34));
  FinishImg := NewImage(BtnPanel, LangArt('btn_finish'), 0, 0, ScaleX(112), ScaleY(34));
  SecondaryImg := NewImage(BtnPanel, LangArt('btn_cancel'), 0, 0, ScaleX(96), ScaleY(34));
  PrimaryImg.OnClick := @PressPrimary; PrimaryImg.Cursor := crHand;
  FinishImg.OnClick := @PressPrimary; FinishImg.Cursor := crHand;
  SecondaryImg.OnClick := @PressSecondary; SecondaryImg.Cursor := crHand;
  N.Left := -2000; C.Left := -2000; WizardForm.BackButton.Left := -2000;
  N.TabStop := False; C.TabStop := False; WizardForm.BackButton.TabStop := False;
end;

{ ---- check boxes: a picture and its words; a click on either changes it ---- }

function CheckArt(On: Boolean): String;
begin
  if On then Result := ExpandConstant('{tmp}\' + ArtName('check_on'))
  else Result := ExpandConstant('{tmp}\' + ArtName('check_off'));
end;

procedure ToggleDesktop(Sender: TObject);
begin
  DesktopOn := not DesktopOn;
  DesktopImg.Bitmap.LoadFromFile(CheckArt(DesktopOn));
end;

procedure ToggleLaunch(Sender: TObject);
begin
  LaunchOn := not LaunchOn;
  LaunchImg.Bitmap.LoadFromFile(CheckArt(LaunchOn));
  if WizardForm.RunList.Items.Count > 0 then WizardForm.RunList.Checked[0] := LaunchOn;
end;

function NewCheck(Parent: TWinControl; Left, Top: Integer; Caption: String; OnClick: TNotifyEvent): TBitmapImage;
var
  T: TNewStaticText;
begin
  ExtractTemporaryFile(ArtName('check_off'));
  Result := NewImage(Parent, ArtName('check_on'), ScaleX(Left), ScaleY(Top), ScaleX(18), ScaleY(18));
  Result.OnClick := OnClick; Result.Cursor := crHand;
  T := NewText(Parent, Left + 28, Top - 2, Parent.ClientWidth - ScaleX(Left + 28), 10, Ink, False, Caption);
  T.OnClick := OnClick; T.Cursor := crHand;
end;

{ ---- the pages ---- }

procedure BuildHeader;
var
  Mark: TBitmapImage;
  Pill: TNewStaticText;
begin
  WizardForm.PageNameLabel.Visible := False;
  WizardForm.PageDescriptionLabel.Visible := False;
  WizardForm.WizardSmallBitmapImage.Visible := False;
  ExtractTemporaryFile(ArtName('header'));
  Mark := TBitmapImage.Create(WizardForm);
  Mark.Parent := WizardForm.MainPanel;
  Mark.Bitmap.LoadFromFile(ExpandConstant('{tmp}\' + ArtName('header')));
  Mark.Stretch := True;
  if Hi then begin
    Mark.Width := ScaleX(Mark.Bitmap.Width div 2);
    Mark.Height := ScaleY(Mark.Bitmap.Height div 2);
  end else begin
    Mark.Width := ScaleX(Mark.Bitmap.Width);
    Mark.Height := ScaleY(Mark.Bitmap.Height);
  end;
  Mark.Left := ScaleX(24);
  Mark.Top := (WizardForm.MainPanel.Height - Mark.Height) div 2;
  Pill := TNewStaticText.Create(WizardForm);
  Pill.Parent := WizardForm.MainPanel;
  Pill.Font.Name := Face;
  Pill.Font.Size := 9;
  Pill.Font.Color := Muted;
  Pill.Caption := 'v{#AppVersion} · Windows x64';
  Pill.Left := WizardForm.MainPanel.ClientWidth - Pill.Width - ScaleX(28);
  Pill.Top := (WizardForm.MainPanel.Height - Pill.Height) div 2;
end;

procedure BuildWelcome;
var
  Page: TWizardPage;
  W: Integer;
begin
  Page := CreateCustomPage(wpWelcome, '', '');
  WelcomePageID := Page.ID;
  W := Page.Surface.ClientWidth;
  NewText(Page.Surface, 0, 0, W, 18, Ink, True, CustomMessage('Title'));
  NewText(Page.Surface, 0, 44, W, 10, Muted, False, CustomMessage('Lead'));
  NewImage(Page.Surface, ArtName('card'), 0, ScaleY(96), W, ScaleY(100));
  NewText(Page.Surface, 18, 108, W - ScaleX(36), 9, Muted, False, CustomMessage('Where'));
  PathText := NewText(Page.Surface, 18, 130, W - ScaleX(36), 10, Ink, False, '');
  NewText(Page.Surface, 18, 160, W - ScaleX(36), 9, Muted, False, CustomMessage('WhereNote'));
  DesktopOn := True;
  DesktopImg := NewCheck(Page.Surface, 0, 218, CustomMessage('Desktop'), @ToggleDesktop);
end;

procedure ShowSlide;
var
  Dots: String;
  I: Integer;
begin
  SlideText.Caption := CustomMessage('Slide' + IntToStr(SlideIndex + 1));
  Dots := '';
  for I := 0 to 3 do
    if I = SlideIndex then Dots := Dots + '●  ' else Dots := Dots + '○  ';
  SlideDots.Caption := Dots;
end;

procedure OnSlideTimer(Wnd: LongWord; Msg: LongWord; IdEvent: LongWord; Time: LongWord);
begin
  SlideIndex := (SlideIndex + 1) mod 4;
  ShowSlide;
end;

procedure StopSlides;
begin
  if SlideTimer <> 0 then begin KillTimer(0, SlideTimer); SlideTimer := 0; end;
end;

procedure BuildInstalling;
var
  P: TWinControl;
  W: Integer;
begin
  P := WizardForm.InstallingPage;
  W := P.ClientWidth;
  WizardForm.StatusLabel.Visible := False;
  WizardForm.FilenameLabel.Visible := False;
  WizardForm.ProgressGauge.Visible := False;
  NewText(P, 0, 0, W, 18, Ink, True, CustomMessage('Installing'));
  NewImage(P, ArtName('track'), 0, ScaleY(56), W, ScaleY(6));
  BarWidth := W;
  Bar := NewImage(P, ArtName('bar'), 0, ScaleY(56), 0, ScaleY(6));
  NewImage(P, ArtName('card'), 0, ScaleY(92), W, ScaleY(96));
  SlideText := NewText(P, 20, 112, W - ScaleX(40), 11, Ink, False, '');
  SlideDots := NewText(P, 20, 150, W - ScaleX(40), 8, Muted, False, '');
  SlideDots.Font.Name := 'Segoe UI Symbol';   { its full and empty dots are the same size }
  SlideIndex := 0;
  ShowSlide;
end;

procedure BuildFinished;
var
  P: TWinControl;
  W: Integer;
begin
  P := WizardForm.FinishedPage;
  WizardForm.WizardBitmapImage2.Visible := False;
  WizardForm.FinishedLabel.Visible := False;
  W := P.ClientWidth - ScaleX(48);
  if not FinishedBuilt then begin
    FinishedBuilt := True;
    NewText(P, 24, 72, W, 10, Muted, False, CustomMessage('ReadyLead'));
    NewImage(P, ArtName('card'), ScaleX(24), ScaleY(116), W, ScaleY(100));
    NewText(P, 42, 128, W - ScaleX(36), 9, Muted, False, CustomMessage('Uninstall'));
    NewText(P, 42, 150, W - ScaleX(36), 10, Ink, False, CustomMessage('UninstallHow'));
    NewText(P, 42, 180, W - ScaleX(36), 9, Muted, False, CustomMessage('UninstallNote'));
    LaunchOn := True;
    LaunchImg := NewCheck(P, 24, 238, CustomMessage('LaunchNow'), @ToggleLaunch);
  end;
  WizardForm.RunList.Left := -2000;
  WizardForm.FinishedHeadingLabel.Caption := CustomMessage('Ready');
  WizardForm.FinishedHeadingLabel.Font.Name := Face;
  WizardForm.FinishedHeadingLabel.Font.Size := 18;
  WizardForm.FinishedHeadingLabel.Font.Color := Ink;
  WizardForm.FinishedHeadingLabel.Left := ScaleX(24);
  WizardForm.FinishedHeadingLabel.Top := ScaleY(24);
  WizardForm.FinishedHeadingLabel.Width := W;
  WizardForm.FinishedHeadingLabel.Height := ScaleY(44);
end;

procedure InitializeWizard;
begin
  PickLook;
  BuildHeader;
  BuildWelcome;
  BuildInstalling;
  BuildButtons;
end;

procedure CurInstallProgressChanged(CurProgress, MaxProgress: Integer);
begin
  if MaxProgress > 0 then Bar.Width := BarWidth * CurProgress div MaxProgress;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  if CurPageID <> wpFinished then LockRedraw;
  Result := True;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  SyncButtons;
  if CurPageID = WelcomePageID then begin
    PathText.Caption := WizardDirValue;
    WizardForm.NextButton.Caption := SetupMessage(msgButtonInstall);
  end;
  if CurPageID = wpFinished then BuildFinished;
  if CurPageID = wpInstalling then begin
    SlideIndex := 0;
    ShowSlide;
    SlideTimer := SetTimer(0, 0, SlideMs, CreateCallback(@OnSlideTimer));
  end else
    StopSlides;
  if CurPageID <> wpPreparing then UnlockRedraw;
end;

{ ---- the glintmail command: the same launcher the app's install_cli() makes, now at a place that never moves ---- }

function BinDir: String;
begin
  Result := ExpandConstant('{localappdata}\glintmail\bin');
end;

function PathHas(Path, Dir: String): Boolean;
begin
  Result := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(Path) + ';') > 0;
end;

procedure MakeLauncher;
var
  F, Path: String;
  Old: AnsiString;
  Lines: TArrayOfString;
begin
  F := BinDir + '\glintmail.cmd';
  { somebody's own launcher stays as it is }
  if FileExists(F) and LoadStringFromFile(F, Old) and (Pos(OURS, Old) = 0) then exit;
  ForceDirectories(BinDir);
  SetArrayLength(Lines, 3);
  Lines[0] := '@echo off';
  Lines[1] := 'rem ' + OURS;
  Lines[2] := '"' + ExpandConstant('{app}') + '\glintmail-cli.exe" %*';
  SaveStringsToUTF8FileWithoutBOM(F, Lines, False);
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Path) then Path := '';
  if not PathHas(Path, BinDir) then begin
    if (Path <> '') and (Copy(Path, Length(Path), 1) <> ';') then Path := Path + ';';
    RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Path + BinDir);
  end;
end;

procedure DropLauncher;
var
  F, Path: String;
  Old: AnsiString;
  At: Integer;
begin
  F := BinDir + '\glintmail.cmd';
  if FileExists(F) and LoadStringFromFile(F, Old) and (Pos(OURS, Old) > 0) then DeleteFile(F);
  if RemoveDir(BinDir) and RegQueryStringValue(HKCU, 'Environment', 'Path', Path) then begin
    At := Pos(';' + Uppercase(BinDir), ';' + Uppercase(Path));
    if At > 0 then begin
      Delete(Path, At, Length(BinDir));
      StringChangeEx(Path, ';;', ';', True);
      if Copy(Path, 1, 1) = ';' then Delete(Path, 1, 1);
      if Copy(Path, Length(Path), 1) = ';' then Delete(Path, Length(Path), 1);
      RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Path);
    end;
  end;
end;

{ Ragdoll Mail's shortcuts go, and its `ragdoll` command (when it made it) now starts glintmail-cli.exe }
procedure FromRagdollMail;
var
  F: String;
  Old: AnsiString;
  Lines: TArrayOfString;
begin
  DeleteFile(ExpandConstant('{userprograms}\Ragdoll Mail.lnk'));
  DeleteFile(ExpandConstant('{userdesktop}\Ragdoll Mail.lnk'));
  F := ExpandConstant('{localappdata}\ragdoll-mail\bin\ragdoll.cmd');
  if FileExists(F) and LoadStringFromFile(F, Old) and (Pos('made by Ragdoll Mail', Old) > 0) then begin
    SetArrayLength(Lines, 3);
    Lines[0] := '@echo off';
    Lines[1] := 'rem made by Ragdoll Mail, now Glintmail';
    Lines[2] := '"' + ExpandConstant('{app}') + '\glintmail-cli.exe" %*';
    SaveStringsToUTF8FileWithoutBOM(F, Lines, False);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then begin
    Installed := True;
    MakeLauncher;
    FromRagdollMail;
    LockRedraw;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then DropLauncher;
end;

procedure DeinitializeSetup;
var
  Code: Integer;
begin
  StopSlides;
  { the in-app update did not install: the app it closed opens again, unchanged (it then says the update failed) }
  if RelaunchAfterUpdate and not Installed then
    try
      if FileExists(ExpandConstant('{app}\{#AppExe}')) then
        Exec(ExpandConstant('{app}\{#AppExe}'), '', ExpandConstant('{app}'), SW_SHOW, ewNoWait, Code)
      else if FileExists(ExpandConstant('{app}\Ragdoll Mail.exe')) then
        Exec(ExpandConstant('{app}\Ragdoll Mail.exe'), '', ExpandConstant('{app}'), SW_SHOW, ewNoWait, Code);
    except
    end;
end;
