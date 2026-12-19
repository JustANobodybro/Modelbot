
import sys
import json
import shutil
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QPushButton, QListWidget, QPlainTextEdit,
    QLabel, QTabWidget, QCheckBox, QLineEdit,
    QFileDialog, QMessageBox, QSplitter
)

BASE = Path(__file__).parent
INPUT = BASE / "models" / "input"
OUTPUT = BASE / "output" / "modified"
SCRIPTS = BASE / "scripts"
CONFIG = BASE / "config.json"

SCRIPT_TYPES = ["Script", "LocalScript", "ModuleScript"]


class ModelBot(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("ModelBot | Roblox Model Manager")
        self.resize(1050, 700)

        for folder in (INPUT, OUTPUT, SCRIPTS):
            folder.mkdir(parents=True, exist_ok=True)

        self.models = []
        self.editors = {}
        self.enabled = {}

        self.build_ui()
        self.load_config()
        self.refresh_models()

    def build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        title = QLabel("MODELBOT")
        title.setStyleSheet(
            "font-size:26px;font-weight:bold;color:#55aaff"
        )
        layout.addWidget(title)

        splitter = QSplitter(Qt.Horizontal)

        left = QWidget()
        left_layout = QVBoxLayout(left)

        left_layout.addWidget(QLabel("Model Queue"))

        self.model_list = QListWidget()
        left_layout.addWidget(self.model_list)

        import_btn = QPushButton("Import RBXM")
        import_btn.clicked.connect(self.import_models)
        left_layout.addWidget(import_btn)

        remove_btn = QPushButton("Remove Selected")
        remove_btn.clicked.connect(self.remove_model)
        left_layout.addWidget(remove_btn)

        splitter.addWidget(left)

        right = QWidget()
        right_layout = QVBoxLayout(right)

        right_layout.addWidget(QLabel("Script Configuration"))

        self.tabs = QTabWidget()

        for script_type in SCRIPT_TYPES:
            page = QWidget()
            page_layout = QVBoxLayout(page)

            checkbox = QCheckBox(f"Enable {script_type}")
            editor = QPlainTextEdit()
            editor.setPlaceholderText(
                f"Enter {script_type} source code..."
            )

            self.enabled[script_type] = checkbox
            self.editors[script_type] = editor

            page_layout.addWidget(checkbox)
            page_layout.addWidget(editor)

            self.tabs.addTab(page, script_type)

        right_layout.addWidget(self.tabs)
        splitter.addWidget(right)

        layout.addWidget(splitter)

        self.model_name = QLineEdit()
        self.model_name.setPlaceholderText("Model name")

        self.description = QLineEdit()
        self.description.setPlaceholderText("Model description")

        layout.addWidget(self.model_name)
        layout.addWidget(self.description)

        buttons = QHBoxLayout()

        prepare = QPushButton("Prepare Models")
        prepare.clicked.connect(self.prepare_models)

        save = QPushButton("Save Configuration")
        save.clicked.connect(self.save_config)

        buttons.addWidget(prepare)
        buttons.addWidget(save)

        layout.addLayout(buttons)

        self.status = QLabel("Ready")
        layout.addWidget(self.status)

    def refresh_models(self):
        self.model_list.clear()

        self.models = sorted(INPUT.glob("*.rbxm"))

        for model in self.models:
            self.model_list.addItem(model.name)

        self.status.setText(f"{len(self.models)} models loaded")

    def import_models(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Import Roblox Models",
            "",
            "Roblox Models (*.rbxm)"
        )

        for file in files:
            source = Path(file)
            destination = INPUT / source.name

            if source.resolve() != destination.resolve():
                shutil.copy2(source, destination)

        self.refresh_models()

    def remove_model(self):
        row = self.model_list.currentRow()

        if row < 0:
            return

        model = self.models[row]

        if model.exists():
            model.unlink()

        self.refresh_models()

    def save_config(self):
        data = {
            "model_name": self.model_name.text(),
            "description": self.description.text(),
            "scripts": {
                name: {
                    "enabled": self.enabled[name].isChecked(),
                    "source": self.editors[name].toPlainText()
                }
                for name in SCRIPT_TYPES
            }
        }

        CONFIG.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

        for name in SCRIPT_TYPES:
            script_file = SCRIPTS / f"{name}.lua"
            script_file.write_text(
                self.editors[name].toPlainText(),
                encoding="utf-8"
            )

        self.status.setText("Configuration saved")

    def load_config(self):
        if not CONFIG.exists():
            return

        try:
            data = json.loads(CONFIG.read_text(encoding="utf-8"))

            self.model_name.setText(data.get("model_name", ""))
            self.description.setText(data.get("description", ""))

            for name in SCRIPT_TYPES:
                item = data.get("scripts", {}).get(name, {})

                self.enabled[name].setChecked(
                    item.get("enabled", False)
                )

                self.editors[name].setPlainText(
                    item.get("source", "")
                )

        except (json.JSONDecodeError, OSError) as error:
            QMessageBox.warning(
                self, "Configuration Error", str(error)
            )

    def prepare_models(self):
        if not self.models:
            QMessageBox.warning(
                self, "Empty Queue", "Import RBXM files first."
            )
            return

        self.save_config()

        selected = [
            name for name in SCRIPT_TYPES
            if self.enabled[name].isChecked()
        ]

        manifest = {
            "models": [
                {
                    "source": str(model),
                    "output": str(OUTPUT / model.name),
                    "name": self.model_name.text() or model.stem,
                    "description": self.description.text(),
                    "selected_scripts": selected
                }
                for model in self.models
            ]
        }

        manifest_path = OUTPUT / "batch_manifest.json"

        manifest_path.write_text(
            json.dumps(manifest, indent=4),
            encoding="utf-8"
        )

        self.status.setText(
            f"Prepared {len(self.models)} models"
        )

        QMessageBox.information(
            self,
            "Batch Prepared",
            f"Manifest saved to:\n{manifest_path}\n\n"
            "Binary model modification and publishing "
            "are not implemented yet."
        )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ModelBot()
    window.show()
    sys.exit(app.exec())
