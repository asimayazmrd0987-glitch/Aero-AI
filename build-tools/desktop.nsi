Unicode true
Name "Aero AI"
Caption "Aero AI"
Icon "aero.ico"
OutFile "..\dist\Aero-AI-2-Windows.exe"
RequestExecutionLevel user
SetCompressor /SOLID zlib
CRCCheck force
AutoCloseWindow true
ShowInstDetails nevershow
Page instfiles
BrandingText "Aero AI   |   Windows x64"
InstallDir "$LOCALAPPDATA\AeroAI\Desktop-2.0.0"
VIProductVersion "2.0.0.0"
VIAddVersionKey "ProductName" "Aero AI"
VIAddVersionKey "FileDescription" "Aero AI desktop launcher"
VIAddVersionKey "FileVersion" "2.0.0"
VIAddVersionKey "LegalCopyright" "See included third-party notices"
Function .onInit
  IfFileExists "$WINDIR\SysWOW64\kernel32.dll" ok
  MessageBox MB_OK "Aero requires 64-bit Windows."
  Abort
  ok:
  IfFileExists "$INSTDIR\ready.txt" 0 unpack
  IfFileExists "$INSTDIR\runtime\pythonw.exe" 0 unpack
  IfFileExists "$INSTDIR\app\launch.py" 0 unpack
  SetSilent silent
  unpack:
FunctionEnd
Section
 SetOutPath "$INSTDIR"
 IfFileExists "$INSTDIR\ready.txt" 0 extract
 IfFileExists "$INSTDIR\runtime\pythonw.exe" 0 extract
 IfFileExists "$INSTDIR\app\launch.py" launch extract
 extract:
 DetailPrint "Preparing Aero and its offline voices..."
 SetDetailsPrint listonly
 File /r "..\build\payload\*"
 SetDetailsPrint both
 FileOpen $0 "$INSTDIR\ready.txt" w
 FileWrite $0 "Aero AI 2.0.0"
 FileClose $0
 launch:
 ClearErrors
 Exec '"$INSTDIR\runtime\pythonw.exe" -B "$INSTDIR\app\launch.py"'
 IfErrors 0 done
 MessageBox MB_OK "Windows could not open Aero AI. Check permissions and available space."
 done:
SectionEnd
