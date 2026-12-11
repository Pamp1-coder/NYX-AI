import os
import json
import threading
import requests

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.metrics import dp

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup

# ==================================
# NYX AI CONFIGURATION
# ==================================

Window.clearcolor = (0.025, 0.025, 0.035, 1)

RED = (0.90, 0.03, 0.15, 1)
DARK = (0.05, 0.05, 0.07, 1)
PANEL = (0.10, 0.10, 0.13, 1)
WHITE = (1, 1, 1, 1)
GRAY = (0.65, 0.65, 0.70, 1)

DEFAULT_URL = "http://127.0.0.1:8081/v1/chat/completions"
DEFAULT_MODEL = "deepseek/deepseek-chat"


# ==================================
# MAIN APP
# ==================================

class NyxAI(App):

    def build(self):

        self.title = "NYX AI"

        os.makedirs(self.user_data_dir, exist_ok=True)

        self.history_file = os.path.join(
            self.user_data_dir, "history.json"
        )

        self.settings_file = os.path.join(
            self.user_data_dir, "settings.json"
        )

        self.api_url = DEFAULT_URL
        self.model = DEFAULT_MODEL
        self.api_key = ""

        self.messages = []
        self.busy = False

        self.load_settings()

        root = BoxLayout(
            orientation="vertical",
            padding=dp(10),
            spacing=dp(8)
        )

        # HEADER

        header = BoxLayout(
            size_hint_y=None,
            height=dp(55),
            spacing=dp(6)
        )

        title = Label(
            text="[b]NYX[/b] [color=#ff1744]AI[/color]",
            markup=True,
            font_size="25sp",
            halign="left"
        )

        header.add_widget(title)

        settings = Button(
            text="SETTINGS",
            size_hint_x=None,
            width=dp(95),
            background_normal="",
            background_color=RED
        )

        settings.bind(on_release=self.open_settings)
        header.add_widget(settings)

        new_chat = Button(
            text="NEW CHAT",
            size_hint_x=None,
            width=dp(90),
            background_normal="",
            background_color=PANEL
        )

        new_chat.bind(on_release=self.clear_chat)
        header.add_widget(new_chat)

        root.add_widget(header)

        # STATUS

        self.status = Label(
            text="● SYSTEM ONLINE",
            color=(0.2, 1, 0.4, 1),
            size_hint_y=None,
            height=dp(25),
            font_size="12sp"
        )

        root.add_widget(self.status)

        # CHAT

        self.scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(3)
        )

        self.chat_log = GridLayout(
            cols=1,
            spacing=dp(10),
            padding=dp(5),
            size_hint_y=None
        )

        self.chat_log.bind(
            minimum_height=self.chat_log.setter("height")
        )

        self.scroll.add_widget(self.chat_log)
        root.add_widget(self.scroll)

        # INPUT

        bottom = BoxLayout(
            size_hint_y=None,
            height=dp(55),
            spacing=dp(6)
        )

        self.input = TextInput(
            hint_text="اكتب رسالتك...",
            multiline=False,
            font_size="15sp",
            foreground_color=WHITE,
            hint_text_color=GRAY,
            background_normal="",
            background_active="",
            background_color=PANEL,
            padding=dp(12)
        )

        self.input.bind(
            on_text_validate=self.send_message
        )

        bottom.add_widget(self.input)

        self.send_btn = Button(
            text="SEND",
            size_hint_x=None,
            width=dp(85),
            background_normal="",
            background_color=RED
        )

        self.send_btn.bind(
            on_release=self.send_message
        )

        bottom.add_widget(self.send_btn)
        root.add_widget(bottom)

        # LOAD HISTORY AFTER UI CREATION

        self.load_history()

        if not self.messages:
            self.add_message(
                "Welcome to NYX AI. How can I help you?"
            )

        return root

    # ==================================
    # MESSAGE DISPLAY
    # ==================================

    def add_message(self, text, is_user=False):

        bubble = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(6),
            size_hint_y=None
        )

        bubble.bind(
            minimum_height=bubble.setter("height")
        )

        bubble.canvas.before.clear()

        with bubble.canvas.before:
            from kivy.graphics import Color, RoundedRectangle

            Color(*(PANEL if not is_user else
                    (0.15, 0.07, 0.10, 1)))

            bubble.bg = RoundedRectangle(
                pos=bubble.pos,
                size=bubble.size,
                radius=[dp(12)]
            )

        bubble.bind(
            pos=lambda obj, value:
            setattr(obj.bg, "pos", value),
            size=lambda obj, value:
            setattr(obj.bg, "size", value)
        )

        header = Label(
            text="YOU" if is_user else "NYX AI",
            color=RED,
            bold=True,
            font_size="12sp",
            size_hint_y=None,
            height=dp(22),
            halign="left"
        )

        bubble.add_widget(header)

        body = Label(
            text=str(text),
            color=WHITE,
            font_size="14sp",
            halign="left",
            valign="top",
            size_hint_y=None
        )

        body.bind(
            width=lambda obj, width:
            setattr(obj, "text_size", (width, None))
        )

        body.bind(
            texture_size=lambda obj, size:
            setattr(obj, "height", size[1] + dp(8))
        )

        bubble.add_widget(body)

        copy_btn = Button(
            text="COPY",
            size_hint=(None, None),
            size=(dp(65), dp(28)),
            background_normal="",
            background_color=RED
        )

        copy_btn.bind(
            on_release=lambda *_:
            Clipboard.copy(str(text))
        )

        bubble.add_widget(copy_btn)

        self.chat_log.add_widget(bubble)

        Clock.schedule_once(
            lambda dt:
            setattr(self.scroll, "scroll_y", 0),
            0.2
        )

    # ==================================
    # SEND MESSAGE
    # ==================================

    def send_message(self, instance=None):

        if self.busy:
            return

        text = self.input.text.strip()

        if not text:
            return

        self.input.text = ""

        self.add_message(text, True)

        self.messages.append({
            "role": "user",
            "content": text
        })

        self.save_history()

        self.busy = True
        self.send_btn.disabled = True

        self.status.text = "● THINKING..."
        self.status.color = (1, 0.6, 0.1, 1)

        threading.Thread(
            target=self.fetch_response,
            daemon=True
        ).start()

    # ==================================
    # API CONNECTION
    # ==================================

    def fetch_response(self):

        try:

            headers = {
                "Content-Type": "application/json"
            }

            if self.api_key:
                headers["Authorization"] = (
                    "Bearer " + self.api_key
                )

            payload = {
                "model": self.model,
                "messages": list(self.messages),
                "temperature": 0.7,
                "stream": False
            }

            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=90
            )

            response.raise_for_status()

            data = response.json()

            answer = data["choices"][0][
                "message"
            ]["content"]

            if isinstance(answer, list):
                answer = "\n".join(
                    str(part.get("text", part))
                    if isinstance(part, dict)
                    else str(part)
                    for part in answer
                )

            Clock.schedule_once(
                lambda dt:
                self.receive_response(str(answer))
            )

        except requests.exceptions.Timeout:
            self.report_error("Connection timed out.")

        except requests.exceptions.ConnectionError:
            self.report_error("Cannot connect to API server.")

        except requests.exceptions.HTTPError as e:
            self.report_error(
                "HTTP Error: " + str(e)
            )

        except Exception as e:
            self.report_error(str(e))

    # ==================================
    # RECEIVE RESPONSE
    # ==================================

    def receive_response(self, answer):

        self.messages.append({
            "role": "assistant",
            "content": answer
        })

        self.add_message(answer)
        self.save_history()
        self.finish_request()

    def report_error(self, error):

        Clock.schedule_once(
            lambda dt:
            self.receive_error(error)
        )

    def receive_error(self, error):

        self.add_message("ERROR: " + error)
        self.finish_request()

    def finish_request(self):

        self.busy = False
        self.send_btn.disabled = False

        self.status.text = "● SYSTEM ONLINE"
        self.status.color = (0.2, 1, 0.4, 1)

    # ==================================
    # SETTINGS
    # ==================================

    def open_settings(self, instance):

        panel = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(10)
        )

        url = TextInput(
            text=self.api_url,
            hint_text="API URL",
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )

        model = TextInput(
            text=self.model,
            hint_text="MODEL",
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )

        key = TextInput(
            text=self.api_key,
            hint_text="API KEY",
            password=True,
            multiline=False,
            size_hint_y=None,
            height=dp(45)
        )

        panel.add_widget(Label(text="API URL"))
        panel.add_widget(url)

        panel.add_widget(Label(text="MODEL"))
        panel.add_widget(model)

        panel.add_widget(Label(text="API KEY"))
        panel.add_widget(key)

        popup = Popup(
            title="NYX AI SETTINGS",
            content=panel,
            size_hint=(0.92, 0.75)
        )

        save = Button(
            text="SAVE",
            size_hint_y=None,
            height=dp(45),
            background_normal="",
            background_color=RED
        )

        def save_settings(*args):

            self.api_url = url.text.strip()
            self.model = model.text.strip()
            self.api_key = key.text.strip()

            self.store_settings()
            popup.dismiss()

        save.bind(on_release=save_settings)
        panel.add_widget(save)

        popup.open()

    # ==================================
    # SAVE SETTINGS
    # ==================================

    def store_settings(self):

        data = {
            "api_url": self.api_url,
            "model": self.model
        }

        with open(
            self.settings_file, "w"
        ) as f:
            json.dump(data, f)

    def load_settings(self):

        try:
            with open(
                self.settings_file, "r"
            ) as f:
                data = json.load(f)

            self.api_url = data.get(
                "api_url", DEFAULT_URL
            )

            self.model = data.get(
                "model", DEFAULT_MODEL
            )

        except Exception:
            pass

    # ==================================
    # CHAT HISTORY
    # ==================================

    def save_history(self):

        try:
            with open(
                self.history_file, "w",
                encoding="utf-8"
            ) as f:
                json.dump(
                    self.messages,
                    f,
                    ensure_ascii=False,
                    indent=2
                )

        except Exception:
            pass

    def load_history(self):

        try:
            with open(
                self.history_file, "r",
                encoding="utf-8"
            ) as f:

                self.messages = json.load(f)

            for msg in self.messages:

                if msg["role"] in (
                    "user", "assistant"
                ):

                    self.add_message(
                        msg["content"],
                        msg["role"] == "user"
                    )

        except Exception:
            self.messages = []

    # ==================================
    # NEW CHAT
    # ==================================

    def clear_chat(self, instance):

        if self.busy:
            return

        self.messages = []
        self.chat_log.clear_widgets()
        self.save_history()

        self.add_message(
            "New conversation started."
        )


if __name__ == "__main__":
    NyxAI().run()
