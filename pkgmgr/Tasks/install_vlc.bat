@echo off
setlocal enabledelayedexpansion

echo ========================================
echo STI Package Manager - Instalando VLC
echo ========================================
echo.

set LOG_DIR=C:\ProgramData\PkgMgr\Logs
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

set LOG_FILE=%LOG_DIR%\%COMPUTERNAME%_%date:~6,4%%date:~3,2%%date:~0,2%_%time:~0,2%%time:~3,2%.log
set CACHE_DIR=C:\ProgramData\PkgMgr\Cache
if not exist "%CACHE_DIR%" mkdir "%CACHE_DIR%"

echo [%date% %time%] Inicio da instalacao > "%LOG_FILE%"
echo Computador: %COMPUTERNAME% >> "%LOG_FILE%"
echo Usuario: %USERNAME% >> "%LOG_FILE%"
echo ======================================== >> "%LOG_FILE%"

REM 1. Verificar se VLC ja esta instalado
echo Verificando se VLC ja esta instalado... >> "%LOG_FILE%"
set VLC_INSTALLED=0

REM Verificar em varios locais possiveis
for %%p in (
    "%ProgramFiles%\VideoLAN\VLC\vlc.exe"
    "%ProgramFiles(x86)%\VideoLAN\VLC\vlc.exe"
    "C:\Program Files\VideoLAN\VLC\vlc.exe"
    "C:\Program Files (x86)\VideoLAN\VLC\vlc.exe"
) do (
    if exist "%%p" (
        echo ✅ VLC encontrado em: %%p >> "%LOG_FILE%"
        set VLC_INSTALLED=1
        set VLC_PATH=%%p
    )
)

if %VLC_INSTALLED% equ 1 (
    echo VLC ja esta instalado em: %VLC_PATH% >> "%LOG_FILE%"
    echo ✅ VLC ja esta instalado neste computador.
    exit /b 0
)

echo VLC nao encontrado, prosseguindo com instalacao... >> "%LOG_FILE%"

REM 2. METODO 1: Verificar se ja temos o instalador em cache
set INSTALLER_PATH=%CACHE_DIR%\vlc_installer.exe
set INSTALLER_URL=https://get.videolan.org/vlc/3.0.20/win64/vlc-3.0.20-win64.exe

if exist "%INSTALLER_PATH%" (
    echo Usando instalador em cache: %INSTALLER_PATH% >> "%LOG_FILE%"
    echo 📦 Usando instalador em cache...
    goto :install
)

REM 3. METODO 2: Tentar baixar com diferentes metodos
echo Baixando instalador do VLC... >> "%LOG_FILE%"
echo 🌐 Baixando instalador do VLC...

REM Metodo A: Usar bitsadmin (funciona como SYSTEM)
echo Tentando baixar com bitsadmin... >> "%LOG_FILE%"
bitsadmin /transfer "VLCDownload" /download /priority high "%INSTALLER_URL%" "%INSTALLER_PATH%"

if not exist "%INSTALLER_PATH%" (
    echo Bitsadmin falhou, tentando PowerShell... >> "%LOG_FILE%"

    REM Metodo B: PowerShell com configuracoes de proxy/system
    powershell -ExecutionPolicy Bypass -Command ^
        "try { ^
            $ProgressPreference = 'SilentlyContinue'; ^
            Invoke-WebRequest -Uri '%INSTALLER_URL%' ^
                -OutFile '%INSTALLER_PATH%' ^
                -UseBasicParsing ^
                -UserAgent 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'; ^
            Write-Output 'Download concluido via PowerShell' >> '%LOG_FILE%'; ^
        } catch { ^
            Write-Output 'ERRO PowerShell: $_' >> '%LOG_FILE%'; ^
            exit 1; ^
        }"
)

if not exist "%INSTALLER_PATH%" (
    REM Metodo C: Usar certutil (fallback)
    echo Tentando baixar com certutil... >> "%INSTALLER_PATH%.tmp"
    certutil -urlcache -split -f "%INSTALLER_URL%" "%INSTALLER_PATH%.tmp" >nul 2>&1

    if exist "%INSTALLER_PATH%.tmp" (
        move /y "%INSTALLER_PATH%.tmp" "%INSTALLER_PATH%" >nul
        echo Download concluido via certutil >> "%LOG_FILE%"
    )
)

if not exist "%INSTALLER_PATH%" (
    echo ❌ ERRO: Nao foi possivel baixar o instalador >> "%LOG_FILE%"
    echo ❌ ERRO: Nao foi possivel baixar o instalador do VLC.
    echo.
    echo Solucoes:
    echo 1. Verifique a conexao com a internet
    echo 2. Baixe manualmente e copie para: %CACHE_DIR%
    echo 3. Contate o suporte de TI
    exit /b 1
)

:install
REM 4. Instalar o VLC
echo Instalando VLC... >> "%LOG_FILE%"
echo 🔧 Instalando VLC para todos usuarios...

REM Instalar silenciosamente para todos usuarios
start /wait "" "%INSTALLER_PATH%" /S /NCRC

REM Aguardar a instalacao
timeout /t 10 /nobreak >nul

REM 5. Verificar se a instalacao foi bem sucedida
echo Verificando instalacao... >> "%LOG_FILE%"
set INSTALL_SUCCESS=0

for %%p in (
    "%ProgramFiles%\VideoLAN\VLC\vlc.exe"
    "%ProgramFiles(x86)%\VideoLAN\VLC\vlc.exe"
) do (
    if exist "%%p" (
        echo ✅ VLC instalado em: %%p >> "%LOG_FILE%"
        set INSTALL_SUCCESS=1
        set VLC_PATH=%%p
    )
)

if %INSTALL_SUCCESS% equ 1 (
    echo ✅ VLC instalado com sucesso! >> "%LOG_FILE%"
    echo ✅ VLC instalado com sucesso!

    REM Criar atalhos
    echo Criando atalhos... >> "%LOG_FILE%"

    REM Atalho na area de trabalho publica
    if exist "%PUBLIC%\Desktop" (
        powershell -Command ^
            "$WshShell = New-Object -ComObject WScript.Shell; ^
             $Shortcut = $WshShell.CreateShortcut('%PUBLIC%\Desktop\VLC Media Player.lnk'); ^
             $Shortcut.TargetPath = '%VLC_PATH%'; ^
             $Shortcut.Save();" 2>> "%LOG_FILE%"
        echo Atalho criado na area de trabalho publica >> "%LOG_FILE%"
    )

    REM Atalho no menu iniciar
    if exist "%ProgramData%\Microsoft\Windows\Start Menu\Programs" (
        powershell -Command ^
            "$WshShell = New-Object -ComObject WScript.Shell; ^
             $Shortcut = $WshShell.CreateShortcut('%ProgramData%\Microsoft\Windows\Start Menu\Programs\VLC Media Player.lnk'); ^
             $Shortcut.TargetPath = '%VLC_PATH%'; ^
             $Shortcut.Save();" 2>> "%LOG_FILE%"
        echo Atalho criado no Menu Iniciar >> "%LOG_FILE%"
    )

    echo ======================================== >> "%LOG_FILE%"
    echo [%date% %time%] Instalacao concluida com sucesso! >> "%LOG_FILE%"

    REM Mostrar notificacao (se possivel)
    echo Instalacao completa! Verifique a area de trabalho publica.

    exit /b 0

) else (
    echo ❌ ERRO: A instalacao do VLC falhou >> "%LOG_FILE%"
    echo ❌ ERRO: A instalacao do VLC falhou.
    echo Verifique o arquivo de log: %LOG_FILE%

    exit /b 1
)