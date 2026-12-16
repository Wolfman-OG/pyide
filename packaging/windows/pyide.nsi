; PyIDE Windows installer (NSIS). Build with packaging/windows/build_windows_installer.sh
; Installs for the current user only (no administrator rights needed).
Unicode true
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"

!ifndef VERSION
  !define VERSION "0.0.0"
!endif
!ifndef OUTFILE
  !define OUTFILE "PyIDE-${VERSION}-setup.exe"
!endif
!ifndef STAGE
  !define STAGE "stage"
!endif
!define APP "PyIDE"
!define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${APP}"

Name "${APP} ${VERSION}"
OutFile "${OUTFILE}"
; The folder is fixed on purpose: the uninstaller deletes it completely.
InstallDir "$LOCALAPPDATA\Programs\${APP}"
RequestExecutionLevel user
SetCompressor /SOLID lzma
ShowInstDetails show
ShowUninstDetails show
BrandingText "${APP} ${VERSION}"

VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${APP}"
VIAddVersionKey "FileDescription" "${APP} installer"
VIAddVersionKey "FileVersion" "${VERSION}"

!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TEXT "This sets up PyIDE for your user account.$\r$\n$\r$\nIt checks this computer first. If Python 3.10 to 3.13 (64-bit) is missing, it is downloaded from python.org. PyIDE's own components are downloaded too, so stay connected to the internet. It can take several minutes and needs a few hundred MB of free space.$\r$\n$\r$\nNo administrator rights are needed."
!define MUI_FINISHPAGE_RUN "$INSTDIR\venv\Scripts\pythonw.exe"
!define MUI_FINISHPAGE_RUN_PARAMETERS "-m pyide"
!define MUI_FINISHPAGE_RUN_TEXT "Start PyIDE"
!define MUI_UNCONFIRMPAGE_TEXT_TOP "This removes PyIDE and its private components.$\r$\n$\r$\nIt does NOT remove Python, your projects in Documents\PyIDE Projects, or the workspace used to run your code."

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section "Install"
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "PyIDE needs 64-bit Windows." /SD IDOK
    SetErrorLevel 3
    Abort
  ${EndIf}

  SetOutPath "$INSTDIR"
  File /r "${STAGE}\*.*"

  ; Check the computer and download whatever is missing (Python, components).
  DetailPrint "Checking this computer and downloading anything that is missing..."
  ${DisableX64FSRedirection}
  nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\setup.ps1" -InstallDir "$INSTDIR"'
  Pop $0
  ${EnableX64FSRedirection}
  ${If} $0 != 0
    DetailPrint "Setup failed (code $0). Details: $INSTDIR\install.log"
    MessageBox MB_ICONSTOP "PyIDE could not finish setting up.$\r$\n$\r$\nCheck your internet connection, then run this installer again.$\r$\n$\r$\nDetails: $INSTDIR\install.log" /SD IDOK
    SetErrorLevel 2
    Abort
  ${EndIf}

  ; A folder for your own projects, with a first example (never overwritten, never removed).
  CreateDirectory "$DOCUMENTS\PyIDE Projects"
  ${IfNot} ${FileExists} "$DOCUMENTS\PyIDE Projects\hello.py"
    CopyFiles /SILENT "$INSTDIR\hello.py" "$DOCUMENTS\PyIDE Projects\hello.py"
  ${EndIf}
  Delete "$INSTDIR\hello.py"

  ; Shortcuts start PyIDE in the projects folder.
  SetOutPath "$DOCUMENTS\PyIDE Projects"
  CreateShortCut "$SMPROGRAMS\${APP}.lnk" "$INSTDIR\venv\Scripts\pythonw.exe" "-m pyide" "$INSTDIR\venv\Scripts\pythonw.exe" 0
  CreateShortCut "$DESKTOP\${APP}.lnk" "$INSTDIR\venv\Scripts\pythonw.exe" "-m pyide" "$INSTDIR\venv\Scripts\pythonw.exe" 0

  ; Uninstaller and the entry in Windows "Installed apps".
  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKCU "${UNKEY}" "DisplayName" "${APP}"
  WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNKEY}" "Publisher" "PyIDE"
  WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKCU "${UNKEY}" "QuietUninstallString" '"$INSTDIR\uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1

  ${If} ${FileExists} "$INSTDIR\git-missing.flag"
    MessageBox MB_ICONINFORMATION "PyIDE is installed.$\r$\n$\r$\nGit was not found on this computer. PyIDE works without it; only the Git tab needs it. You can get it from https://git-scm.com when you want it." /SD IDOK
  ${EndIf}
SectionEnd

Section "Uninstall"
  ; Safety: only ever remove a folder called PyIDE.
  StrCpy $0 "$INSTDIR" "" -6
  ${If} $0 != "\PyIDE"
    MessageBox MB_ICONSTOP "Unexpected install folder. Nothing was removed." /SD IDOK
    Abort
  ${EndIf}

  ; Only PyIDE's own files. Python itself is never touched.
  Delete "$SMPROGRAMS\${APP}.lnk"
  Delete "$DESKTOP\${APP}.lnk"
  DeleteRegKey HKCU "${UNKEY}"
  SetOutPath "$TEMP"
  RMDir /r "$INSTDIR"
  ${If} ${FileExists} "$INSTDIR\venv"
    MessageBox MB_ICONEXCLAMATION "Some PyIDE files are still in use. Close PyIDE and run the uninstaller again." /SD IDOK
  ${EndIf}
SectionEnd
