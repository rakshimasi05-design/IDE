import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QPlainTextEdit,
    QTreeWidget, QTreeWidgetItem, QDockWidget,
    QToolBar, QFileDialog, QMessageBox,
    QInputDialog, QWidget, QVBoxLayout,
    QLabel, QComboBox, QPushButton,
    QTableWidget, QTableWidgetItem,
    QAbstractItemView
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction


class M8IDE(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("M8.IDE - Embedded Systems IDE")
        self.setGeometry(100, 100, 1450, 850)

        self.current_file_path = None
        self.project_path = None
        self.selected_board = "No board selected"

        self.setStyleSheet("""
            QMainWindow { background-color: #1E1E2E; }
            QPlainTextEdit {
                background-color: #11151C;
                color: #D4D4D4;
                font-family: Consolas;
                font-size: 15px;
                padding: 12px;
            }
            QTreeWidget, QTableWidget {
                background-color: #252536;
                color: white;
                border: 1px solid #44445A;
                gridline-color: #44445A;
            }
            QHeaderView::section {
                background-color: #303544;
                color: white;
                padding: 6px;
            }
            QMenuBar {
                background-color: #252536;
                color: white;
            }
            QToolBar {
                background-color: #252536;
                spacing: 8px;
                padding: 8px;
            }
            QToolButton {
                background-color: #303544;
                color: white;
                padding: 8px;
            }
            QComboBox {
                background-color: #303544;
                color: white;
                padding: 8px;
                border: 1px solid #555570;
            }
            QPushButton {
                background-color: #5266C9;
                color: white;
                padding: 9px;
                border-radius: 4px;
            }
            QLabel { color: white; }
        """)

        # CODE EDITOR
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText(
            "Write your embedded C code here..."
        )
        self.setCentralWidget(self.editor)

        # PROJECT EXPLORER
        self.project_tree = QTreeWidget()
        self.project_tree.setHeaderLabel("M8.IDE Explorer")

        self.project_dock = QDockWidget(
            "Project Explorer", self
        )
        self.project_dock.setWidget(self.project_tree)
        self.project_dock.setMinimumWidth(210)

        self.addDockWidget(
            Qt.DockWidgetArea.LeftDockWidgetArea,
            self.project_dock
        )

        self.create_menus()
        self.create_toolbar()

        # CONFIGURATION PANELS
        self.create_board_panel()
        self.create_pin_panel()
        self.create_gpio_panel()

        # PUT CONFIGURATION PANELS INTO TABS
        self.tabifyDockWidget(
            self.board_dock, self.pin_dock
        )
        self.tabifyDockWidget(
            self.pin_dock, self.gpio_dock
        )

        self.board_dock.raise_()

        self.statusBar().showMessage(
            "M8.IDE Ready | No board selected"
        )

    # MENU BAR
    def create_menus(self):

        menu_bar = self.menuBar()

        menus = [
            "File", "Edit", "Project",
            "Build", "Tools", "Help"
        ]

        for menu_name in menus:

            menu = menu_bar.addMenu(menu_name)

            if menu_name == "File":

                actions = [
                    ("New Project", self.new_project),
                    ("Open", self.open_file),
                    ("Save", self.save_file)
                ]

                for name, function in actions:
                    action = QAction(name, self)
                    action.triggered.connect(function)
                    menu.addAction(action)

            else:
                action = QAction(
                    f"{menu_name} Options", self
                )
                action.triggered.connect(
                    lambda checked=False, n=menu_name:
                    self.show_message(n + " selected")
                )
                menu.addAction(action)

    # TOOLBAR
    def create_toolbar(self):

        toolbar = QToolBar("Main Toolbar", self)
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        actions = [
            ("New Project", self.new_project),
            ("Open", self.open_file),
            ("Save", self.save_file),
            ("Build", self.build_project),
            ("Generate Code", self.generate_code),
            ("Upload", self.upload_code)
        ]

        for name, function in actions:
            action = QAction(name, self)
            action.triggered.connect(function)
            toolbar.addAction(action)

    # BOARD MANAGER
    def create_board_panel(self):

        panel = QWidget()
        layout = QVBoxLayout(panel)

        heading = QLabel("MCU CONFIGURATION")
        heading.setStyleSheet(
            "font-size: 17px; font-weight: bold;"
        )

        layout.addWidget(heading)
        layout.addWidget(
            QLabel("Select your development board:")
        )

        self.board_combo = QComboBox()
        self.board_combo.addItems([
            "Select Board",
            "STM32F103C8T6",
            "Arduino Uno",
            "NXP S32K144"
        ])

        select_button = QPushButton("Apply Board")
        select_button.clicked.connect(self.select_board)

        self.board_info = QLabel("No board selected")
        self.board_info.setWordWrap(True)

        layout.addWidget(self.board_combo)
        layout.addWidget(select_button)
        layout.addWidget(self.board_info)
        layout.addStretch()

        self.board_dock = QDockWidget(
            "Board Manager", self
        )
        self.board_dock.setWidget(panel)
        self.board_dock.setMinimumWidth(280)

        self.addDockWidget(
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.board_dock
        )

    def select_board(self):

        board = self.board_combo.currentText()

        if board == "Select Board":
            QMessageBox.warning(
                self, "Board Selection",
                "Please select a board first."
            )
            return

        self.selected_board = board

        self.board_info.setText(
            "Selected Board:\n" + board
        )

        self.update_pin_list()
        self.update_gpio_pin_list()

        self.show_message("Board selected: " + board)

    # PIN CONFIGURATION
    def create_pin_panel(self):

        panel = QWidget()
        layout = QVBoxLayout(panel)

        heading = QLabel("PIN CONFIGURATION")
        heading.setStyleSheet(
            "font-size: 17px; font-weight: bold;"
        )

        self.pin_combo = QComboBox()
        self.pin_combo.addItem("Select Pin")

        self.function_combo = QComboBox()
        self.function_combo.addItems([
            "GPIO Input",
            "GPIO Output",
            "UART TX",
            "UART RX",
            "I2C SDA",
            "I2C SCL",
            "SPI MOSI",
            "SPI MISO",
            "SPI SCK",
            "ADC Input",
            "PWM Output"
        ])

        add_button = QPushButton("Add Pin")
        add_button.clicked.connect(self.add_pin)

        self.pin_table = QTableWidget()
        self.pin_table.setColumnCount(3)
        self.pin_table.setHorizontalHeaderLabels([
            "Pin", "Function", "Board"
        ])
        self.pin_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.pin_table.horizontalHeader().setStretchLastSection(
            True
        )

        remove_button = QPushButton("Remove Selected Pin")
        remove_button.clicked.connect(self.remove_pin)

        layout.addWidget(heading)
        layout.addWidget(QLabel("Select MCU Pin:"))
        layout.addWidget(self.pin_combo)
        layout.addWidget(QLabel("Select Pin Function:"))
        layout.addWidget(self.function_combo)
        layout.addWidget(add_button)
        layout.addWidget(QLabel("Configured Pins:"))
        layout.addWidget(self.pin_table)
        layout.addWidget(remove_button)

        self.pin_dock = QDockWidget(
            "Pin Configuration", self
        )
        self.pin_dock.setWidget(panel)
        self.pin_dock.setMinimumWidth(280)

        self.addDockWidget(
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.pin_dock
        )

    def update_pin_list(self):

        self.pin_combo.clear()
        self.pin_combo.addItem("Select Pin")

        if self.selected_board == "STM32F103C8T6":
            pins = (
                [f"PA{i}" for i in range(16)] +
                [f"PB{i}" for i in range(16)] +
                ["PC13", "PC14", "PC15"]
            )

        elif self.selected_board == "Arduino Uno":
            pins = (
                [f"D{i}" for i in range(14)] +
                [f"A{i}" for i in range(6)]
            )

        elif self.selected_board == "NXP S32K144":
            pins = (
                [f"PTA{i}" for i in range(16)] +
                [f"PTB{i}" for i in range(16)] +
                [f"PTC{i}" for i in range(16)] +
                [f"PTD{i}" for i in range(16)] +
                [f"PTE{i}" for i in range(16)]
            )

        else:
            pins = []

        self.pin_combo.addItems(pins)

    def add_pin(self):

        if self.selected_board == "No board selected":
            QMessageBox.warning(
                self, "Board Required",
                "Please apply a board first."
            )
            return

        pin = self.pin_combo.currentText()
        function = self.function_combo.currentText()

        if pin == "Select Pin":
            QMessageBox.warning(
                self, "Pin Selection",
                "Please select a pin."
            )
            return

        for row in range(self.pin_table.rowCount()):
            item = self.pin_table.item(row, 0)

            if item and item.text() == pin:
                QMessageBox.warning(
                    self, "Duplicate Pin",
                    "This pin is already configured."
                )
                return

        row = self.pin_table.rowCount()
        self.pin_table.insertRow(row)

        self.pin_table.setItem(
            row, 0, QTableWidgetItem(pin)
        )
        self.pin_table.setItem(
            row, 1, QTableWidgetItem(function)
        )
        self.pin_table.setItem(
            row, 2, QTableWidgetItem(self.selected_board)
        )

        self.update_gpio_pin_list()
        self.show_message(pin + " added successfully")

    def remove_pin(self):

        row = self.pin_table.currentRow()

        if row < 0:
            QMessageBox.warning(
                self, "Remove Pin",
                "Select a pin from the table first."
            )
            return

        self.pin_table.removeRow(row)
        self.update_gpio_pin_list()
        self.show_message("Pin removed")

    # GPIO CONFIGURATION MODULE
    def create_gpio_panel(self):

        panel = QWidget()
        layout = QVBoxLayout(panel)

        heading = QLabel("GPIO CONFIGURATION")
        heading.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )

        layout.addWidget(heading)

        layout.addWidget(QLabel("Select Configured GPIO Pin:"))

        self.gpio_pin_combo = QComboBox()
        self.gpio_pin_combo.addItem("Select GPIO Pin")

        layout.addWidget(self.gpio_pin_combo)

        layout.addWidget(QLabel("GPIO Mode:"))

        self.gpio_mode_combo = QComboBox()
        self.gpio_mode_combo.addItems([
            "Input",
            "Output"
        ])

        layout.addWidget(self.gpio_mode_combo)

        layout.addWidget(QLabel("Pull Resistor:"))

        self.pull_combo = QComboBox()
        self.pull_combo.addItems([
            "No Pull",
            "Pull-up",
            "Pull-down"
        ])

        layout.addWidget(self.pull_combo)

        layout.addWidget(QLabel("Output State:"))

        self.output_combo = QComboBox()
        self.output_combo.addItems([
            "LOW",
            "HIGH"
        ])

        layout.addWidget(self.output_combo)

        configure_button = QPushButton(
            "Apply GPIO Configuration"
        )
        configure_button.clicked.connect(
            self.apply_gpio_configuration
        )

        layout.addWidget(configure_button)

        layout.addWidget(QLabel("GPIO Configuration Table:"))

        self.gpio_table = QTableWidget()
        self.gpio_table.setColumnCount(4)
        self.gpio_table.setHorizontalHeaderLabels([
            "Pin", "Mode", "Pull", "State"
        ])

        self.gpio_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.gpio_table.horizontalHeader().setStretchLastSection(
            True
        )

        layout.addWidget(self.gpio_table)

        remove_button = QPushButton(
            "Remove GPIO Configuration"
        )
        remove_button.clicked.connect(
            self.remove_gpio_configuration
        )

        layout.addWidget(remove_button)

        self.gpio_dock = QDockWidget(
            "GPIO Configuration", self
        )
        self.gpio_dock.setWidget(panel)
        self.gpio_dock.setMinimumWidth(300)

        self.addDockWidget(
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.gpio_dock
        )

    # UPDATE GPIO PIN OPTIONS
    def update_gpio_pin_list(self):

        self.gpio_pin_combo.clear()
        self.gpio_pin_combo.addItem("Select GPIO Pin")

        for row in range(self.pin_table.rowCount()):

            pin_item = self.pin_table.item(row, 0)
            function_item = self.pin_table.item(row, 1)

            if pin_item and function_item:
                if function_item.text() in (
                    "GPIO Input", "GPIO Output"
                ):
                    self.gpio_pin_combo.addItem(
                        pin_item.text()
                    )

    # APPLY GPIO SETTINGS
    def apply_gpio_configuration(self):

        pin = self.gpio_pin_combo.currentText()

        if pin == "Select GPIO Pin":
            QMessageBox.warning(
                self, "GPIO Configuration",
                "Please add and select a GPIO pin first."
            )
            return

        mode = self.gpio_mode_combo.currentText()
        pull = self.pull_combo.currentText()
        state = self.output_combo.currentText()

        if mode == "Input":
            state = "Not Applicable"

        # Update an existing row for the same pin
        for row in range(self.gpio_table.rowCount()):

            item = self.gpio_table.item(row, 0)

            if item and item.text() == pin:
                self.gpio_table.setItem(
                    row, 1, QTableWidgetItem(mode)
                )
                self.gpio_table.setItem(
                    row, 2, QTableWidgetItem(pull)
                )
                self.gpio_table.setItem(
                    row, 3, QTableWidgetItem(state)
                )

                self.show_message(
                    pin + " GPIO settings updated"
                )
                return

        row = self.gpio_table.rowCount()
        self.gpio_table.insertRow(row)

        values = [pin, mode, pull, state]

        for column, value in enumerate(values):
            self.gpio_table.setItem(
                row, column, QTableWidgetItem(value)
            )

        self.show_message(
            pin + " GPIO configuration applied"
        )

    # REMOVE GPIO CONFIGURATION
    def remove_gpio_configuration(self):

        row = self.gpio_table.currentRow()

        if row < 0:
            QMessageBox.warning(
                self, "GPIO Configuration",
                "Select a GPIO configuration first."
            )
            return

        self.gpio_table.removeRow(row)
        self.show_message("GPIO configuration removed")

    # NEW PROJECT
    def new_project(self):

        parent = QFileDialog.getExistingDirectory(
            self, "Select Project Location"
        )

        if not parent:
            return

        name, ok = QInputDialog.getText(
            self, "New Project", "Enter project name:"
        )

        if not ok or not name.strip():
            return

        name = name.strip()
        path = Path(parent) / name

        try:
            path.mkdir(parents=True, exist_ok=False)

            main_file = path / "main.c"

            main_file.write_text(
                '#include <stdio.h>\n\n'
                'int main(void)\n'
                '{\n'
                '    return 0;\n'
                '}\n',
                encoding="utf-8"
            )

            self.project_path = path
            self.current_file_path = main_file

            self.editor.setPlainText(
                main_file.read_text(encoding="utf-8")
            )

            self.refresh_project_tree()

            self.setWindowTitle("M8.IDE - " + name)
            self.show_message("Project created: " + name)

        except FileExistsError:
            QMessageBox.warning(
                self, "Error",
                "This project folder already exists."
            )
        except OSError as error:
            QMessageBox.critical(
                self, "Error", str(error)
            )

    # OPEN FILE
    def open_file(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Code File",
            "",
            "Code Files (*.c *.h *.cpp *.hpp *.ino *.py);;All Files (*)"
        )

        if not file_path:
            return

        try:
            path = Path(file_path)

            self.editor.setPlainText(
                path.read_text(encoding="utf-8")
            )

            self.current_file_path = path
            self.project_path = path.parent

            self.refresh_project_tree()

            self.setWindowTitle("M8.IDE - " + path.name)
            self.show_message("File opened")

        except (OSError, UnicodeError) as error:
            QMessageBox.critical(
                self, "Open Error", str(error)
            )

    # SAVE FILE
    def save_file(self):

        if self.current_file_path is None:

            file_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Code",
                "",
                "C Files (*.c);;Header Files (*.h);;C++ Files (*.cpp);;All Files (*)"
            )

            if not file_path:
                return

            self.current_file_path = Path(file_path)

        try:
            self.current_file_path.write_text(
                self.editor.toPlainText(),
                encoding="utf-8"
            )

            self.project_path = self.current_file_path.parent
            self.refresh_project_tree()

            self.show_message("File saved successfully")

        except OSError as error:
            QMessageBox.critical(
                self, "Save Error", str(error)
            )

    # PROJECT EXPLORER
    def refresh_project_tree(self):

        self.project_tree.clear()

        if self.project_path is None:
            return

        root = QTreeWidgetItem(
            self.project_tree,
            [self.project_path.name]
        )

        for path in sorted(self.project_path.iterdir()):

            if path.is_dir():
                folder = QTreeWidgetItem(
                    root, [path.name]
                )

                for child in sorted(path.iterdir()):
                    QTreeWidgetItem(
                        folder, [child.name]
                    )
            else:
                QTreeWidgetItem(root, [path.name])

        root.setExpanded(True)

    # BUILD
    def build_project(self):

        self.show_message(
            "Compiler integration is not configured yet."
        )

    # GENERATE CODE
    def generate_code(self):

        self.show_message(
            "Code generation will be added later."
        )

    # UPLOAD
    def upload_code(self):

        self.show_message(
            "Upload integration is not configured yet."
        )

    # STATUS MESSAGE
    def show_message(self, message):

        self.statusBar().showMessage(message, 5000)


# START APPLICATION
if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = M8IDE()
    window.show()

    sys.exit(app.exec())