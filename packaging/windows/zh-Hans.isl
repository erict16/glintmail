; Ragdoll Mail 安装程序的简体中文（#128）。只写这个安装程序会显示的话；其余沿用 Inno Setup 自带的英文（Default.isl）。
; Windows 界面语言是简体中文时自动用它（LanguageDetectionMethod=uilanguage）。

[LangOptions]
LanguageName=简体中文
LanguageID=$0804
LanguageCodePage=0

[Messages]
SetupAppTitle=安装
SetupWindowTitle=安装 %1
UninstallAppTitle=卸载
UninstallAppFullTitle=卸载 %1
ButtonInstall=安装
ButtonFinish=完成
ButtonCancel=取消
ButtonNext=下一步
ButtonBack=上一步
ButtonOK=确定
ButtonYes=是
ButtonYesToAll=全部是
ButtonNo=否
ButtonNoToAll=全部否
ButtonWizardBrowse=浏览…
ExitSetupTitle=退出安装
ExitSetupMessage=还没装好。现在退出的话，Ragdoll Mail 不会装到这台电脑上。%n%n以后可以再运行安装程序。%n%n要退出吗？
ErrorTitle=出错了
WizardInstalling=正在安装
InstallingLabel=正在把 [name] 装到这台电脑上，请稍候。
WizardPreparing=准备安装
ApplicationsFound=下面的程序正在使用要更新的文件。可以让安装程序自动关闭它们。
ApplicationsFound2=下面的程序正在使用要更新的文件。可以让安装程序自动关闭它们，装好后再打开。
CloseApplications=自动关闭这些程序(&A)
DontCloseApplications=不关闭(&D)
ErrorCloseApplications=没能自动关闭所有程序。请先关掉正在使用这些文件的程序，再点“下一步”。
StatusClosingApplications=正在关闭程序…
StatusExtractFiles=正在解开文件…
StatusCreateDirs=正在建立文件夹…
StatusCreateIcons=正在建立快捷方式…
StatusSavingUninstall=正在保存卸载信息…
StatusRunProgram=正在完成安装…
FinishedHeadingLabel=[name] 装好了
FinishedLabelNoIcons=[name] 已经装到这台电脑上。
ConfirmUninstall=要卸载 %1 吗？%n%n邮件、设置和保存的密码都会留着。
UninstallStatusLabel=正在卸载 %1，请稍候。
UninstalledAll=%1 已经从这台电脑卸载。
UninstalledMost=%1 卸载好了。%n%n有些文件没能删掉，可以手动删除。
UninstallOpenError=打不开卸载记录 "%1"，没法卸载。
WindowsVersionNotSupported=这个程序需要 Windows 10 或更新的版本。
