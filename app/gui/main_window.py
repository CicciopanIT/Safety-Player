import os
from PySide6.QtWidgets import QMenu
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFileDialog,
    QSlider,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QDialog,
    QDoubleSpinBox,
    QComboBox,
    QApplication,
    QStyleOptionSlider,
    QLineEdit,
    QStyle,
    QTextBrowser,
    QDialogButtonBox
)

from PySide6.QtCore import Qt, QTimer, Signal, QObject, QEvent
from PySide6.QtGui import QPainter
from app.marker_manager import MarkerManager
from app.safety_engine import SafetyEngine

class MarkerSlider(QSlider):

    marker_clicked = Signal(str)
    seek_started = Signal()
    seek_finished = Signal()

    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)       

        self.markers = []
        self.duration = None
        self.selected_marker_id = None
        self.manual_seeking = False
        self.pending_marker_start = None

    def set_duration(self, duration):
        self.duration = duration
        self.update()

    def set_markers(self, markers):
        self.markers = markers
        self.update()

    def set_pending_marker_start(self, position):
        self.pending_marker_start = position
        self.update()

    def time_to_x(self, time_value):
        groove_left = 0
        groove_right = self.width() - 1

        style = self.style()
        option = QStyleOptionSlider()
        self.initStyleOption(option)

        groove = style.subControlRect(
            QStyle.ComplexControl.CC_Slider,
            option,
            QStyle.SubControl.SC_SliderGroove,
            self
        )

        handle = style.subControlRect(
            QStyle.ComplexControl.CC_Slider,
            option,
            QStyle.SubControl.SC_SliderHandle,
            self
        )

        groove_left = groove.x() + handle.width() // 2
        groove_right = groove.right() - handle.width() // 2

        if self.duration is None or self.duration <= 0:
            return groove_left

        ratio = max(0.0, min(1.0, time_value / self.duration))

        return int(groove_left + ratio * (groove_right - groove_left))

    def mousePressEvent(self, event):

        if event.button() == Qt.LeftButton:

            self.manual_seeking = True
            self.seek_started.emit()

            if self.duration is not None and self.duration > 0:

                # Posizione del click sulla timeline
                x_clicked = event.position().x()

                start_x = self.time_to_x(0)
                end_x = self.time_to_x(self.duration)

                if end_x > start_x:
                    ratio = (x_clicked - start_x) / (end_x - start_x)
                    clicked_time = ratio * self.duration
                else:
                    clicked_time = 0

                # Cerca se il click è dentro un marker
                for marker in self.markers:

                    start = marker.get("start")
                    end = marker.get("end")

                    if start is None or end is None:
                        continue

                    if start <= clicked_time < end:

                        print(
                            f"Marker cliccato: "
                            f"{marker['id']}"
                        )

                        self.marker_clicked.emit(
                            marker["id"]
                        )

                        break

        # Comportamento normale della QSlider
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):

        if event.button() == Qt.LeftButton:

            self.manual_seeking = False
            self.seek_finished.emit()

        super().mouseReleaseEvent(event)
    
    def paintEvent(self, event):

        super().paintEvent(event)

        if self.duration is None or self.duration <= 0:
            return

        if not self.markers and self.pending_marker_start is None:
            return

        painter = QPainter(self)

        painter.setOpacity(0.8)

        groove_height = 6
        groove_y = (self.height() - groove_height) // 2

        for marker in self.markers:

            start = marker.get("start")
            end = marker.get("end")

            if start is None or end is None:
                continue

            start_ratio = max(
                0.0,
                min(1.0, start / self.duration)
            )

            end_ratio = max(
                0.0,
                min(1.0, end / self.duration)
            )

            x_start = self.time_to_x(start)
            x_end = self.time_to_x(end)

            width = max(2, x_end - x_start)

            if marker.get("id") == self.selected_marker_id:

                # Marker selezionato: più alto
                selected_height = 10
                selected_y = (self.height() - selected_height) // 2

                painter.fillRect(
                    x_start,
                    selected_y,
                    width,
                    selected_height,
                    Qt.red
                )

            else:

                # Marker normale
                painter.fillRect(
                    x_start,
                    groove_y,
                    width,
                    groove_height,
                    Qt.red
                )

        # =====================================================
        # Indicatore blu dell'inizio marker provvisorio
        # =====================================================

        if self.pending_marker_start is not None:

            x_start = self.time_to_x(
                self.pending_marker_start
            )

            indicator_height = 14
            indicator_width = 3

            indicator_y = (
                self.height() - indicator_height
            ) // 2

            painter.setOpacity(1.0)

            painter.fillRect(
                x_start - indicator_width // 2,
                indicator_y,
                indicator_width,
                indicator_height,
                Qt.blue
            )

        painter.end()

class VideoWidget(QWidget):

    double_clicked = Signal()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.double_clicked.emit()

        super().mouseDoubleClickEvent(event)



class KeyboardFilter(QObject):

    def eventFilter(self, obj, event):

        if (
            event.type() != QEvent.Type.KeyPress
            or event.isAutoRepeat()
        ):
            return False

        window = self.parent()

        if window is None:
            return False

        key = event.key()

        # Se il focus è su un campo di testo, non intercettare i tasti
        if obj is not window.video_widget and obj.inherits("QLineEdit"):
            return False

        # Barra spaziatrice: Play / Pausa
        if key == Qt.Key_Space:
            window.toggle_play()
            return True

        # Freccia destra: fotogramma successivo
        if key == Qt.Key_Right:
            window.next_frame()
            return True

        # Freccia sinistra: fotogramma precedente
        if key == Qt.Key_Left:
            window.previous_frame()
            return True

        # J: arretra di 5 secondi
        if key == Qt.Key_J:
            if window.player is not None:
                position = window.player.time_pos
                if position is not None:
                    window.player.time_pos = max(0, position - 5)
            return True

        # L: avanza di 5 secondi
        if key == Qt.Key_L:
            if window.player is not None:
                position = window.player.time_pos
                duration = window.player.duration
                if position is not None:
                    target = position + 5
                    if duration is not None:
                        target = min(target, duration)
                    window.player.time_pos = target
            return True

        # I: imposta l'inizio del marker
        if key == Qt.Key_I:
            window.set_marker_start()
            return True

        # O: imposta la fine del marker
        if key == Qt.Key_O:
            window.set_marker_end()
            return True

        # D: annulla l'inizio del marker in corso
        if key == Qt.Key_D:
            if window.marker_start is not None:
                window.marker_start = None
                window.position_slider.set_pending_marker_start(None)
                print("Creazione marker annullata.")
            return True

        # Canc: elimina il marker selezionato
        if key == Qt.Key_Delete:
            window.delete_selected_marker()
            return True

        # Freccia su: marker precedente
        if key == Qt.Key_Up:
            if window.marker_list.count() > 0:
                row = window.marker_list.currentRow()
                if row > 0:
                    window.marker_list.setCurrentRow(row - 1)
            return True

        # Freccia giù: marker successivo
        if key == Qt.Key_Down:
            if window.marker_list.count() > 0:
                row = window.marker_list.currentRow()
                if row < 0:
                    window.marker_list.setCurrentRow(0)
                elif row < window.marker_list.count() - 1:
                    window.marker_list.setCurrentRow(row + 1)
            return True

        # M: modifica il marker selezionato
        if key == Qt.Key_M:
            window.edit_selected_marker()
            return True

        return False



class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.keyboard_filter = KeyboardFilter(self)
        QApplication.instance().installEventFilter(self.keyboard_filter)

        self.setWindowTitle("Safety Player")
        self.resize(1200, 700)

        # =====================================================
        # Menu Riproduzione DVD
        # =====================================================

        dvd_menu = self.menuBar().addMenu("Riproduzione DVD")

        self.drives_menu = dvd_menu.addMenu("Unità DVD")
        self.audio_menu = dvd_menu.addMenu("Audio")
        self.subtitles_menu = dvd_menu.addMenu("Sottotitoli")

        # =====================================================
        # Menu Marker
        # =====================================================

        marker_menu = self.menuBar().addMenu("Marker")

        save_markers_action = QAction("Salva marker con nome...", self)
        save_markers_action.triggered.connect(self.save_markers_as)
        marker_menu.addAction(save_markers_action)

        load_markers_action = QAction("Carica marker...", self)
        load_markers_action.triggered.connect(self.load_markers)
        marker_menu.addAction(load_markers_action)

        # =====================================================
        # Menu Strumenti
        # =====================================================

        self.tools_menu = self.menuBar().addMenu("Strumenti")

        # =====================================================
        # Strumenti - Apertura contenuti
        # =====================================================

        open_video_action = QAction("Apri video...", self)
        open_video_action.triggered.connect(self.open_video)
        self.tools_menu.addAction(open_video_action)

        open_dvd_action = QAction("Apri DVD", self)
        open_dvd_action.triggered.connect(self.open_dvd)
        self.tools_menu.addAction(open_dvd_action)

        # =====================================================
        # Menu Guida
        # =====================================================

        self.help_menu = self.menuBar().addMenu("?")

        help_action = QAction("Guida completa", self)
        help_action.triggered.connect(self.show_help)
        self.help_menu.addAction(help_action)

        self.help_menu.addSeparator()

        about_action = QAction("Informazioni su Safety Player", self)
        about_action.triggered.connect(self.show_about)
        self.help_menu.addAction(about_action)

        self.tools_menu.addSeparator()

        # =====================================================
        # Strumenti - Riproduzione
        # =====================================================

        play_action = QAction("Riproduci / Pausa", self)
        play_action.setText("Riproduci / Pausa\tSpazio")
        play_action.triggered.connect(self.toggle_play)
        self.tools_menu.addAction(play_action)

        stop_action = QAction("Stop", self)
        stop_action.triggered.connect(self.stop_video)
        self.tools_menu.addAction(stop_action)

        self.tools_menu.addSeparator()

        back_action = QAction("Indietro di 10 secondi", self)
        back_action.triggered.connect(self.go_back)
        self.tools_menu.addAction(back_action)

        forward_action = QAction("Avanti di 10 secondi", self)
        forward_action.triggered.connect(self.go_forward)
        self.tools_menu.addAction(forward_action)

        # =====================================================
        # Strumenti - Navigazione video
        # =====================================================

        self.tools_menu.addSeparator()

        previous_frame_action = QAction(
            "Fotogramma precedente\t←", self
        )
        previous_frame_action.triggered.connect(self.previous_frame)
        self.tools_menu.addAction(previous_frame_action)

        next_frame_action = QAction(
            "Fotogramma successivo\t→", self
        )
        next_frame_action.triggered.connect(self.next_frame)
        self.tools_menu.addAction(next_frame_action)

        back_5_action = QAction(
            "Indietro di 5 secondi\tJ", self
        )
        back_5_action.triggered.connect(
            lambda: self.player.command("seek", -5, "relative")
            if self.player is not None and self.player.path else None
        )
        self.tools_menu.addAction(back_5_action)

        forward_5_action = QAction(
            "Avanti di 5 secondi\tL", self
        )
        forward_5_action.triggered.connect(
            lambda: self.player.command("seek", 5, "relative")
            if self.player is not None and self.player.path else None
        )
        self.tools_menu.addAction(forward_5_action)

        # =====================================================
        # Strumenti - Gestione marker
        # =====================================================

        self.tools_menu.addSeparator()

        marker_start_action = QAction("Imposta inizio marker\tI", self)
        marker_start_action.triggered.connect(self.set_marker_start)
        self.tools_menu.addAction(marker_start_action)

        marker_end_action = QAction("Imposta fine marker\tO", self)
        marker_end_action.triggered.connect(self.set_marker_end)
        self.tools_menu.addAction(marker_end_action)

        cancel_marker_action = QAction("Annulla creazione marker\tD", self)
        cancel_marker_action.triggered.connect(self.cancel_marker_creation)
        self.tools_menu.addAction(cancel_marker_action)

        self.tools_menu.addSeparator()

        edit_marker_action = QAction("Modifica marker selezionato\tM", self)
        edit_marker_action.triggered.connect(self.edit_selected_marker)
        self.tools_menu.addAction(edit_marker_action)

        delete_marker_action = QAction("Elimina marker selezionato\tCanc", self)
        delete_marker_action.triggered.connect(self.delete_selected_marker)
        self.tools_menu.addAction(delete_marker_action)

        self.tools_menu.addSeparator()

        previous_marker_action = QAction("Marker precedente\t↑", self)
        previous_marker_action.triggered.connect(
            lambda: self.select_relative_marker(-1)
        )
        self.tools_menu.addAction(previous_marker_action)

        next_marker_action = QAction("Marker successivo\t↓", self)
        next_marker_action.triggered.connect(
            lambda: self.select_relative_marker(1)
        )
        self.tools_menu.addAction(next_marker_action)

        # =====================================================
        # Strumenti - Audio
        # =====================================================

        self.tools_menu.addSeparator()

        mute_action = QAction("Attiva / Disattiva audio", self)
        mute_action.triggered.connect(self.toggle_mute)
        self.tools_menu.addAction(mute_action)

        # =====================================================
        # Strumenti - Schermo intero
        # =====================================================

        self.tools_menu.addSeparator()

        fullscreen_action = QAction("Attiva / Disattiva schermo intero", self)
        fullscreen_action.triggered.connect(self.toggle_fullscreen)
        self.tools_menu.addAction(fullscreen_action)

        self.dvd_device = getattr(self, "dvd_device", None)
        self.dvd_drive_actions = []

        self.drives_menu.aboutToShow.connect(
            self.refresh_dvd_drives_menu
        )

        self.audio_menu.aboutToShow.connect(
            self.refresh_audio_menu
        )

        self.subtitles_menu.aboutToShow.connect(
            self.refresh_subtitles_menu
        )

        # =====================================================
        # Stato del player
        # =====================================================

        self.player = None
        self.is_playing = False
        self.is_muted = False
        self.current_duration = None
        self.current_video_path = None
        self.selected_marker_id = None
        self.safety_mute_active = False
        self.last_skipped_marker_id = None
        self.manual_seeking = False
        self.active_marker_file = None

        self.marker_manager = MarkerManager()
        self.safety_engine = SafetyEngine()
        self.marker_start = None

        # =====================================================
        # Widget principale
        # =====================================================

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        # =====================================================
        # Area video
        # =====================================================

        self.video_widget = VideoWidget()
        main_layout.addWidget(self.video_widget, 1)

        self.video_widget.double_clicked.connect(self.toggle_fullscreen)

                # =====================================================
        # Pulsante Apri video
        # =====================================================

        self.open_button = QPushButton("Apri video")
        main_layout.addWidget(self.open_button)

        self.open_button.clicked.connect(self.open_video)

        # =====================================================
        # Pulsante Apri DVD
        # =====================================================

        self.open_dvd_button = QPushButton("Apri DVD")
        main_layout.addWidget(self.open_dvd_button)

        self.open_dvd_button.clicked.connect(self.open_dvd)

        # =====================================================
        # Barra di avanzamento
        # =====================================================

        time_layout = QHBoxLayout()

        self.current_time_label = QLabel("00:00:00")
        self.duration_label = QLabel("00:00:00")

        self.position_slider = MarkerSlider(Qt.Horizontal, self)

        self.position_slider.marker_clicked.connect(
            self.select_marker_by_id
        )

        self.position_slider.seek_started.connect(
            self.start_manual_seek
        )

        self.position_slider.seek_finished.connect(
            self.finish_manual_seek
        )

        self.position_slider.setRange(0, 1000)

        time_layout.addWidget(self.current_time_label)
        time_layout.addWidget(self.position_slider)
        time_layout.addWidget(self.duration_label)

        main_layout.addLayout(time_layout)

        self.position_slider.sliderMoved.connect(self.seek_video)

        # =====================================================
        # Controlli riproduzione
        # =====================================================

        controls_layout = QHBoxLayout()

        self.back_button = QPushButton("⏮  -10 s")
        self.play_button = QPushButton("▶  Play")
        self.stop_button = QPushButton("⏹  Stop")
        self.forward_button = QPushButton("+10 s  ⏭")
        self.previous_frame_button = QPushButton("⏮ Frame")
        self.next_frame_button = QPushButton("Frame ⏭")

        self.previous_frame_button.clicked.connect(
            self.previous_frame
        )

        self.next_frame_button.clicked.connect(
            self.next_frame
        )

        self.mute_button = QPushButton("🔊  Audio")

        # Volume
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        self.volume_slider.setFixedWidth(150)

        # Aggiunta dei controlli
        controls_layout.addWidget(self.back_button)
        controls_layout.addWidget(self.play_button)
        controls_layout.addWidget(self.stop_button)
        controls_layout.addWidget(self.forward_button)
        controls_layout.addWidget(self.mute_button)
        controls_layout.addWidget(self.volume_slider)
        controls_layout.addWidget(self.previous_frame_button)
        controls_layout.addWidget(self.next_frame_button)

        # =====================================================
        # Controlli marker
        # =====================================================

        marker_layout = QHBoxLayout()

        self.marker_start_button = QPushButton("📍 Inizio marker")
        self.marker_end_button = QPushButton("🏁 Fine marker")

        marker_layout.addWidget(self.marker_start_button)
        marker_layout.addWidget(self.marker_end_button)

        main_layout.addLayout(marker_layout)

        # Titolo e lista marker
        self.marker_file_label = QLabel("Marker in uso: automatico")

        self.marker_list = QListWidget(self)
        self.marker_list.setMaximumHeight(130)
        
        self.marker_list.currentItemChanged.connect(
            self.select_marker
        )

        self.marker_list.itemClicked.connect(
            self.on_marker_clicked
        )
       
        main_layout.addWidget(self.marker_file_label)
        main_layout.addWidget(self.marker_list)

        # Pulsanti gestione marker
        marker_management_layout = QHBoxLayout()

        self.edit_marker_button = QPushButton("✏️ Modifica")
        self.delete_marker_button = QPushButton("🗑️ Elimina")

        self.edit_marker_button.clicked.connect(
        self.edit_selected_marker
        )

        self.delete_marker_button.clicked.connect(
        self.delete_selected_marker
        )

        marker_management_layout.addWidget(
            self.edit_marker_button
        )

        marker_management_layout.addWidget(
            self.delete_marker_button
        )

        main_layout.addLayout(
            marker_management_layout
        )

        main_layout.addLayout(controls_layout)

        # =====================================================
        # Collegamento pulsanti
        # =====================================================

        self.play_button.clicked.connect(self.toggle_play)
        self.stop_button.clicked.connect(self.stop_video)
        self.back_button.clicked.connect(self.go_back)
        self.forward_button.clicked.connect(self.go_forward)
        self.mute_button.clicked.connect(self.toggle_mute)
        self.volume_slider.valueChanged.connect(self.change_volume)

        self.marker_start_button.clicked.connect(self.set_marker_start)
        self.marker_end_button.clicked.connect(self.set_marker_end)

        # =====================================================
        # Timer aggiornamento posizione
        # =====================================================

        self.timer = QTimer(self)
        self.timer.setInterval(100)
        self.timer.timeout.connect(self.update_position)
        self.timer.start() 
    # =====================================================
    # Annulla la creazione del marker
    # =====================================================

    def cancel_marker_creation(self):
        if self.marker_start is not None:
            self.marker_start = None
            self.position_slider.set_pending_marker_start(None)
            print("Creazione marker annullata.")

    # =====================================================
    # Seleziona marker precedente / successivo
    # =====================================================

    def select_relative_marker(self, direction):
        count = self.marker_list.count()

        if count == 0:
            return

        row = self.marker_list.currentRow()

        if direction < 0:
            if row > 0:
                self.marker_list.setCurrentRow(row - 1)
        else:
            if row < 0:
                self.marker_list.setCurrentRow(0)
            elif row < count - 1:
                self.marker_list.setCurrentRow(row + 1)

    # =====================================================
    # Informazioni sul programma
    # =====================================================

    def show_about(self):

        QMessageBox.about(
            self,
            "Informazioni su Safety Player",
            """
            <h2>Safety Player di Francesco Spagnolo</h2>

            <p><b>Versione:</b> 1.0 - Manuale</p>

            <p>
            Lettore multimediale per Windows con
            supporto alla riproduzione di video e DVD.
            </p>

            <p>
            Permette di creare marker temporali
            per saltare automaticamente determinate
            scene oppure disattivare temporaneamente
            l'audio.
            </p>

            <p><b>Tecnologie utilizzate:</b></p>
            <p>Python, PySide6, mpv</p>

            <p>
            La gestione dei marker funziona
            senza connessione Internet.
            </p>
            """
        )

    # =====================================================
    # Guida completa del programma
    # =====================================================

    def show_help(self):

        # Se la guida è già aperta, la porta in primo piano
        if hasattr(self, "help_dialog") and self.help_dialog is not None:

            if self.help_dialog.isVisible():
                self.help_dialog.showNormal()
                self.help_dialog.raise_()
                self.help_dialog.activateWindow()
                return

        # Crea una nuova finestra della guida
        dialog = QDialog(self)
        dialog.setWindowTitle("Guida - Safety Player")
        dialog.resize(850, 600)
        dialog.setModal(False)

        layout = QVBoxLayout(dialog)

        help_browser = QTextBrowser()
        help_browser.setOpenExternalLinks(False)

        help_browser.setHtml("""
        <html>
        <head>
        <style>
            body {
                font-family: Segoe UI, Arial;
                font-size: 14px;
                line-height: 1.6;
                padding: 15px;
            }

            h1 {
                color: #2874A6;
            }

            h2 {
                color: #2874A6;
                margin-top: 25px;
            }
        </style>
        </head>

        <body>

        <h1>Safety Player</h1>

        <p>
        Benvenuto nella guida ufficiale di Safety Player.
        </p>

        <p>
        Questo programma permette di riprodurre video e DVD
        utilizzando marker temporali per saltare determinate
        scene o disattivare temporaneamente l'audio.
        </p>

        <h2>Indice della guida</h2>

        <p><a href="#introduzione">1. Introduzione</a></p>

        <p><a href="#video">2. Riproduzione video</a></p>

        <p><a href="#dvd">3. Riproduzione DVD</a></p>

        <p><a href="#marker">4. Gestione dei marker</a></p>

        <p><a href="#filtri">5. Filtri di sicurezza</a></p>

        <p><a href="#salvataggio">6. Salvataggio e caricamento marker</a></p>

        <p><a href="#scorciatoie">7. Scorciatoie da tastiera</a></p>

        <p><a href="#problemi">8. Risoluzione dei problemi</a></p>

        <hr>

        <h2 id="introduzione">1. Introduzione</h2>

        <p>
        Safety Player è un lettore multimediale che consente
        di riprodurre file video e DVD e di gestire intervalli
        temporali chiamati <b>marker</b>.
        </p>

        <p>
        I marker permettono di saltare automaticamente determinate
        scene oppure disattivare temporaneamente l'audio.
        </p>

        <p>
        La versione attuale utilizza marker creati e gestiti
        manualmente. Non esegue un'analisi automatica dei filmati
        tramite intelligenza artificiale.
        </p>

        <h2 id="video">2. Riproduzione video</h2>

        <h3>Aprire un video</h3>

        <p>
        Per aprire un filmato:
        </p>

        <ol>
        <li>Cliccare sul pulsante <b>Apri video</b>.</li>
        <li>Selezionare il file desiderato.</li>
        <li>Confermare l'apertura.</li>
        </ol>

        <p>
        Il video viene avviato automaticamente.
        </p>

        <h3>Controlli di riproduzione</h3>

        <table border="1" cellpadding="7" cellspacing="0" width="100%">
        <tr>
        <th>Comando</th>
        <th>Funzione</th>
        </tr>
        <tr>
        <td>Play / Pausa</td>
        <td>Avvia o sospende la riproduzione.</td>
        </tr>
        <tr>
        <td>Stop</td>
        <td>Riporta il video all'inizio e lo mette in pausa.</td>
        </tr>
        <tr>
        <td>Indietro 10 s</td>
        <td>Arretra di dieci secondi.</td>
        </tr>
        <tr>
        <td>Avanti 10 s</td>
        <td>Avanza di dieci secondi.</td>
        </tr>
        <tr>
        <td>Frame precedente</td>
        <td>Visualizza il fotogramma precedente.</td>
        </tr>
        <tr>
        <td>Frame successivo</td>
        <td>Visualizza il fotogramma successivo.</td>
        </tr>
        </table>

        <h3>Barra di avanzamento</h3>

        <p>
        La barra di avanzamento mostra la posizione corrente
        e la durata complessiva del video.
        </p>

        <p>
        È possibile spostarsi in un punto del filmato
        utilizzando il cursore.
        </p>

        <p>
        Gli intervalli contrassegnati dai marker vengono
        evidenziati in rosso. Durante la creazione di un marker,
        l'inizio provvisorio viene indicato in blu.
        </p>

        <h3>Audio e volume</h3>

        <p>
        Il cursore del volume permette di regolare
        l'intensità dell'audio da 0 a 100.
        </p>

        <p>
        Il pulsante <b>Audio / Muto</b> permette
        di disattivare e riattivare l'audio manualmente.
        </p>

        <h3>Schermo intero</h3>

        <p>
        Per attivare lo schermo intero, fare doppio clic
        sull'area video oppure utilizzare il comando
        presente nel menu <b>Strumenti</b>.
        </p>

        <p>
        In questa modalità i controlli e la barra dei menu
        vengono nascosti per lasciare spazio al filmato.
        </p>

        <p>
        Premere <b>ESC</b> per tornare alla visualizzazione normale.
        </p>

        <hr>

        <h2 id="dvd">3. Riproduzione DVD</h2>

        <p>
        Safety Player permette di riprodurre DVD video
        utilizzando un'unità ottica collegata al computer.
        </p>

        <h3>Aprire un DVD</h3>

        <ol>
        <li>Inserire il DVD nell'unità ottica.</li>
        <li>Attendere che Windows riconosca il disco.</li>
        <li>
        Dal menu <b>Riproduzione DVD → Unità DVD</b>,
        verificare che sia selezionata l'unità corretta.
        </li>
        <li>
        Cliccare sul pulsante <b>Apri DVD</b>
        oppure utilizzare <b>Strumenti → Apri DVD</b>.
        </li>
        </ol>

        <p>
        Il programma avvia la riproduzione del DVD
        utilizzando l'unità selezionata.
        </p>

        <h3>Selezione dell'unità DVD</h3>

        <p>
        Il menu <b>Riproduzione DVD → Unità DVD</b>
        mostra le unità ottiche rilevate da Windows.
        </p>

        <p>
        Se il computer dispone di più unità ottiche,
        è possibile scegliere quella da utilizzare.
        </p>

        <h3>Selezione della lingua audio</h3>

        <p>
        Durante la riproduzione, aprire il menu
        <b>Riproduzione DVD → Audio</b>.
        </p>

        <p>
        Vengono mostrate le tracce audio disponibili,
        con la lingua e, quando presenti, altre
        informazioni sulla traccia.
        </p>

        <p>
        Selezionare la lingua desiderata.
        La disponibilità delle lingue dipende dal DVD.
        </p>

        <h3>Gestione dei sottotitoli</h3>

        <p>
        Aprire il menu
        <b>Riproduzione DVD → Sottotitoli</b>.
        </p>

        <p>
        È possibile selezionare una delle tracce
        disponibili oppure scegliere
        <b>Disattivati</b>.
        </p>

        <h3>Marker associati ai DVD</h3>

        <p>
        Safety Player identifica il DVD utilizzando
        il nome del volume rilevato da Windows.
        </p>

        <p>
        I marker vengono salvati automaticamente
        nella cartella Documenti dell'utente,
        all'interno della directory:
        </p>

        <pre>
        Documents/Safety_Player_Markers/
        </pre>

        <p>
        Per ogni DVD viene creata una sottocartella
        identificata dal nome del disco.
        </p>

        <p>
        Quando lo stesso DVD viene aperto nuovamente,
        il programma cerca il relativo file
        <b>.safety.json</b> e, se presente,
        carica automaticamente i marker salvati.
        </p>

        <p>
        <b>Nota:</b> i marker sono memorizzati
        sul computer, non sul DVD.
        Se il disco viene riprodotto su un altro PC,
        i marker non saranno disponibili finché
        non verranno trasferiti anche i relativi file.
        </p>

        <p>
        Se Windows non riesce a rilevare il nome
        del volume DVD, il caricamento e il salvataggio
        automatico dei marker associati al disco
        potrebbero non essere disponibili.
        </p>

        <hr>

        <h2 id="marker">4. Gestione dei marker</h2>

        <p>
        I marker sono intervalli temporali che identificano
        una parte del video o dell'audio.
        </p>

        <p>
        Ogni marker contiene un tempo di inizio,
        un tempo di fine, un tipo e una categoria.
        In base a queste informazioni, Safety Player
        decide quale azione eseguire durante la riproduzione.
        </p>

        <h3>Creare un marker</h3>

        <ol>
        <li>Aprire un video oppure un DVD.</li>
        <li>Individuare l'inizio della scena da saltare.</li>
        <li>
        Premere <b>I</b> oppure cliccare
        su <b>Inizio marker</b>.
        </li>
        <li>
        Sulla barra di avanzamento comparirà
        un indicatore blu.
        </li>
        <li>Individuare la fine della scena.</li>
        <li>
        Premere <b>O</b> oppure cliccare
        su <b>Fine marker</b>.
        </li>
        </ol>

        <p>
        Il marker viene creato e visualizzato
        sulla barra di avanzamento.
        Viene inoltre aggiunto alla lista dei marker.
        </p>

        <p>
        I nuovi marker creati con questa procedura
        sono di tipo <b>VIDEO</b> e categoria
        <b>simple_cut</b>, quindi provocano
        il salto automatico dell'intervallo.
        </p>

        <p>
        Il programma salva automaticamente il marker
        nel file associato al video o al DVD.
        </p>

        <h3>Regolazione precisa dei fotogrammi</h3>

        <p>
        Per individuare con maggiore precisione
        l'inizio e la fine di una scena, è possibile
        utilizzare i comandi:
        </p>

        <ul>
        <li><b>Freccia sinistra:</b> fotogramma precedente.</li>
        <li><b>Freccia destra:</b> fotogramma successivo.</li>
        <li><b>J:</b> arretra di 5 secondi.</li>
        <li><b>L:</b> avanza di 5 secondi.</li>
        </ul>

        <p>
        Quando viene utilizzato un comando
        di avanzamento per fotogrammi,
        la riproduzione viene messa in pausa.
        </p>

        <h3>Annullare la creazione di un marker</h3>

        <p>
        Se è stato impostato il punto iniziale
        ma non si desidera completare il marker,
        premere <b>D</b> oppure utilizzare
        <b>Strumenti → Annulla creazione marker</b>.
        </p>

        <p>
        L'indicatore blu scomparirà e la creazione
        del marker verrà annullata.
        </p>

        <h3>Selezionare un marker</h3>

        <p>
        I marker disponibili sono mostrati
        nella lista sotto la barra di avanzamento.
        </p>

        <p>
        Cliccando su un marker, il programma
        posiziona il video all'inizio dell'intervallo
        e mette in pausa la riproduzione.
        </p>

        <p>
        È possibile selezionare i marker anche
        utilizzando le frecce <b>Su</b> e <b>Giù</b>.
        </p>

        <p>
        Il marker selezionato viene evidenziato
        sulla barra di avanzamento.
        </p>

        <h3>Modificare un marker</h3>

        <ol>
        <li>Selezionare il marker desiderato.</li>
        <li>
        Premere <b>M</b>, cliccare sul pulsante
        <b>Modifica</b> oppure utilizzare
        il relativo comando nel menu Strumenti.
        </li>
        <li>
        Nella finestra di modifica è possibile
        cambiare il tipo, la categoria e
        i tempi di inizio e fine.
        </li>
        <li>
        Confermare premendo <b>Salva</b>.
        </li>
        </ol>

        <p>
        I tempi possono essere inseriti
        nel formato:
        </p>

        <pre>HH:MM:SS.mmm</pre>

        <p>
        Ad esempio:
        </p>

        <pre>00:12:35.500</pre>

        <p>
        Questo valore corrisponde a 12 minuti,
        35 secondi e 500 millisecondi.
        </p>

        <p>
        È possibile utilizzare il pulsante
        <b>Usa posizione attuale</b>
        per impostare un tempo direttamente
        dalla posizione corrente del video.
        </p>

        <h3>Eliminare un marker</h3>

        <ol>
        <li>Selezionare il marker da eliminare.</li>
        <li>
        Premere <b>Canc</b>, cliccare su
        <b>Elimina</b> oppure utilizzare
        il comando presente nel menu Strumenti.
        </li>
        <li>Confermare l'eliminazione.</li>
        </ol>

        <p>
        Il marker viene rimosso dalla lista
        e dalla barra di avanzamento.
        La modifica viene salvata automaticamente.
        </p>

        <h3>Colori dei marker</h3>

        <ul>
        <li>
        <b>Rosso:</b> intervalli dei marker
        presenti nel video.
        </li>
        <li>
        <b>Blu:</b> punto iniziale provvisorio
        durante la creazione di un marker.
        </li>
        </ul>

        <p>
        Quando un marker viene selezionato,
        la sua evidenziazione rossa sulla barra
        diventa più alta per distinguerlo
        dagli altri.
        </p>

        <hr>

        <h2 id="filtri">5. Filtri di sicurezza</h2>

        <p>
        Safety Player utilizza i marker per applicare
        automaticamente determinate azioni durante
        la riproduzione di un video o DVD.
        </p>

        <p>
        Ogni marker contiene un tipo e una categoria.
        La combinazione di questi due elementi determina
        il comportamento del programma.
        </p>

        <h3>Le azioni disponibili</h3>

        <table border="1" cellpadding="7" cellspacing="0" width="100%">
        <tr>
        <th>Azione</th>
        <th>Descrizione</th>
        </tr>

        <tr>
        <td><b>SKIP</b></td>
        <td>
        Salta automaticamente l'intervallo video
        compreso tra l'inizio e la fine del marker.
        </td>
        </tr>

        <tr>
        <td><b>MUTE</b></td>
        <td>
        Disattiva temporaneamente l'audio durante
        l'intervallo indicato dal marker.
        </td>
        </tr>

        <tr>
        <td><b>IGNORE</b></td>
        <td>
        Non applica alcuna modifica alla riproduzione.
        </td>
        </tr>
        </table>

        <h3>Tipi e categorie dei marker</h3>

        <p>
        Nella versione attuale del programma
        sono configurate le seguenti regole:
        </p>

        <table border="1" cellpadding="7" cellspacing="0" width="100%">
        <tr>
        <th>Tipo</th>
        <th>Categoria</th>
        <th>Azione</th>
        </tr>

        <tr>
        <td>VIDEO</td>
        <td>simple_cut</td>
        <td>SKIP</td>
        </tr>

        <tr>
        <td>VIDEO</td>
        <td>violence</td>
        <td>SKIP</td>
        </tr>

        <tr>
        <td>VIDEO</td>
        <td>sex</td>
        <td>SKIP</td>
        </tr>

        <tr>
        <td>AUDIO</td>
        <td>profanity</td>
        <td>MUTE</td>
        </tr>

        <tr>
        <td>VIDEO</td>
        <td>manual</td>
        <td>IGNORE</td>
        </tr>
        </table>

        <h3>Come funziona SKIP</h3>

        <p>
        Quando la riproduzione raggiunge un marker
        configurato come SKIP, il programma sposta
        automaticamente la posizione del video
        alla fine dell'intervallo.
        </p>

        <p>
        Ad esempio, un marker VIDEO/simple_cut
        compreso tra 00:10:00 e 00:10:15
        fa avanzare la riproduzione direttamente
        alla fine della scena contrassegnata.
        </p>

        <h3>Come funziona MUTE</h3>

        <p>
        Un marker AUDIO/profanity permette di
        disattivare temporaneamente l'audio
        senza saltare la scena video.
        </p>

        <p>
        Quando la posizione di riproduzione entra
        nell'intervallo del marker, viene attivato
        il silenziamento automatico.
        </p>

        <p>
        Quando l'intervallo termina, il programma
        disattiva il silenziamento automatico.
        Se l'utente aveva attivato manualmente
        il Muto, l'audio rimane disattivato.
        </p>

        <h3>Come creare un marker AUDIO</h3>

        <ol>
        <li>Creare un marker utilizzando I e O.</li>
        <li>Selezionare il marker appena creato.</li>
        <li>Aprire la finestra Modifica marker.</li>
        <li>Impostare il tipo su <b>AUDIO</b>.</li>
        <li>Selezionare la categoria <b>profanity</b>.</li>
        <li>Premere <b>Salva</b>.</li>
        </ol>

        <p>
        Da questo momento il marker applicherà
        l'azione MUTE invece di SKIP.
        </p>

        <h3>Categoria manual</h3>

        <p>
        La categoria VIDEO/manual è disponibile
        nella finestra di modifica dei marker.
        </p>

        <p>
        Attualmente non è associata a un'azione
        automatica e viene quindi interpretata
        come IGNORE.
        </p>

        <h3>Limitazioni dei filtri</h3>

        <p>
        La versione attuale di Safety Player
        non identifica autonomamente le scene
        da filtrare.
        </p>

        <p>
        Gli intervalli devono essere creati
        manualmente oppure caricati da file
        di marker precedentemente preparati.
        </p>

        <p>
        La precisione del filtraggio dipende
        dai tempi di inizio e fine dei marker
        e dal comportamento della riproduzione.
        </p>

        <hr>

        <h2 id="salvataggio">6. Salvataggio e caricamento dei marker</h2>

        <p>
        Safety Player permette di conservare i marker
        creati per un video o un DVD, in modo da
        riutilizzarli nelle riproduzioni successive.
        </p>

        <h3>Salvataggio automatico</h3>

        <p>
        Quando viene creato, modificato o eliminato
        un marker, il programma aggiorna il relativo
        file di salvataggio.
        </p>

        <p>
        Per i normali file video, i marker vengono
        salvati in un file con estensione
        <b>.safety.json</b> associato al filmato.
        </p>

        <p>
        Ad esempio, per il video:
        </p>

        <pre>
        Film.mp4
        </pre>

        <p>
        Il file dei marker sarà:
        </p>

        <pre>
        Film.mp4.safety.json
        </pre>

        <p>
        Quando il video viene aperto nuovamente,
        Safety Player carica i marker associati,
        se il relativo file è disponibile.
        </p>

        <h3>Salvataggio dei marker DVD</h3>

        <p>
        Per i DVD, il programma utilizza una cartella
        dedicata all'interno di Documenti:
        </p>

        <pre>
        Documents/Safety_Player_Markers/
        </pre>

        <p>
        I marker sono organizzati in base
        all'identificativo del DVD.
        </p>

        <p>
        Questo permette di conservare i marker
        senza modificare il contenuto del disco.
        </p>

        <h3>Salva marker con nome...</h3>

        <p>
        Il comando <b>Salva marker con nome...</b>
        permette di esportare i marker in un file
        scelto dall'utente.
        </p>

        <ol>
        <li>Aprire un video o DVD.</li>
        <li>Creare o modificare i marker desiderati.</li>
        <li>Selezionare <b>Salva marker con nome...</b>.</li>
        <li>Scegliere la cartella e il nome del file.</li>
        <li>Confermare il salvataggio.</li>
        </ol>

        <p>
        Il file esportato può essere utilizzato
        come copia di sicurezza oppure trasferito
        su un altro computer.
        </p>

        <h3>Carica marker...</h3>

        <p>
        Il comando <b>Carica marker...</b>
        permette di importare un file di marker
        precedentemente salvato.
        </p>

        <ol>
        <li>Aprire il video o DVD corrispondente.</li>
        <li>Selezionare <b>Carica marker...</b>.</li>
        <li>Individuare il file .safety.json.</li>
        <li>Confermare l'apertura.</li>
        </ol>

        <p>
        I marker caricati vengono visualizzati
        nella lista e sulla barra di avanzamento.
        </p>

        <p>
        <b>Attenzione:</b> prima di caricare un file,
        è consigliabile salvare i marker già presenti,
        per evitare di perdere eventuali modifiche.
        </p>

        <h3>Trasferire i marker su un altro computer</h3>

        <ol>
        <li>Salvare una copia dei marker.</li>
        <li>Trasferire il file .safety.json sul secondo PC.</li>
        <li>Aprire il video o DVD corrispondente.</li>
        <li>Utilizzare il comando Carica marker...</li>
        </ol>

        <p>
        I marker contengono riferimenti temporali:
        per funzionare correttamente, il video
        deve corrispondere alla versione utilizzata
        durante la creazione dei marker.
        </p>

        <h3>Formato dei file</h3>

        <p>
        I marker sono memorizzati in formato JSON,
        un formato testuale leggibile e utilizzabile
        anche da altri programmi.
        </p>

        <p>
        Ogni marker contiene informazioni come:
        identificativo, tipo, categoria, tempo iniziale,
        tempo finale e altre proprietà.
        </p>

        <p>
        <b>Nota:</b> è consigliabile modificare
        i marker direttamente da Safety Player,
        anziché intervenire manualmente sui file JSON.
        </p>

        <hr>

        <h2 id="scorciatoie">7. Scorciatoie da tastiera</h2>

        <p>
        Safety Player mette a disposizione diverse
        scorciatoie da tastiera per controllare la
        riproduzione e gestire i marker rapidamente.
        </p>

        <h3>Controlli di riproduzione</h3>

        <table border="1" cellpadding="7" cellspacing="0" width="100%">
        <tr>
        <th>Tasto</th>
        <th>Funzione</th>
        </tr>
        <tr>
        <td><b>Spazio</b></td>
        <td>Riproduci / Pausa</td>
        </tr>
        <tr>
        <td><b>J</b></td>
        <td>Indietro di 5 secondi</td>
        </tr>
        <tr>
        <td><b>L</b></td>
        <td>Avanti di 5 secondi</td>
        </tr>
        <tr>
        <td><b>Freccia sinistra</b></td>
        <td>Fotogramma precedente</td>
        </tr>
        <tr>
        <td><b>Freccia destra</b></td>
        <td>Fotogramma successivo</td>
        </tr>
        <tr>
        <td><b>ESC</b></td>
        <td>Esce dalla modalità schermo intero</td>
        </tr>
        </table>

        <h3>Gestione dei marker</h3>

        <table border="1" cellpadding="7" cellspacing="0" width="100%">
        <tr>
        <th>Tasto</th>
        <th>Funzione</th>
        </tr>
        <tr>
        <td><b>I</b></td>
        <td>Imposta l'inizio di un marker</td>
        </tr>
        <tr>
        <td><b>O</b></td>
        <td>Imposta la fine di un marker</td>
        </tr>
        <tr>
        <td><b>D</b></td>
        <td>Annulla la creazione del marker</td>
        </tr>
        <tr>
        <td><b>M</b></td>
        <td>Modifica il marker selezionato</td>
        </tr>
        <tr>
        <td><b>Canc</b></td>
        <td>Elimina il marker selezionato</td>
        </tr>
        <tr>
        <td><b>Freccia su</b></td>
        <td>Seleziona il marker precedente</td>
        </tr>
        <tr>
        <td><b>Freccia giù</b></td>
        <td>Seleziona il marker successivo</td>
        </tr>
        </table>

        <h3>Consigli per l'utilizzo</h3>

        <p>
        Per creare marker con precisione,
        è consigliabile mettere in pausa il video
        e utilizzare le frecce sinistra e destra
        per individuare i fotogrammi desiderati.
        </p>

        <p>
        Premere <b>I</b> sul fotogramma iniziale
        e <b>O</b> su quello finale.
        </p>

        <p>
        I comandi sono disponibili anche nel menu
        <b>Strumenti</b>, dove vengono indicate
        le relative scorciatoie.
        </p>

        <p>
        <b>Nota:</b> quando è aperta una finestra
        di dialogo per modificare o inserire dati,
        alcuni tasti possono essere utilizzati
        dalla finestra stessa anziché dal player.
        </p>

        <hr>

        <h2 id="problemi">8. Risoluzione dei problemi</h2>

        <p>
        Questa sezione raccoglie alcuni suggerimenti
        per risolvere i problemi più comuni
        durante l'utilizzo di Safety Player.
        </p>

        <h3>Il video non viene riprodotto</h3>

        <ul>
        <li>Verificare che il file video non sia danneggiato.</li>
        <li>Controllare che il formato sia supportato dal lettore.</li>
        <li>Provare ad aprire un altro video.</li>
        <li>Chiudere e riavviare Safety Player.</li>
        </ul>

        <h3>Il DVD non viene riconosciuto</h3>

        <ul>
        <li>Verificare che il DVD sia inserito correttamente.</li>
        <li>Controllare che Windows riconosca l'unità ottica.</li>
        <li>
        Aprire <b>Riproduzione DVD → Unità DVD</b>
        e selezionare l'unità corretta.
        </li>
        <li>Provare a rimuovere e reinserire il disco.</li>
        <li>Verificare che il DVD sia leggibile e non danneggiato.</li>
        </ul>

        <p>
        Alcuni DVD protetti o con strutture particolari
        potrebbero non essere riprodotti correttamente.
        </p>

        <h3>Non riesco a cambiare lingua audio</h3>

        <p>
        Aprire il menu <b>Riproduzione DVD → Audio</b>
        e verificare quali tracce sono disponibili.
        </p>

        <p>
        Le lingue selezionabili dipendono dal contenuto
        del DVD. Non tutti i dischi includono
        più tracce audio.
        </p>

        <h3>I sottotitoli non compaiono</h3>

        <ul>
        <li>
        Verificare che sia stata selezionata
        una traccia nel menu Sottotitoli.
        </li>
        <li>
        Controllare che il DVD contenga
        effettivamente sottotitoli.
        </li>
        <li>
        Provare a selezionare un'altra
        traccia disponibile.
        </li>
        </ul>

        <h3>I marker non vengono caricati</h3>

        <ul>
        <li>Verificare che esista il file .safety.json.</li>
        <li>Controllare che il file sia associato al video corretto.</li>
        <li>
        Provare a caricarlo manualmente tramite
        <b>Carica marker...</b>.
        </li>
        <li>
        Verificare che il file JSON non sia
        stato modificato o danneggiato.
        </li>
        </ul>

        <h3>Una scena non viene saltata</h3>

        <p>
        Controllare che il marker abbia
        tempi di inizio e fine corretti.
        </p>

        <p>
        Verificare inoltre che il tipo
        e la categoria corrispondano
        a una regola configurata come SKIP.
        </p>

        <p>
        Ad esempio, un marker VIDEO/simple_cut
        viene utilizzato per saltare una scena,
        mentre un marker VIDEO/manual
        non provoca alcun intervento automatico.
        </p>

        <h3>L'audio rimane disattivato</h3>

        <ul>
        <li>Verificare che il pulsante Muto non sia attivo.</li>
        <li>Controllare il livello del volume.</li>
        <li>
        Verificare che la posizione corrente
        non sia all'interno di un marker AUDIO/profanity.
        </li>
        <li>
        Provare a mettere in pausa e riprendere
        la riproduzione.
        </li>
        </ul>

        <h3>Le scorciatoie da tastiera non funzionano</h3>

        <p>
        Verificare che la finestra principale
        del programma sia attiva.
        </p>

        <p>
        Se è aperta una finestra di dialogo,
        chiuderla e riprovare.
        </p>

        <p>
        Le scorciatoie sono elencate
        nel capitolo 7 e nel menu Strumenti.
        </p>

        <h3>Il programma non risponde</h3>

        <p>
        Attendere qualche secondo, soprattutto
        durante l'apertura di file video di grandi
        dimensioni o di un DVD.
        </p>

        <p>
        Se il programma continua a non rispondere,
        chiuderlo e riavviarlo.
        </p>

        <h3>Consigli generali</h3>

        <p>
        È consigliabile conservare una copia
        di sicurezza dei file .safety.json,
        specialmente dopo aver creato
        numerosi marker.
        </p>

        <p>
        In caso di problemi persistenti,
        annotare il comportamento riscontrato,
        il formato del video e gli eventuali
        messaggi di errore.
        </p>

        </body>
        </html>
        """)

        layout.addWidget(help_browser)

        # =====================================================
        # Pulsanti della guida
        # =====================================================

        button_layout = QHBoxLayout()

        index_button = QPushButton("↑ Torna all'indice")
        index_button.clicked.connect(
            lambda: help_browser.scrollToAnchor("indice")
        )

        button_layout.addWidget(index_button)

        button_layout.addStretch()

        close_button = QPushButton("Chiudi")
        close_button.clicked.connect(dialog.close)

        button_layout.addWidget(close_button)

        layout.addLayout(button_layout)

        # Mantiene la finestra aperta e indipendente
        self.help_dialog = dialog
        dialog.show()
    # =========================================================
    # Apri video
    # =========================================================

    def open_video(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Apri video",
            "",
            "Video (*.mp4 *.mkv *.avi *.mov *.webm *.mpg *.mpeg *.mpe *.m1v *.m2v *.ts *.mts *.m2ts *.vob);;Tutti i file (*)"
        )

        if not file_path:
            return

        # Annulla un eventuale marker rimasto in fase di creazione
        self.marker_start = None
        self.position_slider.set_pending_marker_start(None)

        print(f"Video selezionato: {file_path}")

        self.current_video_path = file_path

        # Ripristina il percorso automatico per il nuovo video
        self.active_marker_file = None

        self.setWindowTitle(
    f"{os.path.basename(file_path)} - Safety Player"
)

        # Cerca il file dei marker accanto al video
        marker_file = os.path.splitext(file_path)[0] + ".safety.json"

        self.marker_file_label.setText(
            f"Marker in uso: {os.path.basename(marker_file)}"
        )

        # Svuota i marker precedenti
        self.marker_manager.markers = []
        self.position_slider.set_markers([])
        self.last_skipped_marker_id = None
        self.previous_position = None

        if self.marker_manager.load(marker_file):

            print(f"Marker caricati da: {marker_file}")

            print(
                f"Numero marker: "
                f"{len(self.marker_manager.get_markers())}"
            )

            self.position_slider.set_markers(
                self.marker_manager.get_markers()
            )

        else:

            print("Nessun file marker trovato.")

        self.refresh_marker_list()

        self.position_slider.setValue(0)
        self.current_time_label.setText("00:00:00")

        self.player.play(file_path)
        self.player.pause = False

        self.is_playing = True
        self.play_button.setText("⏸  Pausa")

    def get_dvd_volume_label(self, dvd_device):
        import ctypes

        drive = dvd_device.replace("\\\\.\\", "")
        root = drive.rstrip("\\") + "\\"

        volume_name = ctypes.create_unicode_buffer(256)

        success = ctypes.windll.kernel32.GetVolumeInformationW(
            root,
            volume_name,
            len(volume_name),
            None,
            None,
            None,
            None,
            0
        )

        if success:
            title = volume_name.value.strip()
            print(f"Nome DVD rilevato da Windows: {title}")
            return title or None

        print("Impossibile leggere il nome del DVD.")
        return None

    # =========================================================
    # Apri DVD
    # =========================================================   
    
    
    def open_dvd(self):

        if self.player is None:
            return

        # Unità ottica DVD rilevata automaticamente
        dvd_device = getattr(self, "dvd_device", None)

        if not dvd_device:
            print("Nessuna unità DVD rilevata.")
            return

        # Annulla un eventuale marker rimasto in fase di creazione
        self.marker_start = None
        self.position_slider.set_pending_marker_start(None)

        self.player.dvd_device = dvd_device
        print(f"Utilizzo unità DVD: {dvd_device}")

        # Identifica il DVD
        self.current_video_path = "dvd://"

        # Ripristina il percorso automatico per il nuovo DVD
        self.active_marker_file = None

        # Azzera i marker precedenti prima di caricare quelli del nuovo DVD
        self.marker_manager.markers = []
        self.position_slider.set_markers([])
        self.last_skipped_marker_id = None
        self.previous_position = None
        self.refresh_marker_list()

        self.setWindowTitle("DVD - Safety Player")

        # Identifica il DVD tramite l'etichetta del volume Windows
        self.current_dvd_title = None

        dvd_title = self.get_dvd_volume_label(dvd_device)

        # Avvia la riproduzione del DVD
        self.player.play("dvd://0")
        self.player.pause = False

        print(f"Titolo DVD utilizzato per i marker: {dvd_title}")

        if not dvd_title:
            print("Titolo DVD non rilevato: nessun marker caricato.")
            self.is_playing = True
            self.play_button.setText("⏸  Pausa")
            return

        # Pulisce il titolo per il nome della cartella
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            dvd_title = dvd_title.replace(char, "_")

        dvd_title = dvd_title.strip().strip(".")

        self.current_dvd_title = dvd_title

        if not dvd_title:
            print("Titolo DVD non valido: nessun marker caricato.")
            self.is_playing = True
            self.play_button.setText("⏸  Pausa")
            return

        # Percorso dei marker in Documenti
        dvd_filename = dvd_title.lower().replace(" ", "_")

        marker_file = os.path.join(
            os.path.expanduser("~"),
            "Documents",
            "Safety_Player_Markers",
            dvd_title,
            f"{dvd_filename}.safety.json"
        )

        self.marker_file_label.setText(
            f"Marker in uso: {os.path.basename(marker_file)}"
        )

        # Carica solo i marker del DVD corrente
        if os.path.isfile(marker_file):
            self.marker_manager.load(marker_file)
            print(f"Marker DVD caricati da: {marker_file}")
        else:
            print(f"Nessun file marker trovato: {marker_file}")

        # Aggiorna interfaccia
        self.position_slider.set_markers(
            self.marker_manager.get_markers()
        )
        self.refresh_marker_list()

        self.setWindowTitle(f"DVD - {dvd_title}")

        self.is_playing = True
        self.play_button.setText("⏸  Pausa")

    def refresh_dvd_drives_menu(self):
        from PySide6.QtGui import QAction
        import ctypes

        self.drives_menu.clear()
        self.dvd_drive_actions = []

        drive_mask = ctypes.windll.kernel32.GetLogicalDrives()
        get_drive_type = ctypes.windll.kernel32.GetDriveTypeW

        drives = []

        for index in range(26):
            if drive_mask & (1 << index):
                letter = chr(ord("A") + index)
                root = f"{letter}:\\"

                if get_drive_type(root) == 5:  # DRIVE_CDROM
                    drives.append(rf"\\.\{letter}:")

        if not drives:
            action = self.drives_menu.addAction("Nessuna unità ottica rilevata")
            action.setEnabled(False)
            return

        for device in drives:
            letter = device[4:6]  # D: / H:
            action = QAction(letter, self)
            action.setCheckable(True)
            action.setChecked(device[4:] == self.dvd_device)
            action.triggered.connect(
                lambda checked=False, selected=device:
                    self.select_dvd_drive(selected)
            )
            self.drives_menu.addAction(action)
            self.dvd_drive_actions.append(action)


    def select_dvd_drive(self, device):

        # Converte \\.\H: in H:
        if device.startswith("\\\\.\\"):
            device = device[4:]

        self.dvd_device = device

        print(f"Unità DVD selezionata: {device}")

    def get_tracks(self, track_type):
        if self.player is None:
            return []

        try:
            tracks = self.player.track_list
        except Exception as exc:
            print(f"Errore lettura tracce MPV: {exc}")
            return []

        if not tracks:
            return []

        return [
            track for track in tracks
            if track.get("type") == track_type
            and not track.get("external", False)
        ]


    def refresh_audio_menu(self):
        self.audio_menu.clear()

        tracks = self.get_tracks("audio")

        if not tracks:
            action = self.audio_menu.addAction(
                "Nessuna traccia audio disponibile"
            )
            action.setEnabled(False)
            return

        for track in tracks:
            track_id = track.get("id")
            language = track.get("lang") or "Lingua non indicata"
            title = track.get("title") or ""
            codec = track.get("codec") or ""

            language_names = {
                "it": "Italiano",
                "ja": "Giapponese",
                "en": "Inglese",
                "fr": "Francese",
                "de": "Tedesco",
                "es": "Spagnolo",
            }

            codec_names = {
                "ac3": "Dolby Digital (AC-3)",
                "dts": "DTS",
                "eac3": "Dolby Digital Plus (E-AC-3)",
                "aac": "AAC",
                "truehd": "Dolby TrueHD",
                "flac": "FLAC",
                "opus": "Opus",
            }

            language = language_names.get(language, language)
            codec = codec_names.get(codec.lower(), codec)

            details = " — ".join(
                value for value in (language, title, codec) if value
            )

            action = QAction(details, self)
            action.setCheckable(True)
            action.setChecked(bool(track.get("selected", False)))
            action.triggered.connect(
                lambda checked=False, tid=track_id:
                    self.select_audio_track(tid)
            )

            self.audio_menu.addAction(action)


    def refresh_subtitles_menu(self):
        self.subtitles_menu.clear()

        off_action = QAction("Disattivati", self)
        off_action.setCheckable(True)
        off_action.setChecked(
            str(self.player.sid) == "no"
            if self.player is not None else True
        )
        off_action.triggered.connect(
            lambda checked=False: self.select_subtitle_track("no")
        )
        self.subtitles_menu.addAction(off_action)

        tracks = self.get_tracks("sub")

        for index, track in enumerate(tracks, start=1):
            track_id = track.get("id")
            language = track.get("lang") or ""
            title = track.get("title") or ""

            language_names = {
                "it": "Italiano",
                "ja": "Giapponese",
                "en": "Inglese",
                "fr": "Francese",
                "de": "Tedesco",
                "es": "Spagnolo",
            }

            language = language_names.get(language, language)

            label = language or "Lingua non indicata"
            label += f" — Traccia {index}"

            if title:
                label += f" ({title})"

            action = QAction(label, self)
            action.setCheckable(True)
            action.setChecked(bool(track.get("selected", False)))
            action.triggered.connect(
                lambda checked=False, tid=track_id:
                    self.select_subtitle_track(tid)
            )
            self.subtitles_menu.addAction(action)


    def select_audio_track(self, track_id):
        if self.player is None or track_id is None:
            return

        try:
            self.player.aid = track_id
            print(f"Traccia audio selezionata: {track_id}")
        except Exception as exc:
            print(f"Errore selezione audio: {exc}")


    def select_subtitle_track(self, track_id):
        if self.player is None:
            return

        try:
            self.player.sid = track_id
            print(f"Traccia sottotitoli selezionata: {track_id}")
        except Exception as exc:
            print(f"Errore selezione sottotitoli: {exc}")    

    # =========================================================
    # Play / Pausa
    # =========================================================

    def toggle_play(self):

        if self.player is None:
            return

        # Nessun video caricato
        if not self.player.path:
            return

        if self.is_playing:

            self.player.pause = True
            self.is_playing = False
            self.play_button.setText("▶  Play")

        else:

            self.player.pause = False
            self.is_playing = True
            self.play_button.setText("⏸  Pausa")

    # =========================================================
    # Stop
    # =========================================================

    def stop_video(self):

        if self.player is None:
            return

        # Torna all'inizio senza scaricare il video
        self.player.time_pos = 0
        self.player.pause = True

        self.is_playing = False
        self.play_button.setText("▶  Play")

        self.position_slider.blockSignals(True)
        self.position_slider.setValue(0)
        self.position_slider.blockSignals(False)

        self.current_time_label.setText("00:00:00")

    # =========================================================
    # Indietro 10 secondi
    # =========================================================

    def go_back(self):

        if self.player is None:
            return

        if not self.player.path:
            return

        self.player.command("seek", -10, "relative")

    # =========================================================
    # Avanti 10 secondi
    # =========================================================

    def go_forward(self):

        if self.player is None:
            return

        if not self.player.path:
            return

        self.player.command("seek", 10, "relative")

    # =========================================================
    # Mute
    # =========================================================

    def toggle_mute(self):

        if self.player is None:
            return

        self.is_muted = not self.is_muted

        self.player.mute = self.is_muted

        if self.is_muted:
            self.mute_button.setText("🔇  Muto")
        else:
            self.mute_button.setText("🔊  Audio")

    # =========================================================
    # Volume
    # =========================================================

    def change_volume(self, value):

        if self.player is None:
            return

        self.player.volume = value

        # Se alziamo il volume, togliamo automaticamente il mute
        if value > 0 and self.is_muted:

            self.is_muted = False
            self.player.mute = False
            self.mute_button.setText("🔊  Audio")

    # =========================================================
    # Aggiornamento posizione
    # =========================================================

    def update_position(self):

        if self.player is None:
            return

        duration = self.player.duration
        position = self.player.time_pos

        # Rileva un arretramento della posizione
        if position is not None:

            if (
                self.previous_position is not None
                and position < self.previous_position - 0.5
            ):
                self.last_skipped_marker_id = None

            self.previous_position = position

        # Controllo marker SKIP
        if position is not None:

            for marker in self.marker_manager.get_markers():

                action = self.get_marker_action(marker)

                if action != "SKIP":
                    continue

                start = marker.get("start")
                end = marker.get("end")

                if start is None or end is None:
                    continue

                if (
                    start <= position < end
                    and self.is_playing
                    and not self.manual_seeking
                ):

                    if marker["id"] == self.last_skipped_marker_id:
                        continue

                    print(
                        f"SKIP marker {marker['id']}: "
                        f"{start:.2f}s → {end:.2f}s"
                    )

                    self.last_skipped_marker_id = marker["id"]

                    self.player.time_pos = end

                    break
        # Controllo marker MUTE
                # Controllo marker MUTE
        mute_required = False

        if position is not None:

            for marker in self.marker_manager.get_markers():

                if self.get_marker_action(marker) != "MUTE":
                    continue

                start = marker.get("start")
                end = marker.get("end")

                if start is None or end is None:
                    continue

                if start <= position < end:
                    mute_required = True
                    break

        # Aggiorna il MUTE solo quando cambia lo stato richiesto
        if mute_required != self.safety_mute_active:

            self.safety_mute_active = mute_required

            # Il MUTE manuale deve prevalere sempre
            self.player.mute = (
                self.is_muted or self.safety_mute_active
            )

            if self.safety_mute_active:
                print("MUTE safety attivato.")
            else:
                print("MUTE safety disattivato.")

        self.current_duration = duration
        self.position_slider.set_duration(duration)

        if duration is None or position is None:
            return

        if duration > 0:

            slider_position = int((position / duration) * 1000)

            self.position_slider.blockSignals(True)
            self.position_slider.setValue(slider_position)
            self.position_slider.blockSignals(False)

            self.current_time_label.setText(
                self.format_time(position)
            )

            self.duration_label.setText(
                self.format_time(duration)
            )

    def next_frame(self):

        if not self.player.path:
            return

        self.player.pause = True
        self.is_playing = False
        self.play_button.setText("▶  Riproduci")

        self.player.command("frame-step")

    def previous_frame(self):

        if not self.player.path:
            return

        self.player.pause = True
        self.is_playing = False
        self.play_button.setText("▶  Riproduci")

        self.player.command("frame-back-step")

    # =========================================================
    # Spostamento sulla barra
    # =========================================================

    def seek_video(self, value):

        if self.player is None:
            return

        duration = self.player.duration

        if duration is None:
            return

        position = (value / 1000) * duration

        self.player.time_pos = position

    # =========================================================
    # Formattazione tempo
    # =========================================================

    def format_time(self, seconds):

        seconds = int(seconds)

        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        seconds = seconds % 60

        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def set_marker_start(self):

        if self.player is None:
            return

        if not self.player.path:
            return

        position = self.player.time_pos

        if position is None:
            return

        # Anticipa l'inizio del marker di un fotogramma
        fps = self.player.container_fps

        if fps is not None and fps > 0:
            position = max(0.0, position - (3.0 / fps))

        self.marker_start = position
        self.position_slider.set_pending_marker_start(position)

        print(f"Inizio marker: {position:.3f} secondi")

    def set_marker_end(self):

        if self.player is None:
            return

        if not self.player.path:
            return

        if self.marker_start is None:
            print("Prima devi impostare l'inizio del marker.")
            return

        position = self.player.time_pos

        if position is None:
            return

        # Anticipa la fine del marker di un fotogramma
        fps = self.player.container_fps

        if fps is not None and fps > 0:
            position = max(0.0, position - (1.0 / fps))

        if position <= self.marker_start:
            print("La fine del marker deve essere successiva all'inizio.")
            return

        marker = self.marker_manager.add_marker(
            marker_type="VIDEO",
            category="simple_cut",
            start=self.marker_start,
            end=position,
            confidence=1.0,
            source="manual"
        )

        print("Marker creato:")
        print(marker)

        self.position_slider.set_markers(
            self.marker_manager.get_markers()
        )
        self.refresh_marker_list()
        
        # Salvataggio automatico dei marker
        marker_file = self.get_active_marker_file_path()

        if marker_file:
            os.makedirs(os.path.dirname(marker_file), exist_ok=True)
            self.marker_manager.save(marker_file)
            print(f"Marker salvati in: {marker_file}")

        self.marker_start = None

        self.position_slider.set_pending_marker_start(None)

    def format_time(self, seconds):
        seconds = max(0, int(seconds))
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        return f"{hours:02d}:{minutes:02d}:{secs:02d}"

    def refresh_marker_list(self):

        self.marker_list.clear()

        for marker in self.marker_manager.get_markers():

            action = self.get_marker_action(marker)

            print(
                f"{marker['id']} → "
                f"{marker['type']} / "
                f"{marker['category']} → "
                f"{action}"
            )

            start_time = self.format_time(marker["start"])
            end_time = self.format_time(marker["end"])

            item = QListWidgetItem(
                f"{marker['id']} | "
                f"{marker['category']} | "
                f"{start_time} → {end_time}"
            )

            item.setData(
                Qt.UserRole,
                marker["id"]
            )

            self.marker_list.addItem(item)

    def select_marker(self, current, previous):

        if current is None:

            self.selected_marker_id = None
            return

        self.selected_marker_id = current.data(
            Qt.UserRole
        )

        self.position_slider.selected_marker_id = (
            self.selected_marker_id
        )

        self.position_slider.update()

        print(
            f"Marker selezionato: "
            f"{self.selected_marker_id}"
        )

        # Cerca il marker selezionato
        for marker in self.marker_manager.get_markers():

            if marker["id"] != self.selected_marker_id:
                continue

            start = marker.get("start")

            if start is None:
                break

            # Posiziona il cursore all'inizio del marker
            if self.current_duration is not None:

                # Metti in pausa il video
                # Posiziona il cursore all'inizio del marker
                self.player.time_pos = start

                # Metti in pausa il video dopo il seek
                self.player.pause = True
                self.is_playing = False
                self.play_button.setText("▶  Riproduci")

                print(
                    f"Cursore posizionato a "
                    f"{start:.2f}s"
                )

                print(
                    f"Cursore posizionato a "
                    f"{start:.2f}s"
                )

            break

    def on_marker_clicked(self, item):

        self.select_marker(
            item,
            self.marker_list.currentItem()
        )

    def get_marker_file_path(self):
        if not self.current_video_path:
            return None

        # DVD
        if self.current_video_path.startswith("dvd://"):
            dvd_title = getattr(self, "current_dvd_title", None)

            if not dvd_title:
                print("Titolo DVD non disponibile: impossibile salvare i marker.")
                return None

            dvd_filename = dvd_title.lower().replace(" ", "_")

            return os.path.join(
                os.path.expanduser("~"),
                "Documents",
                "Safety_Player_Markers",
                dvd_title,
                f"{dvd_filename}.safety.json"
            )

        # File video normale
        return os.path.splitext(self.current_video_path)[0] + ".safety.json"

    def get_active_marker_file_path(self):
        if self.active_marker_file:
            return self.active_marker_file

        return self.get_marker_file_path()

    def delete_selected_marker(self):

        if self.selected_marker_id is None:

            print("Nessun marker selezionato.")
            return

        marker_id = self.selected_marker_id

        # Finestra di conferma
        reply = QMessageBox.question(
            self,
            "Conferma eliminazione",
            f"Vuoi eliminare il marker {marker_id}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        # L'utente ha scelto NO
        if reply != QMessageBox.Yes:
            return

        # Rimuove il marker dal MarkerManager
        self.marker_manager.remove_marker(marker_id)

        # Aggiorna la timeline
        self.position_slider.set_markers(
            self.marker_manager.get_markers()
        )

        # Aggiorna la lista
        self.refresh_marker_list()

        # Salva automaticamente
        marker_file = self.get_active_marker_file_path()

        if marker_file:
            os.makedirs(os.path.dirname(marker_file), exist_ok=True)
            self.marker_manager.save(marker_file)

            print(f"Marker {marker_id} eliminato.")
            print(f"Marker salvati in: {marker_file}")

        # Nessun marker selezionato
        self.selected_marker_id = None

    def secondi_in_timestamp(self, secondi):
        millisecondi_totali = round(float(secondi) * 1000)

        ore = millisecondi_totali // 3_600_000
        millisecondi_totali %= 3_600_000

        minuti = millisecondi_totali // 60_000
        millisecondi_totali %= 60_000

        secondi_interi = millisecondi_totali // 1000
        millisecondi = millisecondi_totali % 1000

        return (
            f"{ore:02d}:{minuti:02d}:"
            f"{secondi_interi:02d}.{millisecondi:03d}"
        )


    def timestamp_in_secondi(self, timestamp):
        timestamp = timestamp.strip()

        parti = timestamp.split(":")

        if len(parti) != 3:
            raise ValueError("Formato del tempo non valido")

        ore = int(parti[0])
        minuti = int(parti[1])

        parte_secondi = parti[2].split(".")

        if len(parte_secondi) > 2:
            raise ValueError("Formato dei millisecondi non valido")

        secondi = int(parte_secondi[0])

        if len(parte_secondi) == 2:
            millisecondi_testo = parte_secondi[1]

            if not millisecondi_testo.isdigit():
                raise ValueError("Millisecondi non validi")

            if len(millisecondi_testo) > 3:
                raise ValueError("Massimo tre cifre per i millisecondi")

            millisecondi = int(millisecondi_testo.ljust(3, "0"))
        else:
            millisecondi = 0

        if ore < 0 or not 0 <= minuti < 60 or not 0 <= secondi < 60:
            raise ValueError("Valori temporali non validi")

        return (
            ore * 3600
            + minuti * 60
            + secondi
            + millisecondi / 1000
        )

    def edit_selected_marker(self):

        if self.selected_marker_id is None:

            print("Nessun marker selezionato.")
            return

        marker = None

        for item in self.marker_manager.get_markers():

            if item["id"] == self.selected_marker_id:
                marker = item
                break

        if marker is None:

            print("Marker non trovato.")
            return

        dialog = QDialog(self)
        dialog.setWindowTitle("Modifica marker")

        layout = QVBoxLayout(dialog)

        id_label = QLabel(
            f"ID: {marker['id']}"
        )

        type_label = QLabel("Tipo:")

        type_combo = QComboBox()

        type_combo.addItems([
            "VIDEO",
            "AUDIO"
        ])

        type_combo.setCurrentText(
            marker["type"]
        )

        category_label = QLabel("Categoria:")

        category_combo = QComboBox()

        def aggiorna_categorie(tipo):
            categoria_attuale = category_combo.currentText()

            category_combo.clear()

            if tipo == "VIDEO":
                categorie = [
                    "manual",
                    "simple_cut",
                    "violence",
                    "sex"
                ]
            else:
                categorie = [
                    "profanity"
                ]

            category_combo.addItems(categorie)

            if categoria_attuale in categorie:
                category_combo.setCurrentText(categoria_attuale)
            elif marker["category"] in categorie:
                category_combo.setCurrentText(marker["category"])

        type_combo.currentTextChanged.connect(aggiorna_categorie)

        aggiorna_categorie(type_combo.currentText())

        start_label = QLabel("Inizio:")

        start_layout = QHBoxLayout()

        start_spin = QLineEdit(
            self.secondi_in_timestamp(marker["start"])
        )
        start_spin.setPlaceholderText("HH:MM:SS.mmm")

        start_current_button = QPushButton(
            "📍 Usa posizione attuale"
        )

        start_layout.addWidget(start_spin)
        start_layout.addWidget(start_current_button)

        end_label = QLabel("Fine:")

        end_layout = QHBoxLayout()

        end_spin = QLineEdit(
            self.secondi_in_timestamp(marker["end"])
        )
        end_spin.setPlaceholderText("HH:MM:SS.mmm")

        end_current_button = QPushButton(
            "📍 Usa posizione attuale"
        )

        end_layout.addWidget(end_spin)
        end_layout.addWidget(end_current_button)

        layout.addWidget(id_label)

        layout.addWidget(type_label)
        layout.addWidget(type_combo)

        layout.addWidget(category_label)
        layout.addWidget(category_combo)

        layout.addWidget(start_label)
        layout.addLayout(start_layout)

        layout.addWidget(end_label)
        layout.addLayout(end_layout)

        buttons_layout = QHBoxLayout()

        save_button = QPushButton("Salva")
        cancel_button = QPushButton("Annulla")

        buttons_layout.addWidget(cancel_button)
        buttons_layout.addWidget(save_button)

        layout.addLayout(buttons_layout)

        cancel_button.clicked.connect(
            dialog.reject
        )

        def set_start_from_current():

            if self.player is None:
                return

            position = self.player.time_pos

            if position is not None:
                start_spin.setText(
                    self.secondi_in_timestamp(position)
                )


        def set_end_from_current():

            if self.player is None:
                return

            position = self.player.time_pos

            if position is not None:
                end_spin.setText(
                    self.secondi_in_timestamp(position)
                )

        def save_changes():

            try:
                new_start = self.timestamp_in_secondi(
                    start_spin.text().strip()
                )
                new_end = self.timestamp_in_secondi(
                    end_spin.text().strip()
                )

            except (ValueError, AttributeError):
                QMessageBox.warning(
                    dialog,
                    "Formato non valido",
                    "Inserisci i tempi nel formato HH:MM:SS.mmm\n"
                    "Esempio: 00:33:36.260"
                )
                return

            new_type = type_combo.currentText()
            new_category = category_combo.currentText()

            # Controllo validità
            if new_start < 0:

                QMessageBox.warning(
                    dialog,
                    "Valore non valido",
                    "Il tempo di inizio non può essere negativo."
                )

                return


            if new_end <= new_start:

                QMessageBox.warning(
                    dialog,
                    "Valori non validi",
                    "Il tempo di fine deve essere maggiore "
                    "del tempo di inizio."
                )

                return


            if (
                self.current_duration is not None
                and new_end > self.current_duration
            ):

                QMessageBox.warning(
                    dialog,
                    "Valore non valido",
                    "Il tempo di fine non può superare "
                    "la durata del video."
                )

                return

            # Aggiorna il marker
            marker["start"] = new_start
            marker["end"] = new_end
            marker["type"] = new_type
            marker["category"] = new_category

            dialog.accept()

        save_button.clicked.connect(
            save_changes
        )

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        # Aggiorna tutto dopo il salvataggio
        self.position_slider.set_markers(
            self.marker_manager.get_markers()
        )

        self.refresh_marker_list()

        # Salvataggio automatico
        marker_file = self.get_active_marker_file_path()

        if marker_file:
            os.makedirs(os.path.dirname(marker_file), exist_ok=True)

            self.marker_manager.save(marker_file)

            print(
                f"Marker {self.selected_marker_id} modificato."
            )

            print(
                f"Marker salvati in: {marker_file}"
            )

    def get_marker_action(self, marker):

        return self.safety_engine.get_action(marker)

    def save_markers_as(self):
        marker_file, _ = QFileDialog.getSaveFileName(
            self,
            "Salva marker con nome",
            "",
            "File marker (*.safety.json);;File JSON (*.json)"
        )

        if not marker_file:
            return

        if not marker_file.lower().endswith(".safety.json"):
            marker_file += ".safety.json"

        try:
            os.makedirs(os.path.dirname(marker_file), exist_ok=True)
            self.marker_manager.save(marker_file)

            self.active_marker_file = marker_file

            self.marker_file_label.setText(
                f"Marker in uso: {os.path.basename(marker_file)}"
            )
            #print("ETICHETTA AGGIORNATA:", self.marker_file_label.text())

            QMessageBox.information(
                self,
                "Salvataggio completato",
                f"Marker salvati in:\n{marker_file}"
            )

        except Exception as e:
            QMessageBox.critical(
                self,
                "Errore di salvataggio",
                f"Impossibile salvare i marker:\n{e}"
            )

    def load_markers(self):
        marker_file, _ = QFileDialog.getOpenFileName(
            self,
            "Carica marker",
            "",
            "File marker (*.safety.json);;File JSON (*.json)"
        )

        if not marker_file:
            return

        # Conserva i marker correnti se il caricamento fallisce.
        previous_markers = self.marker_manager.markers.copy()

        try:
            loaded = self.marker_manager.load(marker_file)

            if not loaded:
                QMessageBox.warning(
                    self,
                    "Caricamento non riuscito",
                    "Il file selezionato non esiste o non è accessibile."
                )
                return

            self.active_marker_file = marker_file

            self.marker_file_label.setText(
                f"Marker in uso: {os.path.basename(marker_file)}"
            )

            # Aggiorna timeline e lista
            self.position_slider.set_markers(
                self.marker_manager.get_markers()
            )
            self.refresh_marker_list()

            QMessageBox.information(
                self,
                "Caricamento completato",
                f"Marker caricati da:\n{marker_file}"
            )

        except Exception as e:
            self.marker_manager.markers = previous_markers

            self.position_slider.set_markers(
                self.marker_manager.get_markers()
            )
            self.refresh_marker_list()

            QMessageBox.critical(
                self,
                "Errore di caricamento",
                f"Impossibile caricare i marker:\n{e}"
            )

    def select_marker_by_id(self, marker_id):

        for index in range(self.marker_list.count()):

            item = self.marker_list.item(index)

            if item.data(Qt.UserRole) == marker_id:

                self.marker_list.setCurrentItem(item)

                # Richiama sempre la selezione completa,
                # anche se il marker era già selezionato
                self.select_marker(
                    item,
                    self.marker_list.currentItem()
                )

                return

    def start_manual_seek(self):

        self.manual_seeking = True

        print("Seek manuale iniziato.")

    def finish_manual_seek(self):

        self.manual_seeking = False

        print("Seek manuale terminato.")


    # Doppio click per attivare/disattivare il fullscreen
    def toggle_fullscreen(self):

        if not self.isFullScreen():

            # Salva lo stato di visibilità dei widget
            self._fullscreen_hidden_widgets = []

            for widget in self.centralWidget().findChildren(QWidget):

                # Mantiene visibile il widget video e i suoi eventuali figli
                if (
                    widget is self.video_widget
                    or self.video_widget.isAncestorOf(widget)
                ):
                    continue

                if widget.isVisible():
                    self._fullscreen_hidden_widgets.append(widget)
                    widget.hide()

                        # Nasconde la barra dei menu
            self.menuBar().hide()

            self.showFullScreen()

        else:

            self.showNormal()

            # Ripristina la barra dei menu
            self.menuBar().show()

            # Ripristina i controlli che erano visibili
            for widget in getattr(
                self, "_fullscreen_hidden_widgets", []
            ):
                widget.show()

            self._fullscreen_hidden_widgets = []

    # Override del keyPressEvent per gestire il tasto ESC
    def keyPressEvent(self, event):

        if event.key() == Qt.Key_Space:
            self.toggle_play()
            event.accept()
            return

        if event.key() == Qt.Key_Escape and self.isFullScreen():
            self.toggle_fullscreen()
            event.accept()
            return

        super().keyPressEvent(event)