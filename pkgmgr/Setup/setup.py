import os
import sys
import subprocess
import ctypes
import tempfile
import urllib.request
import ssl


def is_admin():
    return ctypes.windll.shell32.IsUserAnAdmin()


def require_admin():
    if not is_admin():
        print("ERRO: Execute como ADMINISTRADOR!")
        input("Pressione ENTER para sair...")
        sys.exit(1)


def download_vlc_offline():
    """Baixa o VLC OFFLINE como Admin (tem acesso à internet)"""

    print("\n" + "=" * 60)
    print("DOWNLOAD DO INSTALADOR VLC (Modo Admin)")
    print("=" * 60)

    cache_dir = r"C:\ProgramData\PkgMgr\Cache"
    installer_path = os.path.join(cache_dir, "vlc_installer.exe")
    url = "https://get.videolan.org/vlc/3.0.20/win64/vlc-3.0.20-win64.exe"

    if not os.path.exists(cache_dir):
        os.makedirs(cache_dir)

    # Se já existe, verificar se está OK - TAMANHO CORRIGIDO (VLC 3.0.20 tem ~42-44MB)
    if os.path.exists(installer_path):
        size = os.path.getsize(installer_path)
        # VLC 3.0.20 tem aproximadamente 42-44MB
        if size > 40000000:  # > 40MB = provavelmente completo (CORRIGIDO)
            print(f"✅ Instalador já em cache: {installer_path}")
            print(f"   Tamanho: {size / 1024 / 1024:.2f} MB")
            return True
        else:
            print(f"⚠ Instalador muito pequeno ({size/1024/1024:.2f} MB), baixando novamente...")
            os.remove(installer_path)

    print(f"🌐 Baixando VLC...")
    print(f"   URL: {url}")
    print(f"   Destino: {installer_path}")
    print("\n   Isso pode levar alguns minutos (arquivo ~42MB)...")

    try:
        # Desabilitar verificação SSL para evitar problemas
        ssl._create_default_https_context = ssl._create_unverified_context

        # Usar urllib para download simples
        def show_progress(block_num, block_size, total_size):
            downloaded = block_num * block_size
            percent = min(100, downloaded * 100 / total_size)
            if total_size > 0:
                mb_downloaded = downloaded / 1024 / 1024
                mb_total = total_size / 1024 / 1024
                print(f"\r   Progresso: {percent:.1f}% ({mb_downloaded:.1f}/{mb_total:.1f} MB)", end="")

        urllib.request.urlretrieve(url, installer_path, show_progress)

        print()  # Nova linha após progresso

        if os.path.exists(installer_path):
            size = os.path.getsize(installer_path)
            # Verificação de tamanho CORRIGIDA
            if size > 40000000:  # > 40MB (CORRIGIDO)
                print(f"\n✅ Download completo!")
                print(f"   Tamanho: {size / 1024 / 1024:.2f} MB")
                print(f"   Status: Tamanho correto para VLC 3.0.20")
                return True
            else:
                print(f"❌ Arquivo muito pequeno: {size/1024/1024:.2f} MB (esperado: ~42MB)")
                print(f"   O arquivo pode estar corrompido ou incompleto.")
                return False
        else:
            print("❌ Arquivo não foi baixado")
            return False

    except Exception as e:
        print(f"\n❌ Erro no download: {e}")

        # Tentar método alternativo com PowerShell
        print("\nTentando método alternativo...")
        ps_script = f'''
$url = "{url}"
$output = "{installer_path}"
$ProgressPreference = 'SilentlyContinue'

try {{
    Write-Host "Baixando com PowerShell..." -ForegroundColor Yellow
    $response = Invoke-WebRequest -Uri $url -OutFile $output -UseBasicParsing
    if (Test-Path $output) {{
        $size = (Get-Item $output).Length
        $sizeMB = [math]::Round($size/1MB, 2)
        Write-Host "✅ Download completo! Tamanho: $sizeMB MB" -ForegroundColor Green
        if ($size -gt 40000000) {{
            Write-Host "✅ Tamanho correto para VLC 3.0.20" -ForegroundColor Green
        }} else {{
            Write-Host "⚠ Tamanho menor que o esperado (~42MB)" -ForegroundColor Yellow
        }}
        exit 0
    }} else {{
        Write-Host "❌ Arquivo não criado" -ForegroundColor Red
        exit 1
    }}
}} catch {{
    Write-Host "❌ Erro: $_" -ForegroundColor Red
    exit 1
}}
'''

        ps_file = os.path.join(tempfile.gettempdir(), "dl.ps1")
        with open(ps_file, 'w', encoding='utf-8') as f:
            f.write(ps_script)

        result = subprocess.run(
            ["powershell", "-ExecutionPolicy", "Bypass", "-File", ps_file],
            capture_output=True,
            text=True
        )

        if result.returncode == 0:
            print("✅ Download concluído via PowerShell")
            return True
        else:
            print(f"❌ Falha no download: {result.stderr}")
            return False


def create_install_script():
    """Cria script de instalação OFFLINE - VERSÃO CORRIGIDA"""

    print("\n" + "=" * 60)
    print("CRIANDO SCRIPT DE INSTALAÇÃO OFFLINE")
    print("=" * 60)

    script_content = '''@echo off
setlocal enabledelayedexpansion

echo ========================================
echo STI Package Manager - Instalando VLC
echo ========================================
echo.

set LOG_DIR=C:\\ProgramData\\PkgMgr\\Logs
if not exist "%LOG_DIR%" mkdir "%LOG_DIR%"

set LOG_FILE=%LOG_DIR%\\%COMPUTERNAME%_%date:~6,4%%date:~3,2%%date:~0,2%_%time:~0,2%%time:~3,2%.log
set INSTALLER_PATH=C:\\ProgramData\\PkgMgr\\Cache\\vlc_installer.exe

echo [%date% %time%] Inicio da instalacao > "%LOG_FILE%"
echo Computador: %COMPUTERNAME% >> "%LOG_FILE%"
echo Usuario: %USERNAME% >> "%LOG_FILE%"
echo ======================================== >> "%LOG_FILE%"

REM 1. Verificar se VLC ja esta instalado
echo Verificando se VLC ja esta instalado... >> "%LOG_FILE%"
set VLC_FOUND=0

for %%p in (
    "%ProgramFiles%\\VideoLAN\\VLC\\vlc.exe"
    "%ProgramFiles(x86)%\\VideoLAN\\VLC\\vlc.exe"
) do (
    if exist "%%p" (
        echo ✅ VLC ja instalado em: %%p >> "%LOG_FILE%"
        set VLC_FOUND=1
    )
)

if %VLC_FOUND% equ 1 (
    echo VLC ja esta instalado. Saindo. >> "%LOG_FILE%"
    echo ✅ VLC ja esta instalado neste computador.
    exit /b 0
)

REM 2. Verificar se o instalador existe
echo Verificando instalador local... >> "%LOG_FILE%"
if not exist "%INSTALLER_PATH%" (
    echo ❌ ERRO: Instalador nao encontrado: %INSTALLER_PATH% >> "%LOG_FILE%"
    echo ❌ ERRO: Instalador do VLC nao encontrado.
    echo.
    echo Solucao:
    echo 1. Execute o setup como Administrador para baixar
    echo 2. Contate o suporte de TI
    exit /b 1
)

echo ✅ Instalador encontrado: %INSTALLER_PATH% >> "%LOG_FILE%"
for %%F in ("%INSTALLER_PATH%") do (
    set /a SIZE_MB=%%~zF/1048576
    echo Tamanho: %%~zF bytes (!SIZE_MB! MB) >> "%LOG_FILE%"
)

REM 3. Instalar VLC
echo Instalando VLC... >> "%LOG_FILE%"
echo 🔧 Instalando VLC para todos usuarios...

REM Instalar silenciosamente
start /wait "" "%INSTALLER_PATH%" /S /NCRC

REM Aguardar instalacao
timeout /t 15 /nobreak >nul

REM 4. Verificar instalacao
echo Verificando instalacao... >> "%LOG_FILE%"
set INSTALL_SUCCESS=0

for %%p in (
    "%ProgramFiles%\\VideoLAN\\VLC\\vlc.exe"
    "%ProgramFiles(x86)%\\VideoLAN\\VLC\\vlc.exe"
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
    if exist "%PUBLIC%\\Desktop" (
        echo Criando atalho na area de trabalho publica... >> "%LOG_FILE%"
        powershell -Command ^
            "$WshShell = New-Object -ComObject WScript.Shell; ^
             $Shortcut = $WshShell.CreateShortcut('%PUBLIC%\\Desktop\\VLC Media Player.lnk'); ^
             $Shortcut.TargetPath = '%VLC_PATH%'; ^
             $Shortcut.Save();" 2>> "%LOG_FILE%"
    )

    REM Atalho no menu iniciar
    if exist "%ProgramData%\\Microsoft\\Windows\\Start Menu\\Programs" (
        echo Criando atalho no Menu Iniciar... >> "%LOG_FILE%"
        powershell -Command ^
            "$WshShell = New-Object -ComObject WScript.Shell; ^
             $Shortcut = $WshShell.CreateShortcut('%ProgramData%\\Microsoft\\Windows\\Start Menu\\Programs\\VLC Media Player.lnk'); ^
             $Shortcut.TargetPath = '%VLC_PATH%'; ^
             $Shortcut.Save();" 2>> "%LOG_FILE%"
    )

    echo ======================================== >> "%LOG_FILE%"
    echo [%date% %time%] Instalacao concluida com sucesso! >> "%LOG_FILE%"

    REM Mensagem final
    echo.
    echo 🎉 INSTALACAO COMPLETA!
    echo.
    echo O VLC foi instalado com sucesso.
    echo Verifique:
    echo 1. Area de trabalho publica
    echo 2. Menu Iniciar > VideoLAN
    echo.

    exit /b 0

) else (
    echo ❌ ERRO: A instalacao do VLC falhou >> "%LOG_FILE%"
    echo ❌ ERRO: A instalacao do VLC falhou.
    echo.
    echo Tente:
    echo 1. Execute o setup como Administrador novamente
    echo 2. Verifique o log: %LOG_FILE%

    exit /b 1
)
'''

    script_path = r"C:\ProgramData\PkgMgr\install_vlc_offline.bat"

    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(script_content)

    print(f"✅ Script de instalação offline criado: {script_path}")
    return script_path


def create_task_simple():
    """Cria tarefa SIMPLES que executa script local"""

    task_name = "STI_Install_VLC"
    task_path = f"\\{task_name}"
    script_path = r"C:\ProgramData\PkgMgr\install_vlc_offline.bat"

    print("\n" + "=" * 60)
    print("CRIANDO TAREFA AGENDADA OFFLINE")
    print("=" * 60)

    # 1. Deletar se existir
    print("\n1. Removendo tarefa existente...")
    subprocess.run(["schtasks", "/delete", "/tn", task_path, "/f"],
                   capture_output=True)

    # 2. Criar XML simples
    xml_content = f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>Instala VLC Media Player (modo offline)</Description>
  </RegistrationInfo>
  <Triggers>
    <LogonTrigger>
      <Enabled>true</Enabled>
    </LogonTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>S-1-5-18</UserId>
      <RunLevel>HighestAvailable</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{script_path}</Command>
    </Exec>
  </Actions>
</Task>'''

    # Salvar XML
    temp_dir = tempfile.gettempdir()
    xml_file = os.path.join(temp_dir, "task_offline.xml")

    with open(xml_file, 'wb') as f:
        f.write(b'\xFF\xFE')
        f.write(xml_content.encode('utf-16-le'))

    print(f"2. XML criado: {xml_file}")

    # 3. Criar tarefa
    print("3. Criando tarefa...")
    result = subprocess.run(
        ["schtasks", "/create", "/tn", task_path, "/xml", xml_file, "/f"],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print("✅ Tarefa criada com sucesso!")
    else:
        print(f"❌ Erro: {result.stderr}")

        # Método ultra simples
        print("\nTentando método direto...")
        cmd = f'schtasks /create /tn "{task_path}" /tr "{script_path}" /sc onlogon /ru SYSTEM /rl HIGHEST /f'
        os.system(cmd)

    # 4. Verificar
    print("\n4. Verificando tarefa...")
    result = subprocess.run(
        ["schtasks", "/query", "/tn", task_path],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print("✅ Tarefa existe e está pronta")

        # Testar execução
        test_result = subprocess.run(
            ["schtasks", "/run", "/tn", task_path],
            capture_output=True,
            text=True
        )

        if test_result.returncode == 0:
            print("✅ Tarefa pode ser executada")
        else:
            print(f"⚠ Execução retornou código: {test_result.returncode}")
    else:
        print(f"❌ Tarefa não encontrada")

    return task_path


def create_user_wrapper(task_path):
    """Cria wrapper SIMPLES para usuários"""

    wrapper_content = f'''@echo off
echo ⚡ STI Package Manager
echo =====================
echo.

echo 🔧 Iniciando instalacao do VLC...
echo.

echo Executando tarefa agendada...
schtasks /run /tn "{task_path}"

if %errorlevel% equ 0 (
    echo.
    echo ✅ Instalacao iniciada!
    echo.
    echo 📋 O VLC sera instalado em segundo plano.
    echo ⏱️ Aguarde alguns minutos...
    echo 📁 Verifique a area de trabalho publica
) else (
    echo.
    echo ❌ Erro ao iniciar instalacao.
    echo Codigo: %errorlevel%
    echo.
    echo 💡 Execute o setup como Administrador.
)

echo.
pause
'''

    # Criar na área de trabalho pública
    desktop = os.path.join(os.environ['PUBLIC'], 'Desktop')
    wrapper_path = os.path.join(desktop, 'Instalar VLC.bat')

    with open(wrapper_path, 'w', encoding='utf-8') as f:
        f.write(wrapper_content)

    print(f"✅ Wrapper criado: {wrapper_path}")
    return wrapper_path


def main():
    require_admin()

    print("\n" + "=" * 60)
    print("STI PACKAGE MANAGER - SETUP OFFLINE")
    print("=" * 60)

    # 1. Baixar VLC como Admin (tem internet)
    print("\n🔽 PASSO 1: Baixar instalador do VLC")
    print("   (Como Admin você tem acesso à internet)")

    if not download_vlc_offline():
        print("\n⚠ ATENÇÃO: Não foi possível baixar o instalador!")
        resposta = input("Deseja continuar mesmo assim? (S/N): ")
        if resposta.upper() != 'S':
            print("Setup cancelado.")
            return

    # 2. Criar script de instalação offline
    print("\n📝 PASSO 2: Criar script de instalação")
    script_path = create_install_script()

    # 3. Criar tarefa agendada
    print("\n⚙️ PASSO 3: Criar tarefa agendada")
    task_path = create_task_simple()

    # 4. Criar wrapper para usuários
    print("\n🎯 PASSO 4: Criar interface para usuários")
    wrapper_path = create_user_wrapper(task_path)

    print("\n" + "=" * 60)
    print("✅ SETUP COMPLETO!")
    print("=" * 60)

    print(f"\n📦 Instalador: C:\\ProgramData\\PkgMgr\\Cache\\vlc_installer.exe")
    print(f"⚙️ Script: {script_path}")
    print(f"🔧 Tarefa: {task_path}")
    print(f"🎯 Atalho: {wrapper_path}")

    print("\n📋 PRÓXIMOS PASSOS:")
    print("1. FAÇA LOGOUT como admin")
    print("2. ENTRE como usuário NORMAL")
    print(f"3. Execute: {wrapper_path}")
    print("4. Aguarde a instalação (sem necessidade de internet)")

    print("\n" + "=" * 60)
    input("Pressione ENTER para finalizar...")


if __name__ == "__main__":
    main()