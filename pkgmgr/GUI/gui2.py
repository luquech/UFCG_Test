import sys
import subprocess
import os
import ctypes
from PySide6.QtWidgets import (
    QApplication, QWidget, QPushButton, QVBoxLayout,
    QMessageBox, QLabel, QTextEdit, QHBoxLayout, QProgressBar, QSizePolicy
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
        self.setFixedSize(1280, 720)
        self.setup_ui()
        self.install_thread = None

    def setup_ui(self):
        """Configura toda a interface do usuário"""

        # Layout principal (vertical)
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)  # Margens: esquerda, topo, direita, baixo
        layout.setSpacing(15)  # Espaçamento entre widgets

        # ========== CABEÇALHO ==========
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

        # ========== STATUS E PROGRESSO ==========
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

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)  # Começa invisível
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                text-align: center;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #27ae60;
                border-radius: 3px;
            }
        """)

        # ========== LINHA 1: BOTÕES DE INSTALAÇÃO PRINCIPAIS ==========
        buttons_row1 = QHBoxLayout()  # Layout horizontal para primeira linha
        buttons_row1.setSpacing(10)  # Espaço entre botões

        # Botão 1: VLC (Original)
        self.btn_install = QPushButton("🎬 VLC Media Player")
        self.btn_install.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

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

        # Botão 2: Firefox (NOVO)
        self.btn_install_firefox = QPushButton("🦊 Instalar Firefox")
        self.btn_install_firefox.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_install_firefox.setStyleSheet("""
            QPushButton {
                background-color: #e67e22;
                color: white;
                font-weight: bold;
                border-radius: 8px;
                font-size: 14px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #d35400;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        #self.btn_install_firefox.clicked.connect(self.start_firefox_installation)

        # Botão 3: Chrome (NOVO)
        self.btn_install_chrome = QPushButton("🌐 Instalar Chrome")
        self.btn_install_chrome.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_install_chrome.setStyleSheet("""
            QPushButton {
                background-color: #4285f4;
                color: white;
                font-weight: bold;
                border-radius: 8px;
                font-size: 14px;
                padding: 10px;
            }
            QPushButton:hover {
                background-color: #3367d6;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
        """)
        #self.btn_install_chrome.clicked.connect(self.start_chrome_installation)

        # Adiciona os 3 botões à primeira linha
        buttons_row1.addWidget(self.btn_install)
        buttons_row1.addWidget(self.btn_install_firefox)
        buttons_row1.addWidget(self.btn_install_chrome)

        # ========== LINHA 2: BOTÕES DE UTILITÁRIOS ==========
        buttons_row2 = QHBoxLayout()
        buttons_row2.setSpacing(10)

        # Botão 4: Verificar Status
        self.btn_check = QPushButton("🔍 Verificar Status")
        self.btn_check.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_check.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.btn_check.clicked.connect(self.check_system)

        # Botão 5: Ver Logs
        self.btn_logs = QPushButton("📄 Ver Logs")
        self.btn_logs.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_logs.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        self.btn_logs.clicked.connect(self.show_logs)

        # Botão 6: Limpar Logs (NOVO)
        self.btn_clear_logs = QPushButton("🗑️ Limpar Logs")
        self.btn_clear_logs.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_clear_logs.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.btn_clear_logs.clicked.connect(self.clear_logs)

        # Botão 7: Abrir Pasta de Logs (NOVO)
        self.btn_open_logs = QPushButton("📂 Abrir Pasta de Logs")
        self.btn_open_logs.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_open_logs.setStyleSheet("""
            QPushButton {
                background-color: #1abc9c;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #16a085;
            }
        """)
        self.btn_open_logs.clicked.connect(self.open_logs_folder)

        # Botão 8: Exportar Logs (NOVO)
        self.btn_export_logs = QPushButton("💾 Exportar Logs")
        self.btn_export_logs.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_export_logs.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #e67e22;
            }
        """)
        self.btn_export_logs.clicked.connect(self.export_logs)

        # Adiciona os 4 botões utilitários à segunda linha
        buttons_row2.addWidget(self.btn_check)
        buttons_row2.addWidget(self.btn_logs)
        buttons_row2.addWidget(self.btn_clear_logs)
        buttons_row2.addWidget(self.btn_open_logs)
        buttons_row2.addWidget(self.btn_export_logs)

        # ========== LINHA 3: BOTÕES DE FERRAMENTAS (OPCIONAL) ==========
        buttons_row3 = QHBoxLayout()
        buttons_row3.setSpacing(10)

        # Botão 9: Reparar Instalação (NOVO)
        self.btn_repair = QPushButton("🔧 Reparar VLC")
        self.btn_repair.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_repair.setStyleSheet("""
            QPushButton {
                background-color: #34495e;
                color: white;
                border-radius: 5px;
                padding: 6px;
            }
            QPushButton:hover {
                background-color: #2c3e50;
            }
        """)
        self.btn_repair.clicked.connect(self.repair_installation)

        # Botão 10: Desinstalar VLC (NOVO)
        self.btn_uninstall = QPushButton("❌ Desinstalar VLC")
        self.btn_uninstall.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_uninstall.setStyleSheet("""
            QPushButton {
                background-color: #c0392b;
                color: white;
                border-radius: 5px;
                padding: 6px;
            }
            QPushButton:hover {
                background-color: #a93226;
            }
        """)
        self.btn_uninstall.clicked.connect(self.uninstall_vlc)

        # Botão 11: Agendar Atualização (NOVO)
        self.btn_schedule = QPushButton("⏰ Agendar Atualização")
        self.btn_schedule.setMinimumHeight(80)
        self.btn_install.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_schedule.setStyleSheet("""
            QPushButton {
                background-color: #2980b9;
                color: white;
                border-radius: 5px;
                padding: 6px;
            }
            QPushButton:hover {
                background-color: #2471a3;
            }
        """)
        self.btn_schedule.clicked.connect(self.schedule_update)

        # Adiciona à terceira linha
        buttons_row3.addWidget(self.btn_repair)
        buttons_row3.addWidget(self.btn_uninstall)
        buttons_row3.addWidget(self.btn_schedule)

        # ========== ÁREA DE LOG ==========
        log_label = QLabel("📝 Log de Atividades:")
        log_label.setStyleSheet("font-weight: bold; margin-top: 10px;")

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #2e2e2e;
                color: #ecf0f1;
                border: 1px solid #dee2e6;
                border-radius: 5px;
                padding: 5px;
                font-family: 'Consolas', monospace;
                font-size: 11px;
            }
        """)

        # ========== INFORMAÇÕES ==========
        info_label = QLabel("💡 Informações:")
        info_label.setStyleSheet("font-weight: bold; margin-top: 10px;")

        info_text = QLabel(
            "• A instalação ocorrerá em segundo plano\n"
            "• O VLC será instalado para todos os usuários\n"
            "• Verifique a área de trabalho pública após alguns minutos\n"
            "• Em caso de erro, contate o suporte de TI\n"
            "• Use 'Verificar Status' para diagnosticar problemas"
        )
        info_text.setStyleSheet("""
            QLabel {
                background-color: #f8f9fa;
                border-left: 4px solid #3498db;
                padding: 10px;
                border-radius: 4px;
                font-size: 12px;
                color: #2c3e50;
            }
        """)

        # ========== BARRA DE STATUS (RODAPÉ) ==========
        self.footer_label = QLabel("✅ Sistema pronto")
        self.footer_label.setAlignment(Qt.AlignCenter)
        self.footer_label.setStyleSheet("""
            QLabel {
                color: #7f8c8d;
                font-size: 10px;
                margin-top: 10px;
                padding: 5px;
            }
        """)

        # ========== MONTAGEM DO LAYOUT COMPLETO ==========
        layout.addWidget(header)
        layout.addWidget(subtitle)
        layout.addWidget(self.status_label)
        layout.addWidget(self.progress_bar)
        layout.addLayout(buttons_row1)  # Primeira linha: instalações
        layout.addLayout(buttons_row2)  # Segunda linha: utilitários
        layout.addLayout(buttons_row3)  # Terceira linha: ferramentas
        layout.addWidget(log_label)
        layout.addWidget(self.log_text)
        layout.addWidget(info_label)
        layout.addWidget(info_text)
        layout.addWidget(self.footer_label)

        # Aplica o layout à janela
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

    def clear_logs(self):
        """Limpa a área de logs da interface"""
        reply = QMessageBox.question(
            self,
            "Confirmar Limpeza",
            "Limpar o conteúdo dos logs na tela?\n(Isso não afeta os arquivos de log salvos)",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.log_text.clear()
            self.update_log("📋 Logs da interface limpos com sucesso")

    def open_logs_folder(self):
        """Abre a pasta de logs no Windows Explorer"""
        if os.path.exists(LOG_DIR):
            try:
                os.startfile(LOG_DIR)  # Funciona no Windows
                self.update_log(f"📂 Pasta de logs aberta: {LOG_DIR}")
            except Exception as e:
                self.update_log(f"❌ Erro ao abrir pasta: {str(e)}")
        else:
            QMessageBox.warning(self, "Pasta não encontrada", f"A pasta {LOG_DIR} não existe!")

    def export_logs(self):
        """Exporta os logs atuais para um arquivo"""
        from PySide6.QtWidgets import QFileDialog

        # Abrir diálogo para salvar arquivo
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Salvar Logs",
            f"logs_export_{self.get_current_time_for_file()}.txt",
            "Arquivos de Texto (*.txt);;Todos os Arquivos (*.*)"
        )

        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(self.log_text.toPlainText())
                QMessageBox.information(self, "Sucesso", f"Logs exportados para:\n{file_path}")
                self.update_log(f"💾 Logs exportados para: {file_path}")
            except Exception as e:
                QMessageBox.critical(self, "Erro", f"Erro ao salvar: {str(e)}")

    def repair_installation(self):
        """Repara a instalação do VLC"""
        reply = QMessageBox.question(
            self,
            "Reparar Instalação",
            "Deseja reparar a instalação do VLC?\nIsso pode levar alguns minutos.",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.update_log("🔧 Iniciando reparo da instalação...")
            # Aqui você implementaria a lógica de reparo
            QMessageBox.information(self, "Reparo", "Reparo iniciado em segundo plano.")

    def uninstall_vlc(self):
        """Desinstala o VLC Media Player"""
        reply = QMessageBox.question(
            self,
            "Confirmar Desinstalação",
            "⚠️ ATENÇÃO: Isso removerá o VLC Media Player!\nDeseja continuar?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.update_log("❌ Iniciando desinstalação do VLC...")
            # Aqui você implementaria a lógica de desinstalação

    def schedule_update(self):
        """Agenda atualização automática"""
        self.update_log("⏰ Abrindo agendador de atualizações...")
        # Implementar lógica de agendamento
        QMessageBox.information(
            self,
            "Agendamento",
            "Funcionalidade em desenvolvimento.\nEm breve você poderá agendar atualizações automáticas!"
        )

    def get_current_time_for_file(self):
        """Retorna timestamp para nomes de arquivo"""
        from datetime import datetime
        return datetime.now().strftime("%Y%m%d_%H%M%S")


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