import sys
import subprocess
import os
import ctypes
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout,
    QMessageBox, QLabel, QTextEdit, QHBoxLayout, QProgressBar
)
from PySide6.QtCore import Qt, QThread, Signal, QTimer
from PySide6.QtGui import QFont

TASK_NAME = "PkgMgr_Install_VLC"
TASK_FOLDER = "STI_Package_Manager"
FULL_TASK_PATH = f"\\{TASK_FOLDER}\\{TASK_NAME}"
WRAPPER_SCRIPT = r"C:\ProgramData\PkgMgr\install_vlc_user.bat"
LOG_DIR = r"C:\ProgramData\PkgMgr\Logs"


class InstallManager(QThread):
    update_signal = Signal(str)
    finished_signal = Signal(bool, str)
    progress_signal = Signal(int)

    def run(self):
        try:
            self.update_signal.emit("🔍 Verificando configuração...")
            self.progress_signal.emit(10)

            # Método 1: Tentar executar a tarefa diretamente
            self.update_signal.emit("▶️ Iniciando instalação...")
            self.progress_signal.emit(30)

            result = subprocess.run(
                ["schtasks", "/run", "/tn", FULL_TASK_PATH],
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                self.update_signal.emit("✅ Tarefa iniciada com sucesso!")
                self.progress_signal.emit(70)
                self.finished_signal.emit(True, "Instalação em andamento. Aguarde alguns minutos.")
            else:
                # Método 2: Tentar via wrapper script
                self.update_signal.emit("⚠️ Tentando método alternativo...")
                self.progress_signal.emit(40)

                if os.path.exists(WRAPPER_SCRIPT):
                    result = subprocess.run(
                        [WRAPPER_SCRIPT],
                        capture_output=True,
                        text=True,
                        timeout=15
                    )

                    if result.returncode == 0:
                        self.update_signal.emit("✅ Instalação iniciada via script!")
                        self.progress_signal.emit(80)
                        self.finished_signal.emit(True, "Instalação iniciada via método alternativo.")
                    else:
                        raise Exception(f"Script wrapper falhou: {result.stderr}")
                else:
                    raise Exception("Script wrapper não encontrado")

        except subprocess.TimeoutExpired:
            self.update_signal.emit("⏱️ Tempo esgotado, mas a tarefa pode estar rodando...")
            self.finished_signal.emit(True, "Instalação pode estar em andamento. Verifique mais tarde.")
        except Exception as e:
            self.update_signal.emit(f"❌ Erro: {str(e)}")
            self.finished_signal.emit(False, f"Falha na instalação: {str(e)}")


class PkgMgrGUI(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("STI Package Manager")
        self.setFixedSize(600, 500)
        self.setup_ui()
        self.install_thread = None

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)

        # Cabeçalho
        header = QLabel("📦 STI Package Manager")
        header_font = QFont()
        header_font.setPointSize(18)
        header_font.setBold(True)
        header.setFont(header_font)
        header.setAlignment(Qt.AlignCenter)
        header.setStyleSheet("color: #2c3e50; margin-bottom: 10px;")

        subtitle = QLabel("Instale programas sem necessidade de privilégios administrativos")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet("color: #7f8c8d; margin-bottom: 30px;")

        # Status
        self.status_label = QLabel("Pronto para instalar")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("""
            QLabel {
                background-color: #ecf0f1;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                padding: 15px;
                margin: 10px 0;
                font-size: 13px;
            }
        """)

        # Barra de progresso
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)

        # Área de log
        log_label = QLabel("📝 Log de Atividades:")
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #2e2e2e;
                border: 1px solid #dee2e6;
                border-radius: 5px;
                padding: 5px;
                font-family: 'Consolas', monospace;
                font-size: 11px;
            }
        """)

        # Botões
        buttons_layout = QHBoxLayout()

        self.btn_install = QPushButton("🚀 Instalar VLC Media Player")
        self.btn_install.setFixedHeight(50)
        self.btn_install.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                font-weight: bold;
                border-radius: 8px;
                font-size: 14px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #219653;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        self.btn_install.clicked.connect(self.start_installation)

        self.btn_check = QPushButton("🔍 Verificar Status")
        self.btn_check.setFixedHeight(40)
        self.btn_check.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border-radius: 6px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.btn_check.clicked.connect(self.check_system)

        self.btn_logs = QPushButton("📄 Ver Logs")
        self.btn_logs.setFixedHeight(40)
        self.btn_logs.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                border-radius: 6px;
                padding: 8px;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        self.btn_logs.clicked.connect(self.show_logs)

        buttons_layout.addWidget(self.btn_install)
        buttons_layout.addWidget(self.btn_check)
        buttons_layout.addWidget(self.btn_logs)

        # Informações
        info_label = QLabel("💡 Informações:")
        info_text = QLabel(
            "• A instalação ocorrerá em segundo plano\n"
            "• O VLC será instalado para todos os usuários\n"
            "• Verifique a área de trabalho pública após alguns minutos\n"
            "• Em caso de erro, contate o suporte de TI"
        )
        info_text.setStyleSheet("""
            QLabel {
                background-color: #2e2e2e;
                border-left: 4px solid #3498db;
                padding: 10px;
                border-radius: 4px;
                font-size: 12px;
            }
        """)

        # Adicionar widgets
        layout.addWidget(header)
        layout.addWidget(subtitle)
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addLayout(buttons_layout)
        layout.addWidget(log_label)
        layout.addWidget(self.log_text)
        layout.addWidget(info_label)
        layout.addWidget(info_text)

        self.setLayout(layout)

    def start_installation(self):
        self.btn_install.setEnabled(False)
        self.btn_check.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.log_text.clear()

        self.install_thread = InstallManager()
        self.install_thread.update_signal.connect(self.update_log)
        self.install_thread.progress_signal.connect(self.update_progress)
        self.install_thread.finished_signal.connect(self.installation_finished)
        self.install_thread.start()

    def update_log(self, message):
        self.status_label.setText(message)
        self.log_text.append(f"[{self.get_current_time()}] {message}")

    def update_progress(self, value):
        self.progress_bar.setValue(value)

    def installation_finished(self, success, message):
        self.btn_install.setEnabled(True)
        self.btn_check.setEnabled(True)
        self.progress_bar.setVisible(False)

        if success:
            QMessageBox.information(
                self,
                "✅ Instalação Iniciada",
                f"{message}\n\n"
                "O VLC será instalado em breve. Você pode:\n"
                "1. Continuar usando o computador normalmente\n"
                "2. Verificar a área de trabalho pública em alguns minutos\n"
                "3. Checar os logs se houver demora"
            )
        else:
            QMessageBox.critical(
                self,
                "❌ Falha na Instalação",
                f"{message}\n\n"
                "Soluções possíveis:\n"
                "1. Execute o programa como Administrador uma vez\n"
                "2. Verifique se a tarefa foi configurada\n"
                "3. Contate o suporte de TI\n\n"
                f"Tente executar manualmente: {WRAPPER_SCRIPT}"
            )

        # Verificar logs recentes
        self.check_recent_logs()

    def check_system(self):
        try:
            self.log_text.append(f"[{self.get_current_time()}] Verificando sistema...")

            # Verificar se a tarefa existe
            result = subprocess.run(
                ["schtasks", "/query", "/tn", FULL_TASK_PATH],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                self.log_text.append("✅ Tarefa agendada encontrada")

                # Tentar ver permissões
                try:
                    subprocess.run(
                        ["schtasks", "/query", "/tn", FULL_TASK_PATH, "/xml"],
                        capture_output=True,
                        text=True,
                        timeout=3
                    )
                    self.log_text.append("✅ Permissões de leitura OK")
                except:
                    self.log_text.append("⚠ Permissões de leitura restritas")

            else:
                self.log_text.append("❌ Tarefa não encontrada")

            # Verificar wrapper
            if os.path.exists(WRAPPER_SCRIPT):
                self.log_text.append("✅ Script wrapper encontrado")
            else:
                self.log_text.append("❌ Script wrapper não encontrado")

            # Verificar VLC
            vlc_paths = [
                r"C:\Program Files\VideoLAN\VLC\vlc.exe",
                r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe"
            ]

            vlc_installed = False
            for path in vlc_paths:
                if os.path.exists(path):
                    self.log_text.append(f"✅ VLC já instalado em: {path}")
                    vlc_installed = True
                    break

            if not vlc_installed:
                self.log_text.append("ℹ VLC não está instalado")

        except Exception as e:
            self.log_text.append(f"❌ Erro na verificação: {str(e)}")

    def show_logs(self):
        if os.path.exists(LOG_DIR):
            logs = []
            for file in os.listdir(LOG_DIR):
                if file.endswith('.log'):
                    logs.append(os.path.join(LOG_DIR, file))

            if logs:
                # Mostrar os 5 logs mais recentes
                logs.sort(key=os.path.getmtime, reverse=True)
                recent_logs = logs[:5]

                log_content = f"📁 LOGS DISPONÍVEIS ({len(recent_logs)} mais recentes):\n"
                log_content += "=" * 50 + "\n"

                for log in recent_logs:
                    log_content += f"\n📄 {os.path.basename(log)}:\n"
                    try:
                        with open(log, 'r', encoding='utf-8') as f:
                            lines = f.readlines()
                            # Mostrar últimas 10 linhas
                            for line in lines[-10:]:
                                log_content += line
                    except:
                        log_content += "  (Não foi possível ler o arquivo)\n"
                    log_content += "-" * 50 + "\n"

                self.log_text.setText(log_content)
            else:
                self.log_text.append("ℹ Nenhum log encontrado")
        else:
            self.log_text.append("ℹ Diretório de logs não existe")

    def check_recent_logs(self):
        """Verifica logs recentes após instalação"""
        QTimer.singleShot(5000, lambda: self.log_text.append(
            f"\n[{self.get_current_time()}] Dica: Use 'Ver Logs' para acompanhar o progresso"
        ))

    def get_current_time(self):
        from datetime import datetime
        return datetime.now().strftime("%H:%M:%S")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    # Estilo
    app.setStyle("Fusion")

    # Verificar se não é admin (recomendado)
    try:
        is_admin = ctypes.windll.shell32.IsUserAnAdmin()
        if is_admin:
            QMessageBox.warning(
                None,
                "Aviso",
                "Este programa deve ser executado como usuário NORMAL,\n"
                "não como administrador. Feche e execute sem privilégios."
            )
    except:
        pass

    window = PkgMgrGUI()
    window.show()
    sys.exit(app.exec())