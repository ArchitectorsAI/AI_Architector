@echo off
setlocal EnableExtensions EnableDelayedExpansion

rem ---------------------------------------------------------------------------
rem AI Architector - dependency-free Windows APK builder
rem
rem Default action: build, align, sign and verify a debug APK, then copy it to
rem ..\downloads\AI_Architector.apk.
rem
rem Optional diagnostic action (does not build or delete files):
rem   build_apk.bat --check
rem ---------------------------------------------------------------------------

set "APP_DIR=%~dp0"
for %%I in ("%APP_DIR%.") do set "APP_DIR=%%~fI"
for %%I in ("%APP_DIR%\..") do set "PROJECT_ROOT=%%~fI"

set "BUILD_DIR=%APP_DIR%\build\manual"
set "RESOURCE_DIR=%APP_DIR%\app\src\main\res"
set "MANIFEST_FILE=%APP_DIR%\app\src\main\AndroidManifest.xml"
set "JAVA_SOURCE_DIR=%APP_DIR%\app\src\main\java"
set "WEB_ASSET_DIR=%APP_DIR%\app\src\main\assets\www"
set "ASSET_ROOT=%APP_DIR%\app\src\main\assets"
set "KEYSTORE_FILE=%APP_DIR%\keystore\debug.keystore"
set "FINAL_APK=%PROJECT_ROOT%\downloads\AI_Architector.apk"
set "TARGET_SDK=35"
set "MIN_SDK=21"
set "VERSION_CODE=1"
set "VERSION_NAME=1.0.0"
set "CHECK_ONLY=0"
if /I "%~1"=="--check" set "CHECK_ONLY=1"

echo ================================================================
echo  AI Architector APK builder
echo ================================================================
echo Project: "%PROJECT_ROOT%"
echo.

rem --- Locate the Android SDK -------------------------------------------------
set "SDK_ROOT="
set "LOCAL_ANDROID_SDK=%APP_DIR%\..\AI_Architector\build_system\sdk"
if exist "%LOCAL_ANDROID_SDK%\platforms" (
    set "SDK_ROOT=%LOCAL_ANDROID_SDK%"
) else (
    if defined ANDROID_SDK_ROOT (
        if exist "!ANDROID_SDK_ROOT!\platforms" set "SDK_ROOT=!ANDROID_SDK_ROOT!"
    )
    if not defined SDK_ROOT (
        if defined ANDROID_HOME (
            if exist "!ANDROID_HOME!\platforms" set "SDK_ROOT=!ANDROID_HOME!"
        )
    )
)

if not defined SDK_ROOT (
    call :fail "Android SDK not found. Expected ..\AI_Architector\build_system\sdk, ANDROID_SDK_ROOT or ANDROID_HOME."
    exit /b 1
)
for %%I in ("%SDK_ROOT%") do set "SDK_ROOT=%%~fI"
echo [INFO] Android SDK: "%SDK_ROOT%"

rem Prefer API 35 or 34. The local SDK currently contains API 37.0, which is
rem also valid for compilation while the manifest continues to target API 35.
set "AI_SDK_ROOT=!SDK_ROOT!"
set "PLATFORM_DIR="
for /f "usebackq delims=" %%D in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $root=$env:AI_SDK_ROOT; $platformRoot=Join-Path $root 'platforms'; $selected=$null; foreach($name in @('android-35','android-34')) { $candidate=Join-Path $platformRoot $name; if(Test-Path (Join-Path $candidate 'android.jar')) { $selected=$candidate; break } }; if($null -eq $selected) { $selected=Get-ChildItem -LiteralPath $platformRoot -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'android.jar') } | Sort-Object { try { [version]($_.Name -replace '^android-','') } catch { [version]'0.0' } } -Descending | Select-Object -First 1 -ExpandProperty FullName }; if($selected) { $selected }"`) do set "PLATFORM_DIR=%%D"
if not defined PLATFORM_DIR (
    call :fail "No Android platform containing android.jar was found under %SDK_ROOT%\platforms."
    exit /b 1
)
set "ANDROID_JAR=!PLATFORM_DIR!\android.jar"
if not exist "!ANDROID_JAR!" (
    call :fail "Android platform jar is missing: !ANDROID_JAR!"
    exit /b 1
)
echo [INFO] Android platform: "!PLATFORM_DIR!"

rem --- Locate the newest usable Build Tools -----------------------------------
set "BUILD_TOOLS_DIR="
for /f "usebackq delims=" %%D in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $root=$env:AI_SDK_ROOT; $toolsRoot=Join-Path $root 'build-tools'; Get-ChildItem -LiteralPath $toolsRoot -Directory | Where-Object { Test-Path (Join-Path $_.FullName 'aapt2.exe') } | Sort-Object { try { [version]($_.Name -replace '-.*$','') } catch { [version]'0.0' } } -Descending | Select-Object -First 1 -ExpandProperty FullName"`) do set "BUILD_TOOLS_DIR=%%D"
if not defined BUILD_TOOLS_DIR (
    call :fail "No usable Android Build Tools directory was found under %SDK_ROOT%\build-tools."
    exit /b 1
)
for %%I in ("%BUILD_TOOLS_DIR%") do set "BUILD_TOOLS_DIR=%%~fI"

set "AAPT2=%BUILD_TOOLS_DIR%\aapt2.exe"
set "AAPT=%BUILD_TOOLS_DIR%\aapt.exe"
set "D8=%BUILD_TOOLS_DIR%\d8.bat"
set "ZIPALIGN=%BUILD_TOOLS_DIR%\zipalign.exe"
set "APKSIGNER=%BUILD_TOOLS_DIR%\apksigner.bat"
for %%T in ("%AAPT2%" "%AAPT%" "%D8%" "%ZIPALIGN%" "%APKSIGNER%") do (
    if not exist "%%~T" (
        call :fail "Required Android build tool is missing: %%~T"
        exit /b 1
    )
)
echo [INFO] Build Tools: "%BUILD_TOOLS_DIR%"

rem --- Locate a JDK with javac, jar, keytool and java --------------------------
set "JAVAC_EXE="
if defined JAVA_HOME (
    if exist "%JAVA_HOME%\bin\javac.exe" set "JAVAC_EXE=%JAVA_HOME%\bin\javac.exe"
)
if not defined JAVAC_EXE (
    for /f "delims=" %%J in ('where javac.exe 2^>nul') do if not defined JAVAC_EXE set "JAVAC_EXE=%%J"
)
if not defined JAVAC_EXE (
    call :fail "javac.exe was not found. Install a JDK 17 or newer or set JAVA_HOME."
    exit /b 1
)
for %%J in ("%JAVAC_EXE%") do set "JAVAC_EXE=%%~fJ"
for %%J in ("%JAVAC_EXE%") do set "JAVAC_DIR=%%~dpJ"
set "AI_JAVA_EXE=!JAVAC_DIR!java.exe"
if not exist "!AI_JAVA_EXE!" (
    call :fail "A JDK java.exe was not found next to javac.exe: !JAVAC_DIR!"
    exit /b 1
)

rem The Windows javapath directory may contain launchers without the rest of
rem the JDK. Ask java itself for the real java.home and use that installation.
set "DISCOVERED_JAVA_HOME="
for /f "usebackq delims=" %%H in (`powershell -NoProfile -ExecutionPolicy Bypass -Command "$match = & $env:AI_JAVA_EXE '-XshowSettings:properties' '-version' 2>&1 | Select-String -SimpleMatch 'java.home =' | Select-Object -First 1; if($null -ne $match -and $match.Line -match 'java.home\s*=\s*(.+)$') { $matches[1].Trim() }"`) do set "DISCOVERED_JAVA_HOME=%%H"
if defined DISCOVERED_JAVA_HOME (
    for %%I in ("!DISCOVERED_JAVA_HOME!") do set "JAVA_HOME=%%~fI"
) else (
    for %%I in ("!JAVAC_DIR!..") do set "JAVA_HOME=%%~fI"
)

if not exist "%JAVA_HOME%\bin\javac.exe" (
    call :fail "The detected Java home does not contain javac.exe: %JAVA_HOME%"
    exit /b 1
)
set "PATH=%JAVA_HOME%\bin;%PATH%"

set "JAR_EXE=%JAVA_HOME%\bin\jar.exe"
set "KEYTOOL_EXE=%JAVA_HOME%\bin\keytool.exe"
if not exist "%JAR_EXE%" (
    set "JAR_FALLBACK="
    for /f "delims=" %%J in ('where jar.exe 2^>nul') do if not defined JAR_FALLBACK set "JAR_FALLBACK=%%J"
    if defined JAR_FALLBACK set "JAR_EXE=!JAR_FALLBACK!"
)
if not exist "%KEYTOOL_EXE%" (
    set "KEYTOOL_FALLBACK="
    for /f "delims=" %%J in ('where keytool.exe 2^>nul') do if not defined KEYTOOL_FALLBACK set "KEYTOOL_FALLBACK=%%J"
    if defined KEYTOOL_FALLBACK set "KEYTOOL_EXE=!KEYTOOL_FALLBACK!"
)
if not exist "%JAR_EXE%" (
    call :fail "jar.exe was not found in %JAVA_HOME%\bin or on PATH."
    exit /b 1
)
if not exist "%KEYTOOL_EXE%" (
    call :fail "keytool.exe was not found in %JAVA_HOME%\bin or on PATH."
    exit /b 1
)
echo [INFO] Java/JDK: "%JAVA_HOME%"

if "%CHECK_ONLY%"=="1" (
    echo [INFO] Diagnostic check completed successfully. No files were built.
    exit /b 0
)

rem --- Clean stale manual artifacts ------------------------------------------
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"
if exist "%FINAL_APK%" del /q "%FINAL_APK%"

mkdir "%BUILD_DIR%\compiled" >nul 2>&1
mkdir "%BUILD_DIR%\generated" >nul 2>&1
mkdir "%BUILD_DIR%\classes" >nul 2>&1
mkdir "%BUILD_DIR%\dex" >nul 2>&1
mkdir "%BUILD_DIR%\package" >nul 2>&1
mkdir "%APP_DIR%\keystore" >nul 2>&1
mkdir "%PROJECT_ROOT%\downloads" >nul 2>&1

rem AGP 8 expects the package to come from namespace, while standalone aapt2
rem requires it in the manifest. Create a temporary package-qualified copy; the
rem checked-in Gradle manifest remains modern and warning-free.
set "MERGED_MANIFEST=%BUILD_DIR%\AndroidManifest.xml"
set "AI_MANIFEST_SOURCE=%MANIFEST_FILE%"
set "AI_MANIFEST_TARGET=%MERGED_MANIFEST%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$doc=New-Object System.Xml.XmlDocument; $doc.PreserveWhitespace=$true; $doc.Load($env:AI_MANIFEST_SOURCE); $doc.DocumentElement.SetAttribute('package','com.aiarchitector.app'); $doc.Save($env:AI_MANIFEST_TARGET)"
if errorlevel 1 (
    call :fail "Could not prepare the standalone AndroidManifest.xml."
    exit /b 1
)

rem --- Refresh bundled web files from the project root ------------------------
if not exist "%WEB_ASSET_DIR%" mkdir "%WEB_ASSET_DIR%" >nul 2>&1
for %%F in (index.html style.css script.js favicon.svg site.webmanifest) do (
    if exist "!PROJECT_ROOT!\%%F" (
        echo [INFO] Copying %%F from the project root.
        copy /Y "!PROJECT_ROOT!\%%F" "!WEB_ASSET_DIR!\%%F" >nul
        if errorlevel 1 (
            call :fail "Could not copy %%F into the bundled web assets."
            exit /b 1
        )
    ) else (
        if exist "!WEB_ASSET_DIR!\%%F" (
            echo [INFO] Root %%F is not available yet; retaining the bundled fallback.
        ) else (
            call :fail "Neither the root nor bundled version of %%F exists."
            exit /b 1
        )
    )
)
if not exist "%WEB_ASSET_DIR%\index.html" (
    call :fail "The bundled entry point assets/www/index.html is missing."
    exit /b 1
)

set "COMPILED_RES=%BUILD_DIR%\compiled\resources.zip"
set "RESOURCE_APK=%BUILD_DIR%\package\AI_Architector-resources.apk"
set "GENERATED_DIR=%BUILD_DIR%\generated"
set "CLASSES_DIR=%BUILD_DIR%\classes"
set "CLASSES_JAR=%BUILD_DIR%\app-classes.jar"
set "DEX_DIR=%BUILD_DIR%\dex"
set "PACKAGE_DIR=%BUILD_DIR%\package"
set "JAVAC_SOURCES=%BUILD_DIR%\javac-sources.txt"
set "ALIGNED_APK=%BUILD_DIR%\AI_Architector-aligned-unsigned.apk"
set "SIGNED_APK=%BUILD_DIR%\AI_Architector-debug.apk"

rem --- Compile and link resources --------------------------------------------
echo [1/7] Compiling Android resources...
"%AAPT2%" compile --dir "%RESOURCE_DIR%" -o "%COMPILED_RES%"
if errorlevel 1 (
    call :fail "aapt2 resource compilation failed."
    exit /b 1
)

echo [2/7] Linking manifest, resources and web assets...
"%AAPT2%" link -o "%RESOURCE_APK%" -I "%ANDROID_JAR%" --manifest "%MERGED_MANIFEST%" --java "%GENERATED_DIR%" -A "%ASSET_ROOT%" --min-sdk-version %MIN_SDK% --target-sdk-version %TARGET_SDK% --version-code %VERSION_CODE% --version-name "%VERSION_NAME%" --auto-add-overlay "%COMPILED_RES%"
if errorlevel 1 (
    call :fail "aapt2 resource linking failed."
    exit /b 1
)

rem --- Compile Java and create classes.dex -----------------------------------
echo [3/7] Compiling Java sources...
if exist "%JAVAC_SOURCES%" del /q "%JAVAC_SOURCES%"
rem javac argument files treat backslashes as escape characters. Write portable
rem forward-slash paths so Windows paths are not corrupted during compilation.
set "AI_JAVA_SOURCE_DIR=%JAVA_SOURCE_DIR%"
set "AI_GENERATED_DIR=%GENERATED_DIR%"
set "AI_JAVAC_SOURCES=%JAVAC_SOURCES%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$roots=@($env:AI_JAVA_SOURCE_DIR,$env:AI_GENERATED_DIR); $files=@(); foreach($root in $roots){ if(Test-Path -LiteralPath $root){ $files += Get-ChildItem -LiteralPath $root -Recurse -File -Filter '*.java' } }; $files | Sort-Object FullName -Unique | ForEach-Object { ([char]34) + $_.FullName.Replace('\','/') + ([char]34) } | Set-Content -LiteralPath $env:AI_JAVAC_SOURCES -Encoding ascii"
if errorlevel 1 (
    call :fail "Could not prepare the javac source list."
    exit /b 1
)
for %%A in ("%JAVAC_SOURCES%") do if %%~zA LSS 1 (
    call :fail "No Java source files were found for compilation."
    exit /b 1
)
"%JAVAC_EXE%" -encoding UTF-8 -source 8 -target 8 -Xlint:-options -classpath "%ANDROID_JAR%" -d "%CLASSES_DIR%" "@%JAVAC_SOURCES%"
if errorlevel 1 (
    call :fail "javac compilation failed."
    exit /b 1
)

"%JAR_EXE%" cf "%CLASSES_JAR%" -C "%CLASSES_DIR%" .
if errorlevel 1 (
    call :fail "Could not package compiled Java classes into a jar."
    exit /b 1
)

echo [4/7] Converting classes to DEX...
call "%D8%" --min-api %MIN_SDK% --lib "%ANDROID_JAR%" --output "%DEX_DIR%" "%CLASSES_JAR%"
if errorlevel 1 (
    call :fail "d8 dex conversion failed."
    exit /b 1
)
if not exist "%DEX_DIR%\classes.dex" (
    call :fail "d8 completed without creating classes.dex."
    exit /b 1
)

rem --- Add DEX to the resource APK -------------------------------------------
copy /Y "%DEX_DIR%\classes.dex" "%PACKAGE_DIR%\classes.dex" >nul
if errorlevel 1 (
    call :fail "Could not stage classes.dex for APK packaging."
    exit /b 1
)
pushd "%PACKAGE_DIR%" >nul
"%AAPT%" add -f "%RESOURCE_APK%" classes.dex
set "AAPT_ADD_RESULT=!ERRORLEVEL!"
popd >nul
if not "!AAPT_ADD_RESULT!"=="0" (
    call :fail "aapt could not add classes.dex to the APK."
    exit /b 1
)

rem --- Align and sign ---------------------------------------------------------
echo [5/7] Aligning the APK...
"%ZIPALIGN%" -f 4 "%RESOURCE_APK%" "%ALIGNED_APK%"
if errorlevel 1 (
    call :fail "zipalign failed."
    exit /b 1
)

if not exist "%KEYSTORE_FILE%" (
    echo [INFO] Generating a debug keystore...
    "%KEYTOOL_EXE%" -genkeypair -v -keystore "%KEYSTORE_FILE%" -storetype JKS -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug,O=Android,C=US"
    if errorlevel 1 (
        call :fail "Could not generate the debug keystore."
        exit /b 1
    )
)

echo [6/7] Signing the APK...
call "%APKSIGNER%" sign --ks "%KEYSTORE_FILE%" --ks-key-alias androiddebugkey --ks-pass "pass:android" --key-pass "pass:android" --out "%SIGNED_APK%" "%ALIGNED_APK%"
if errorlevel 1 (
    call :fail "apksigner failed to sign the APK."
    exit /b 1
)

rem --- Verify, publish and verify the published copy -------------------------
echo [7/7] Verifying and publishing the APK...
"%ZIPALIGN%" -c -v 4 "%SIGNED_APK%"
if errorlevel 1 (
    call :fail "The signed APK failed the zipalign verification."
    exit /b 1
)
call "%APKSIGNER%" verify --verbose --print-certs "%SIGNED_APK%"
if errorlevel 1 (
    call :fail "The signed APK failed apksigner verification."
    exit /b 1
)

"%AAPT%" dump badging "%SIGNED_APK%" > "%BUILD_DIR%\badging.txt"
if errorlevel 1 (
    call :fail "aapt could not inspect the built APK."
    exit /b 1
)
findstr /C:"package: name='com.aiarchitector.app'" "%BUILD_DIR%\badging.txt" >nul
if errorlevel 1 (
    call :fail "The built APK does not contain the expected package name."
    exit /b 1
)
"%AAPT%" list "%SIGNED_APK%" > "%BUILD_DIR%\apk-files.txt"
if errorlevel 1 (
    call :fail "aapt could not list the built APK contents."
    exit /b 1
)
findstr /C:"assets/www" "%BUILD_DIR%\apk-files.txt" >nul
if errorlevel 1 (
    rem Windows aapt may print directory separators as backslashes.
    findstr /C:"assets\www" "%BUILD_DIR%\apk-files.txt" >nul
    if errorlevel 1 (
        call :fail "The built APK does not contain the bundled web application."
        exit /b 1
    )
)
for %%F in (index.html style.css script.js favicon.svg site.webmanifest) do (
    findstr /L /C:"assets/www\%%F" "%BUILD_DIR%\apk-files.txt" >nul
    if errorlevel 1 (
        findstr /L /C:"assets\www\%%F" "%BUILD_DIR%\apk-files.txt" >nul
        if errorlevel 1 (
            call :fail "The built APK is missing the bundled web file assets\www\%%F."
            exit /b 1
        )
    )
)

copy /Y "%SIGNED_APK%" "%FINAL_APK%" >nul
if errorlevel 1 (
    call :fail "Could not copy the APK to %FINAL_APK%."
    exit /b 1
)
for %%A in ("%FINAL_APK%") do set "APK_SIZE=%%~zA"
if !APK_SIZE! LSS 1 (
    call :fail "The published APK is empty."
    exit /b 1
)

echo.
echo ================================================================
echo  BUILD SUCCESSFUL
echo  APK: "%FINAL_APK%"
echo  Size: !APK_SIZE! bytes
echo ================================================================
exit /b 0

:fail
echo [ERROR] %~1
exit /b 1
