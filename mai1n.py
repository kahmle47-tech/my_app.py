import json
import threading
import urllib.request
import http.cookiejar

from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput


DEFAULT_SERVER = "http://192.168.100.3:5000"
GOLD = (0.84, 0.68, 0.38, 1)
BLACK = (0.05, 0.05, 0.05, 1)
PANEL = (0.11, 0.11, 0.11, 1)


def api_request(base_url, path, payload=None):
    url = base_url.rstrip("/") + path
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    request = urllib.request.Request(url, data=data, headers=headers)
    opener = getattr(api_request, "_opener", None)
    if opener is None:
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        api_request._opener = opener
    with opener.open(request, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))


class Header(BoxLayout):
    def __init__(self, title, subtitle="", **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(70), **kwargs)
        self.padding = dp(12)
        self.spacing = dp(10)
        logo = Label(
            text="N",
            size_hint=(None, None),
            size=(dp(46), dp(46)),
            color=GOLD,
            font_size=dp(28),
        )
        self.add_widget(logo)
        self.add_widget(
            Label(
                text=f"[b]{title}[/b]\n[color=cead67]{subtitle}[/color]",
                markup=True,
                halign="left",
                valign="middle",
            )
        )


class KulshiApp(App):
    def build(self):
        Window.clearcolor = BLACK
        self.server_url = DEFAULT_SERVER
        self.role = None
        self.username = None
        self.menu_items = []
        self.selected_table = "1"
        self.basket = {}
        self.root_layout = BoxLayout(orientation="vertical")
        self.show_login()
        return self.root_layout

    def clear(self):
        self.root_layout.clear_widgets()

    def show_login(self):
        self.clear()
        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            padding=dp(24),
            size_hint=(0.90, None),
            height=dp(390),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        layout.add_widget(Header("كوفي كلشي وكلاشي", "نوارجيل كوفي"))
        layout.add_widget(Label(text="Username", size_hint_y=None, height=dp(26), color=GOLD))
        self.username_input = TextInput(
            multiline=False,
            size_hint_y=None,
            height=dp(48),
            background_color=PANEL,
            foreground_color=(1, 1, 1, 1),
        )
        layout.add_widget(self.username_input)
        layout.add_widget(Label(text="Password", size_hint_y=None, height=dp(26), color=GOLD))
        self.password_input = TextInput(
            password=True,
            multiline=False,
            size_hint_y=None,
            height=dp(48),
            background_color=PANEL,
            foreground_color=(1, 1, 1, 1),
        )
        layout.add_widget(self.password_input)
        layout.add_widget(Label(text="Server", size_hint_y=None, height=dp(26), color=GOLD))
        self.server_input = TextInput(
            text=self.server_url,
            multiline=False,
            size_hint_y=None,
            height=dp(48),
            background_color=PANEL,
            foreground_color=(1, 1, 1, 1),
        )
        layout.add_widget(self.server_input)
        login_button = Button(text="SIGN IN", size_hint_y=None, height=dp(52), background_color=GOLD)
        login_button.bind(on_press=self.login)
        layout.add_widget(login_button)
        self.status_label = Label(text="", size_hint_y=None, height=dp(30), color=(1, 0.7, 0.7, 1))
        layout.add_widget(self.status_label)
        self.root_layout.add_widget(layout)

    def login(self, _instance):
        self.server_url = self.server_input.text.strip()
        username = self.username_input.text.strip()
        password = self.password_input.text

        def run():
            try:
                data = api_request(
                    self.server_url,
                    "/api/login",
                    {"username": username, "password": password},
                )
                Clock.schedule_once(lambda _dt: self.open_dashboard(data), 0)
            except Exception as exc:
                mainthread(lambda: setattr(self.status_label, "text", str(exc)))

        threading.Thread(target=run, daemon=True).start()

    def open_dashboard(self, login_data):
        self.username = login_data["username"]
        self.role = login_data["role"]
        self.clear()
        self.root_layout.add_widget(Header("كوفي كلشي وكلاشي", "نوارجيل كوفي"))

        header = BoxLayout(size_hint_y=None, height=dp(48), padding=(dp(12), 0))
        header.add_widget(
            Label(
                text=f"{self.username} · {self.role}",
                halign="left",
                valign="middle",
            )
        )
        logout = Button(text="SIGN OUT", size_hint=(None, None), size=(dp(110), dp(40)))
        logout.bind(on_press=lambda _button: self.show_login())
        header.add_widget(logout)
        self.root_layout.add_widget(header)

        controls = BoxLayout(size_hint_y=None, height=dp(58), padding=dp(8), spacing=dp(8))
        controls.add_widget(Label(text="TABLE", size_hint_x=None, width=dp(60)))
        table = Spinner(
            text="1",
            values=[str(number) for number in range(1, 31)],
            size_hint_x=None,
            width=dp(100),
        )
        table.bind(text=lambda _spinner, value: setattr(self, "selected_table", value))
        controls.add_widget(table)

        if self.role in ("captain", "admin"):
            send = Button(text="SEND TO CASHIER", background_color=GOLD)
            send.bind(on_press=lambda _button: self.send_order())
            controls.add_widget(send)
        else:
            refresh = Button(text="REFRESH ORDERS")
            refresh.bind(on_press=lambda _button: self.load_orders())
            controls.add_widget(refresh)
        self.root_layout.add_widget(controls)

        tabs = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(6), padding=dp(8))
        for name in ("All", "Nargila", "Drinks", "PlayStation"):
            button = Button(text=name)
            button.bind(on_press=lambda instance, category=name: self.load_menu(category))
            tabs.add_widget(button)
        self.root_layout.add_widget(tabs)

        self.content_scroll = ScrollView()
        self.content = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        self.content.bind(minimum_height=self.content.setter("height"))
        self.content_scroll.add_widget(self.content)
        self.root_layout.add_widget(self.content_scroll)

        threading.Thread(target=self.fetch_menu, daemon=True).start()

    def fetch_menu(self):
        try:
            data = api_request(self.server_url, "/api/dashboard")
            self.menu_items = data["items"]
            Clock.schedule_once(lambda _dt: self.load_menu("All"), 0)
            if self.role in ("cashier", "admin"):
                Clock.schedule_once(lambda _dt: self.load_orders(), 0)
        except Exception as exc:
            Clock.schedule_once(lambda _dt: self.show_error(str(exc)), 0)

    def show_error(self, message):
        self.content.clear_widgets()
        self.content.add_widget(
            Label(
                text=message,
                size_hint_y=None,
                height=dp(60),
                color=(1, 0.6, 0.6, 1),
            )
        )

    def load_menu(self, category):
        self.content.clear_widgets()
        filtered = self.menu_items if category == "All" else [
            item for item in self.menu_items if item["category"] == category
        ]
        for item in filtered:
            row = BoxLayout(size_hint_y=None, height=dp(76), spacing=dp(8))
            row.add_widget(
                Label(
                    text=f"[b]{item['name']}[/b]\n{item['price']:,.0f} IQD",
                    markup=True,
                    halign="left",
                    valign="middle",
                )
            )
            add_button = Button(
                text="ADD",
                size_hint_x=None,
                width=dp(90),
                background_color=GOLD,
            )
            add_button.bind(on_press=lambda _button, menu_item=item: self.add_item(menu_item))
            row.add_widget(add_button)
            self.content.add_widget(row)

    def add_item(self, item):
        self.basket[str(item["id"])] = item
        total = sum(int(menu_item["price"]) for menu_item in self.basket.values())
        self.show_notice(f"{item['name']} added · {total:,} IQD")

    def show_notice(self, message):
        def run(_dt):
            if hasattr(self, "content"):
                notice = Label(
                    text=message,
                    size_hint_y=None,
                    height=dp(40),
                    color=(0.94, 0.84, 0.61, 1),
                )
                self.content.add_widget(notice, index=len(self.content.children))

        Clock.schedule_once(run, 0)

    def send_order(self, _instance=None):
        if not self.basket:
            self.show_notice("Add at least one item")
            return

        payload = {
            "table_id": int(self.selected_table),
            "item_ids": [int(item_id) for item_id in self.basket],
        }

        def run():
            try:
                data = api_request(self.server_url, "/api/orders", payload)
                self.basket.clear()
                mainthread(lambda: self.show_notice(
                    f"Order #{data['order_id']} sent · {data['total']:,.0f} IQD"
                ))
            except Exception as exc:
                mainthread(lambda: self.show_notice(str(exc)))

        threading.Thread(target=run, daemon=True).start()

    def load_orders(self, _instance=None):
        def run():
            try:
                orders = api_request(self.server_url, "/api/orders")
                Clock.schedule_once(lambda _dt: self.render_orders(orders), 0)
            except Exception as exc:
                Clock.schedule_once(lambda _dt: self.show_error(str(exc)), 0)

        threading.Thread(target=run, daemon=True).start()

    def render_orders(self, orders):
        self.content.clear_widgets()
        if not orders:
            self.content.add_widget(Label(text="No orders", size_hint_y=None, height=dp(60)))
            return
        for order in orders:
            row = BoxLayout(size_hint_y=None, height=dp(110), padding=dp(4), spacing=dp(6))
            row.add_widget(
                Label(
                    text=(
                        f"[b]Table {order['table_id']} · #{order['id']}[/b]\n"
                        f"{order['items']}\n"
                        f"{order['status']} · {order['total']:,.0f} IQD"
                    ),
                    markup=True,
                    halign="left",
                    valign="middle",
                )
            )
            ready = Button(
                text="READY",
                size_hint_x=None,
                width=dp(90),
                background_color=(0.25, 0.65, 0.38, 1),
            )
            ready.bind(
                on_press=lambda _button, order_id=order["id"]: self.update_order(order_id, "Ready")
            )
            row.add_widget(ready)
            self.content.add_widget(row)

    def update_order(self, order_id, status):
        def run():
            try:
                api_request(
                    self.server_url,
                    f"/api/orders/{order_id}/status",
                    {"status": status},
                )
                self.load_orders()
            except Exception as exc:
                mainthread(lambda: self.show_notice(str(exc)))

        threading.Thread(target=run, daemon=True).start()


if __name__ == "__main__":
    KulshiApp().run()
