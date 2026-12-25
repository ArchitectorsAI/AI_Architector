; AI Architector - NSIS Installer Script
; Build: makensis build_installer.nsi

!include "MUI2.nsh"
!include "LogicLib.nsh"

; General
Name "AI Architector"
OutFile "..\downloads\AI_Architector_Setup.exe"
InstallDir "$PROGRAMFILES\AI Architector"
InstallDirRegKey HKCU "Software\AI Architector" ""
RequestExecutionLevel admin
Unicode true

; MUI Settings
!define MUI_ABORTWARNING
!define MUI_ICON "resources\icon.ico"
!define MUI_UNICON "resources\icon.ico"

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "..\LICENSE"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_WELCOME
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_UNPAGE_FINISH

!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Ukrainian"

; Variables
Var StartMenuFolder
Var CreateDesktopShortcut

Section "MainSection" SEC_MAIN
    SetOutPath "$INSTDIR"
    
    ; Copy all files from dist
    File /r "dist\AI_Architector\*.*"
    
    ; Create uninstaller
    WriteUninstaller "$INSTDIR\uninstall.exe"
    
    ; Registry for uninstall
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\AI Architector" \
        "DisplayName" "AI Architector"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\AI Architector" \
        "UninstallString" "$INSTDIR\uninstall.exe"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\AI Architector" \
        "DisplayVersion" "1.0.0"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\AI Architector" \
        "Publisher" "AI Architector Team"
    WriteRegStr HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\AI Architector" \
        "InstallLocation" "$INSTDIR"
    
    ; Start Menu
    ReadRegStr $StartMenuFolder HKCU "Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders" "Programs"
    CreateDirectory "$StartMenuFolder\AI Architector"
    CreateShortcut "$StartMenuFolder\AI Architector\AI Architector.lnk" "$INSTDIR\AI_Architector.exe"
    CreateShortcut "$StartMenuFolder\AI Architector\Uninstall.lnk" "$INSTDIR\uninstall.exe"
    
    ; Desktop Shortcut (optional)
    ReadRegStr $0 HKCU "Software\AI Architector" "CreateDesktopShortcut"
    StrCmp $0 "1" CreateDesktopSkip
    CreateShortcut "$DESKTOP\AI Architector.lnk" "$INSTDIR\AI_Architector.exe"
    CreateDesktopSkip:
    
    ; Registry for our app
    WriteRegStr HKCU "Software\AI Architector" "" $INSTDIR
SectionEnd

Section "DesktopShortcut" SEC_DESKTOP
    CreateShortcut "$DESKTOP\AI Architector.lnk" "$INSTDIR\AI_Architector.exe"
    WriteRegStr HKCU "Software\AI Architector" "CreateDesktopShortcut" "1"
SectionEnd

Section "StartMenuShortcut" SEC_STARTMENU
    CreateDirectory "$StartMenuFolder\AI Architector"
    CreateShortcut "$StartMenuFolder\AI Architector\AI Architector.lnk" "$INSTDIR\AI_Architector.exe"
SectionEnd

; Uninstaller
Section "Uninstall"
    Delete "$INSTDIR\*.*"
    RMDir /r "$INSTDIR"
    Delete "$StartMenuFolder\AI Architector\*.*"
    RMDir "$StartMenuFolder\AI Architector"
    Delete "$DESKTOP\AI Architector.lnk"
    DeleteRegKey HKLM "Software\Microsoft\Windows\CurrentVersion\Uninstall\AI Architector"
    DeleteRegKey HKCU "Software\AI Architector"
SectionEnd

Function .onInit
    ; Check for admin rights
    UserInfo::GetAccountType
    Pop $0
    StrCmp $0 "Admin" 0 NotAdmin
    Goto Done
NotAdmin:
    MessageBox MB_ICONEXCLAMATION "This installer requires administrator privileges. Please run as administrator."
    Abort
Done:
FunctionEnd

Function .onSelChange
    ; Enable/disable desktop shortcut section based on checkbox
    ${If} ${SectionIsSelected} ${SEC_DESKTOP}
        ; Selected
    ${Else}
        ; Not selected
    ${EndIf}
FunctionEnd
