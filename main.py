# -*- coding: utf-8 -*-
"""
تطبيق محادثة عبر الشبكة المحلية (UDP) بواجهة Kivy عصرية.
يعمل بنفس الكود على Windows و Android.
"""

import os
import socket
import threading

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.widget import Widget
from kivy.uix.image import Image

# دعم اختياري لتشكيل النصوص العربية (التواصل والاتجاه الصحيح)
try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    def rtl(text):
        return get_display(arabic_reshaper.reshape(text))
except ImportError:
    def rtl(text):
        return text


# ---------------------- ألوان الثيم (متناسقة مع شعار البرق: أسود + أصفر كهربائي) ----------------------
BG_COLOR = (0.0, 0.0, 0.0, 1)
BAR_COLOR = (0.08, 0.08, 0.09, 1)
SENT_COLOR = (1.0, 0.80, 0.0, 1)
RECEIVED_COLOR = (0.16, 0.16, 0.18, 1)
ACCENT_COLOR = (1.0, 0.80, 0.0, 1)
TEXT_COLOR = (0.95, 0.95, 0.95, 1)
MUTED_COLOR = (0.55, 0.58, 0.65, 1)
SENT_TEXT_COLOR = (0.05, 0.05, 0.05, 1)

RECV_PORT = 6001
SEND_PORT = 6000


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except OSError:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


class RoundedButton(Button):
    """زر بحواف دائرية وخلفية ملونة بدل المظهر الافتراضي."""

    def __init__(self, bg_color=ACCENT_COLOR, **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        self.color = (0.05, 0.05, 0.05, 1)
        self.bold = True
        with self.canvas.before:
            Color(*bg_color)
            self._rect = RoundedRectangle(radius=[dp(12)])
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *args):
        self._rect.pos = self.pos
        self._rect.size = self.size


class Bubble(BoxLayout):
    """فقاعة رسالة محادثة (مرسلة لليمين، مستقبَلة لليسار)."""

    def __init__(self, text, sent, **kwargs):
        super().__init__(size_hint_y=None, **kwargs)
        self.orientation = "horizontal"
        self.height = dp(46)

        spacer = Widget(size_hint_x=0.18)
        label = Label(
            text=rtl(text),
            color=(SENT_TEXT_COLOR if sent else (1, 1, 1, 1)),
            font_size=dp(15),
            halign="center",
            valign="middle",
            size_hint=(None, None),
            padding=(dp(14), dp(10)),
        )
        label.bind(texture_size=self._on_texture_size)
        self._label = label

        with label.canvas.before:
            Color(*(SENT_COLOR if sent else RECEIVED_COLOR))
            self._rect = RoundedRectangle(radius=[dp(16)])
        label.bind(pos=self._update_rect, size=self._update_rect)

        if sent:
            self.add_widget(spacer)
            self.add_widget(label)
        else:
            self.add_widget(label)
            self.add_widget(spacer)

    def _on_texture_size(self, instance, value):
        max_w = dp(260)
        instance.text_size = (max_w - dp(28), None)
        instance.size = (min(value[0] + dp(28), max_w), value[1] + dp(20))
        self.height = instance.height

    def _update_rect(self, instance, value):
        self._rect.pos = instance.pos
        self._rect.size = instance.size


class ConnectScreen(BoxLayout):
    """شاشة إدخال عنوان الجهاز الهدف قبل بدء المحادثة."""

    def __init__(self, on_connect, **kwargs):
        super().__init__(orientation="vertical", padding=dp(24), spacing=dp(16), **kwargs)
        self.on_connect = on_connect

        with self.canvas.before:
            Color(*BG_COLOR)
            self._bg_rect = RoundedRectangle()
        self.bind(pos=self._update_bg, size=self._update_bg)

        logo = Image(
            source="app_logo.png",
            size_hint=(None, None),
            size=(dp(96), dp(96)),
            pos_hint={"center_x": 0.5},
        )

        title = Label(
            text=rtl("محادثة الشبكة المحلية"),
            font_size=dp(24),
            bold=True,
            color=TEXT_COLOR,
            size_hint_y=None,
            height=dp(50),
        )

        self.local_ip = get_local_ip()
        ip_label = Label(
            text=rtl(f"عنوان جهازك: {self.local_ip}"),
            color=MUTED_COLOR,
            font_size=dp(14),
            size_hint_y=None,
            height=dp(30),
        )

        self.target_input = TextInput(
            hint_text=rtl("أدخل عنوان IP الهدف"),
            multiline=False,
            size_hint_y=None,
            height=dp(48),
            background_color=BAR_COLOR,
            foreground_color=TEXT_COLOR,
            cursor_color=(1, 1, 1, 1),
            padding=(dp(12), dp(12)),
        )

        connect_btn = RoundedButton(text=rtl("بدء المحادثة"), size_hint_y=None, height=dp(50))
        connect_btn.bind(on_release=self._connect)

        self.status = Label(
            text="",
            color=(1, 0.45, 0.45, 1),
            font_size=dp(13),
            size_hint_y=None,
            height=dp(24),
        )

        self.add_widget(logo)
        self.add_widget(title)
        self.add_widget(ip_label)
        self.add_widget(self.target_input)
        self.add_widget(connect_btn)
        self.add_widget(self.status)
        self.add_widget(Widget())

    def _update_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    def _connect(self, *args):
        target_ip = self.target_input.text.strip()
        if not target_ip:
            self.status.text = rtl("الرجاء إدخال عنوان IP صحيح")
            return
        self.on_connect(self.local_ip, target_ip)


class ChatScreen(BoxLayout):
    """شاشة المحادثة الفعلية."""

    def __init__(self, local_ip, target_ip, **kwargs):
        super().__init__(orientation="vertical", **kwargs)
        self.local_ip = local_ip
        self.target_ip = target_ip
        self._stop = False

        with self.canvas.before:
            Color(*BG_COLOR)
            self._bg_rect = RoundedRectangle()
        self.bind(pos=self._update_bg, size=self._update_bg)

        # الشريط العلوي
        bar = BoxLayout(size_hint_y=None, height=dp(56), padding=(dp(16), 0), spacing=dp(10))
        with bar.canvas.before:
            Color(*BAR_COLOR)
            self._bar_rect = RoundedRectangle()
        bar.bind(pos=self._update_bar, size=self._update_bar)
        bar_logo = Image(
            source="app_logo.png",
            size_hint=(None, None),
            size=(dp(32), dp(32)),
        )
        bar.add_widget(bar_logo)
        bar.add_widget(Label(
            text=rtl(f"متصل بـ {target_ip}"),
            color=TEXT_COLOR,
            font_size=dp(17),
            bold=True,
        ))

        # منطقة الرسائل القابلة للتمرير
        self.messages_box = BoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(6), padding=(0, dp(10))
        )
        self.messages_box.bind(minimum_height=self.messages_box.setter("height"))
        self.scroll = ScrollView(do_scroll_x=False)
        self.scroll.add_widget(self.messages_box)

        # شريط الإدخال السفلي
        input_bar = BoxLayout(size_hint_y=None, height=dp(60), padding=dp(10), spacing=dp(8))
        self.msg_input = TextInput(
            hint_text=rtl("اكتب رسالة..."),
            multiline=False,
            background_color=BAR_COLOR,
            foreground_color=TEXT_COLOR,
            cursor_color=(1, 1, 1, 1),
            padding=(dp(12), dp(14)),
        )
        self.msg_input.bind(on_text_validate=self._send)
        send_btn = RoundedButton(text=rtl("إرسال"), size_hint_x=None, width=dp(80))
        send_btn.bind(on_release=self._send)
        input_bar.add_widget(self.msg_input)
        input_bar.add_widget(send_btn)

        self.add_widget(bar)
        self.add_widget(self.scroll)
        self.add_widget(input_bar)

        # السوكيت والاستماع في خيط منفصل
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind((self.local_ip, RECV_PORT))
        threading.Thread(target=self._listen, daemon=True).start()

        # ملف السجل (مكان آمن يعمل على Windows و Android)
        app = App.get_running_app()
        self.log_path = os.path.join(app.user_data_dir, "messa.txt")

    def _update_bg(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size

    def _update_bar(self, instance, *args):
        self._bar_rect.pos = instance.pos
        self._bar_rect.size = instance.size

    def _listen(self):
        while not self._stop:
            try:
                data, addr = self.sock.recvfrom(1024)
            except OSError:
                break
            text = data.decode(errors="ignore")
            Clock.schedule_once(lambda dt, t=text: self._add_message(t, sent=False))
            self._log(f"[{addr}] : [{text}]")

    def _send(self, *args):
        text = self.msg_input.text.strip()
        if not text:
            return
        self.sock.sendto(text.encode(), (self.target_ip, SEND_PORT))
        self._add_message(text, sent=True)
        self._log(f"[{self.local_ip}] : [{text}]")
        self.msg_input.text = ""

    def _add_message(self, text, sent):
        self.messages_box.add_widget(Bubble(text=text, sent=sent))
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0))

    def _log(self, line):
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass

    def stop(self):
        self._stop = True
        try:
            self.sock.close()
        except OSError:
            pass


class ChatApp(App):
    def build(self):
        Window.clearcolor = BG_COLOR
        self.root_box = BoxLayout()
        self.connect_screen = ConnectScreen(on_connect=self._start_chat)
        self.root_box.add_widget(self.connect_screen)
        return self.root_box

    def _start_chat(self, local_ip, target_ip):
        self.root_box.clear_widgets()
        self.chat_screen = ChatScreen(local_ip, target_ip)
        self.root_box.add_widget(self.chat_screen)

    def on_stop(self):
        if hasattr(self, "chat_screen"):
            self.chat_screen.stop()


if __name__ == "__main__":
    ChatApp().run()
