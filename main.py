
import os
import sys
import json
import shutil
from pathlib import Path

from kivy.app import App
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.checkbox import CheckBox
from kivy.uix.scrollview import ScrollView
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.uix.popup import Popup
from kivy.utils import platform

BASE = Path(__file__).parent
INPUT = BASE / "models" / "input"
OUTPUT = BASE / "output"
SCRIPTS = BASE / "scripts"
CONFIG = BASE / "config.json"

SCRIPT_TYPES = ["Script", "LocalScript", "ModuleScript"]


class ModelBot(App):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        # Saved script data
        self.script_enabled = {}
        self.script_sources = {}

        # UI widgets
        self.script_toggles = {}
        self.script_editors = {}

        self.models = []
        self.saved_name = ""
        self.saved_description = ""

        self.load_config()

    def build(self):
        self.title = "ModelBot"

        for folder in (INPUT, OUTPUT, SCRIPTS):
            folder.mkdir(parents=True, exist_ok=True)

        root = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(8)
        )

        title = Label(
            text="[b]MODELBOT[/b]",
            markup=True,
            font_size="26sp",
            size_hint_y=None,
            height=dp(50)
        )
        root.add_widget(title)

        self.status = Label(
            text="Ready",
            size_hint_y=None,
            height=dp(35)
        )
        root.add_widget(self.status)

        self.model_list = GridLayout(
            cols=1,
            spacing=dp(5),
            size_hint_y=None
        )

        self.model_list.bind(
            minimum_height=self.model_list.setter("height")
        )

        scroll = ScrollView(size_hint_y=0.3)
        scroll.add_widget(self.model_list)
        root.add_widget(scroll)

        controls = BoxLayout(
            size_hint_y=None,
            height=dp(45),
            spacing=dp(6)
        )

        self.add_button(controls, "Import", self.import_models)
        self.add_button(controls, "Remove Last", self.remove_model)
        self.add_button(controls, "Refresh", self.refresh_models)

        root.add_widget(controls)

        self.tabs = TabbedPanel(
            do_default_tab=False,
            size_hint_y=0.55
        )

        for script_type in SCRIPT_TYPES:
            tab = TabbedPanelItem(text=script_type)

            content = BoxLayout(
                orientation="vertical",
                padding=dp(5),
                spacing=dp(5)
            )

            toggle_label = Label(
                text=f"Enable {script_type}",
                size_hint_y=None,
                height=dp(35)
            )

            toggle = CheckBox(
                active=self.script_enabled.get(script_type, False),
                size_hint_y=None,
                height=dp(40)
            )

            toggle.bind(
                active=lambda instance, value, name=script_type:
                self.set_enabled(name, value)
            )

            editor = TextInput(
                text=self.script_sources.get(script_type, ""),
                multiline=True,
                size_hint_y=1,
                hint_text=f"Enter {script_type} code..."
            )

            editor.bind(
                text=lambda instance, value, name=script_type:
                self.set_source(name, value)
            )

            self.script_toggles[script_type] = toggle
            self.script_editors[script_type] = editor

            content.add_widget(toggle_label)
            content.add_widget(toggle)
            content.add_widget(editor)

            tab.add_widget(content)
            self.tabs.add_widget(tab)

        root.add_widget(self.tabs)

        self.model_name = TextInput(
            hint_text="Model name",
            text=self.saved_name,
            multiline=False,
            size_hint_y=None,
            height=dp(42)
        )

        self.description = TextInput(
            hint_text="Model description",
            text=self.saved_description,
            multiline=False,
            size_hint_y=None,
            height=dp(42)
        )

        root.add_widget(self.model_name)
        root.add_widget(self.description)

        bottom = BoxLayout(
            size_hint_y=None,
            height=dp(48),
            spacing=dp(6)
        )

        self.add_button(bottom, "Save Config", self.save_config)
        self.add_button(bottom, "Prepare Batch", self.prepare_batch)

        root.add_widget(bottom)

        self.refresh_models()

        return root

    def add_button(self, parent, text, callback):
        button = Button(
            text=text,
            size_hint_x=1
        )
        button.bind(on_release=callback)
        parent.add_widget(button)

    def set_enabled(self, name, value):
        self.script_enabled[name] = value

    def set_source(self, name, value):
        self.script_sources[name] = value

    def refresh_models(self, *args):
        self.models = list(INPUT.glob("*.rbxm"))

        self.model_list.clear_widgets()

        for model in self.models:
            label = Label(
                text=model.name,
                size_hint_y=None,
                height=dp(35)
            )
            self.model_list.add_widget(label)

        self.status.text = f"{len(self.models)} models loaded"

    def import_models(self, *args):
        if platform == "android":
            self.show_message(
                "Android file access",
                "Place RBXM files in:\n"
                f"{INPUT}\n\n"
                "Then press Refresh."
            )
            return

        try:
            from tkinter import Tk, filedialog

            window = Tk()
            window.withdraw()

            files = filedialog.askopenfilenames(
                filetypes=[("Roblox Models", "*.rbxm")]
            )

            window.destroy()

            for file in files:
                source = Path(file)
                destination = INPUT / source.name

                if source.resolve() != destination.resolve():
                    shutil.copy2(source, destination)

            self.refresh_models()

        except Exception as error:
            self.show_message("Import Error", str(error))

    def remove_model(self, *args):
        if not self.models:
            self.show_message("Models", "No models available.")
            return

        model = self.models[-1]

        try:
            model.unlink()
            self.refresh_models()

        except OSError as error:
            self.show_message("Remove Error", str(error))

    def save_config(self, *args):
        data = {
            "model_name": self.model_name.text,
            "description": self.description.text,
            "scripts": {}
        }

        for name in SCRIPT_TYPES:
            source = self.script_sources.get(name, "")
            enabled = self.script_enabled.get(name, False)

            data["scripts"][name] = {
                "enabled": bool(enabled),
                "source": source
            }

            (SCRIPTS / f"{name}.lua").write_text(
                source,
                encoding="utf-8"
            )

        CONFIG.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

        self.status.text = "Configuration saved"

    def load_config(self):
        if not CONFIG.exists():
            return

        try:
            data = json.loads(
                CONFIG.read_text(encoding="utf-8")
            )

            self.saved_name = data.get("model_name", "")
            self.saved_description = data.get("description", "")

            scripts = data.get("scripts", {})

            for name in SCRIPT_TYPES:
                item = scripts.get(name, {})

                self.script_enabled[name] = item.get(
                    "enabled", False
                )

                self.script_sources[name] = item.get(
                    "source", ""
                )

        except (OSError, json.JSONDecodeError):
            self.saved_name = ""
            self.saved_description = ""
            self.script_enabled = {}
            self.script_sources = {}

    def prepare_batch(self, *args):
        if not self.models:
            self.show_message(
                "Empty Queue",
                "Import some RBXM models first."
            )
            return

        self.save_config()

        manifest = {
            "models": []
        }

        for model in self.models:
            selected = [
                name for name in SCRIPT_TYPES
                if self.script_enabled.get(name, False)
            ]

            manifest["models"].append({
                "source": str(model),
                "name": self.model_name.text or model.stem,
                "description": self.description.text,
                "selected_scripts": selected
            })

        path = OUTPUT / "batch_manifest.json"

        path.write_text(
            json.dumps(manifest, indent=4),
            encoding="utf-8"
        )

        self.status.text = f"Prepared {len(self.models)} models"

        self.show_message(
            "Batch Prepared",
            f"Manifest saved:\n{path}\n\n"
            "RBXM modification and Roblox publishing "
            "are not implemented yet."
        )

    def show_message(self, title, message):
        popup = Popup(
            title=title,
            content=Label(
                text=message,
                halign="center"
            ),
            size_hint=(0.85, 0.4)
        )
        popup.open()


if __name__ == "__main__":
    ModelBot().run()
