@echo off
setlocal
cd /d "%~dp0"
set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%CSC%" (
  echo .NET Framework C# compiler not found. The release already includes the compiled EXE.
  exit /b 1
)
"%CSC%" /nologo /target:winexe /platform:anycpu /reference:System.Windows.Forms.dll /win32icon:assets\icon.ico /out:Rappelz96-FaceandMoreCreationTool.exe Launcher.cs
if errorlevel 1 exit /b 1
echo Created Rappelz96-FaceandMoreCreationTool.exe
