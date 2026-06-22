"""
天気痛マネジメントアプリ - GUI版
気圧監視の起動・停止をGUIで制御
"""
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import subprocess
import psutil
import config
from datetime import datetime
import requests
import sys
import os
from dotenv import load_dotenv, set_key


def _build_location_dict(lat, lon, city, region, country):
    """位置情報の辞書を組み立てる共通処理"""
    location_name = city or 'Unknown'
    if region:
        location_name += f", {region}"

    return {
        'latitude': str(lat) if lat is not None else '',
        'longitude': str(lon) if lon is not None else '',
        'city': city,
        'region': region,
        'country': country,
        'display_name': location_name
    }


def _fetch_location_ipapi():
    """ipapi.co から位置情報を取得"""
    response = requests.get('https://ipapi.co/json/', timeout=5)
    response.raise_for_status()
    data = response.json()
    if data.get('error'):
        raise ValueError(data.get('reason', 'ipapi.co error'))
    return _build_location_dict(
        data.get('latitude'), data.get('longitude'),
        data.get('city', 'Unknown'), data.get('region', ''),
        data.get('country_name', '')
    )


def _fetch_location_ipwho():
    """ipwho.is から位置情報を取得（フォールバック）"""
    response = requests.get('https://ipwho.is/', timeout=5)
    response.raise_for_status()
    data = response.json()
    if not data.get('success', True):
        raise ValueError(data.get('message', 'ipwho.is error'))
    return _build_location_dict(
        data.get('latitude'), data.get('longitude'),
        data.get('city', 'Unknown'), data.get('region', ''),
        data.get('country', '')
    )


def _fetch_location_freeipapi():
    """freeipapi.com から位置情報を取得（フォールバック）"""
    response = requests.get('https://freeipapi.com/api/json', timeout=5)
    response.raise_for_status()
    data = response.json()
    return _build_location_dict(
        data.get('latitude'), data.get('longitude'),
        data.get('cityName', 'Unknown'), data.get('regionName', ''),
        data.get('countryName', '')
    )


def get_location_from_ip():
    """IPアドレスから位置情報を自動取得する共通ユーティリティ

    複数のジオロケーションAPIを順番に試し、最初に成功したものを返す。
    """
    apis = [
        ('ipapi.co', _fetch_location_ipapi),
        ('ipwho.is', _fetch_location_ipwho),
        ('freeipapi.com', _fetch_location_freeipapi),
    ]

    for name, api_func in apis:
        try:
            location = api_func()
            if location and location.get('latitude') and location.get('longitude'):
                print(f"🌍 自動検出された位置 ({name}): {location['display_name']}")
                return location
            print(f"   {name}: 緯度・経度が取得できませんでした")
        except Exception as e:
            print(f"   {name} 取得失敗: {e}")

    print("⚠️ すべてのIP位置情報APIの取得に失敗しました")
    return None


class SettingsDialog:
    """設定ダイアログ"""
    
    def __init__(self, parent, parent_gui=None):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title("設定")
        self.dialog.geometry("500x520")
        self.dialog.resizable(False, False)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        self.parent_gui = parent_gui
        self.env_path = os.path.join(os.path.dirname(__file__), ".env")
        
        self.setup_ui()
        self.load_settings()
        
    def setup_ui(self):
        """UIをセットアップ"""
        main_frame = tk.Frame(self.dialog, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # タイトル
        title = tk.Label(
            main_frame,
            text="⚙️ アプリケーション設定",
            font=("Arial", 14, "bold")
        )
        title.pack(pady=(0, 20))
        
        # 設定フレーム
        settings_frame = tk.Frame(main_frame)
        settings_frame.pack(fill=tk.BOTH, expand=True)
        
        # 都市名
        row = 0
        tk.Label(settings_frame, text="📍 都市名:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=10
        )
        
        # 都市プリセット
        city_frame = tk.Frame(settings_frame)
        city_frame.grid(row=row, column=1, sticky=tk.W, pady=10, padx=(10, 0))
        
        self.city_var = tk.StringVar()
        city_presets = [
            "Tokyo",
            "Sendai",
            "Osaka",
            "Kyoto",
            "Sapporo",
            "Fukuoka",
            "Nagoya",
            "Yokohama",
            "カスタム入力..."
        ]
        
        city_combo = ttk.Combobox(
            city_frame,
            textvariable=self.city_var,
            values=city_presets,
            font=("Arial", 10),
            width=22,
            state="readonly"
        )
        city_combo.pack(side=tk.LEFT)
        city_combo.bind("<<ComboboxSelected>>", self.on_city_selected)
        
        # カスタム入力用
        self.custom_city_var = tk.StringVar()
        self.custom_city_entry = tk.Entry(
            city_frame,
            textvariable=self.custom_city_var,
            font=("Arial", 10),
            width=22
        )
        
        tk.Label(settings_frame, text="または緯度経度を指定（七ヶ浜など詳細地域用）", font=("Arial", 8), fg="gray").grid(
            row=row+1, column=1, sticky=tk.W, padx=(10, 0)
        )
        
        # 緯度経度入力
        row = 2
        tk.Label(settings_frame, text="🌐 緯度・経度:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=10
        )
        
        coord_frame = tk.Frame(settings_frame)
        coord_frame.grid(row=row, column=1, sticky=tk.W, pady=10, padx=(10, 0))
        
        tk.Label(coord_frame, text="緯度:", font=("Arial", 9)).pack(side=tk.LEFT)
        self.latitude_var = tk.StringVar()
        lat_entry = tk.Entry(coord_frame, textvariable=self.latitude_var, font=("Arial", 9), width=10)
        lat_entry.pack(side=tk.LEFT, padx=(5, 10))
        
        tk.Label(coord_frame, text="経度:", font=("Arial", 9)).pack(side=tk.LEFT)
        self.longitude_var = tk.StringVar()
        lon_entry = tk.Entry(coord_frame, textvariable=self.longitude_var, font=("Arial", 9), width=10)
        lon_entry.pack(side=tk.LEFT, padx=(5, 0))
        
        # プリセット・自動検出ボタン
        preset_frame = tk.Frame(settings_frame)
        preset_frame.grid(row=row+1, column=1, sticky=tk.W, padx=(10, 0))
        
        self.auto_detect_btn = tk.Button(
            preset_frame,
            text="🌍 現在地を自動検出",
            font=("Arial", 8, "bold"),
            bg="#7C4DFF",
            fg="white",
            command=self.auto_detect_location,
            cursor="hand2",
            relief=tk.RAISED
        )
        self.auto_detect_btn.pack(side=tk.LEFT, padx=(0, 5))
        
        tk.Button(
            preset_frame,
            text="📍 七ヶ浜を設定",
            font=("Arial", 8),
            bg="#03A9F4",
            fg="white",
            command=self.set_shichigahama,
            cursor="hand2",
            relief=tk.RAISED
        ).pack(side=tk.LEFT, padx=(0, 5))
        
        tk.Button(
            preset_frame,
            text="✕ クリア",
            font=("Arial", 8),
            bg="#9E9E9E",
            fg="white",
            command=self.clear_coordinates,
            cursor="hand2",
            relief=tk.RAISED
        ).pack(side=tk.LEFT)
        
        # 気圧閾値
        row = 4
        tk.Label(settings_frame, text="📊 気圧低下閾値:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=10
        )
        threshold_frame = tk.Frame(settings_frame)
        threshold_frame.grid(row=row, column=1, sticky=tk.W, pady=10, padx=(10, 0))
        
        self.threshold_var = tk.StringVar()
        threshold_entry = tk.Entry(threshold_frame, textvariable=self.threshold_var, font=("Arial", 10), width=10)
        threshold_entry.pack(side=tk.LEFT)
        tk.Label(threshold_frame, text="hPa", font=("Arial", 10)).pack(side=tk.LEFT, padx=(5, 0))
        
        tk.Label(settings_frame, text="この値以上気圧が下がると通知", font=("Arial", 8), fg="gray").grid(
            row=row+1, column=1, sticky=tk.W, padx=(10, 0)
        )
        
        # チェック間隔
        row = 6
        tk.Label(settings_frame, text="⏱️  チェック間隔:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=10
        )
        interval_frame = tk.Frame(settings_frame)
        interval_frame.grid(row=row, column=1, sticky=tk.W, pady=10, padx=(10, 0))
        
        self.interval_var = tk.StringVar()
        interval_entry = tk.Entry(interval_frame, textvariable=self.interval_var, font=("Arial", 10), width=10)
        interval_entry.pack(side=tk.LEFT)
        tk.Label(interval_frame, text="分", font=("Arial", 10)).pack(side=tk.LEFT, padx=(5, 0))
        
        tk.Label(settings_frame, text="無料枠対策で60分推奨", font=("Arial", 8), fg="gray").grid(
            row=row+1, column=1, sticky=tk.W, padx=(10, 0)
        )
        
        # 自動位置情報
        row = 8
        tk.Label(settings_frame, text="🌍 自動位置情報:", font=("Arial", 10, "bold")).grid(
            row=row, column=0, sticky=tk.W, pady=10
        )
        self.auto_location_var = tk.BooleanVar()
        auto_check = tk.Checkbutton(
            settings_frame,
            text="監視実行時もIP位置情報で自動取得する",
            variable=self.auto_location_var,
            font=("Arial", 9)
        )
        auto_check.grid(row=row, column=1, sticky=tk.W, pady=10, padx=(10, 0))
        
        tk.Label(settings_frame, text="※ アプリ起動時は常に自動検出されます", font=("Arial", 8), fg="gray").grid(
            row=row+1, column=1, sticky=tk.W, padx=(10, 0)
        )
        
        # ボタン
        button_frame = tk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(30, 0))
        
        save_btn = tk.Button(
            button_frame,
            text="💾 設定を保存",
            font=("Arial", 12, "bold"),
            bg="#4CAF50",
            fg="white",
            command=self.save_settings,
            width=15,
            height=2,
            cursor="hand2",
            relief=tk.RAISED,
            bd=3
        )
        save_btn.pack(side=tk.LEFT, padx=5, expand=True)
        
        cancel_btn = tk.Button(
            button_frame,
            text="✕ キャンセル",
            font=("Arial", 12, "bold"),
            bg="#9E9E9E",
            fg="white",
            command=self.dialog.destroy,
            width=15,
            height=2,
            cursor="hand2",
            relief=tk.RAISED,
            bd=3
        )
        cancel_btn.pack(side=tk.LEFT, padx=5, expand=True)
        
    def load_settings(self):
        """現在の設定を読み込み"""
        load_dotenv(self.env_path, override=True)
        
        city = os.getenv('CITY', 'Tokyo')
        latitude = os.getenv('LATITUDE', '')
        longitude = os.getenv('LONGITUDE', '')
        
        # 緯度経度が設定されている場合
        if latitude and longitude:
            self.city_var.set("カスタム入力...")
            self.custom_city_var.set(city)
            self.custom_city_entry.pack(side=tk.LEFT, padx=(5, 0))
            self.latitude_var.set(latitude)
            self.longitude_var.set(longitude)
        # プリセット都市の場合
        elif city in ["Tokyo", "Sendai", "Osaka", "Kyoto", "Sapporo", "Fukuoka", "Nagoya", "Yokohama"]:
            self.city_var.set(city)
        # カスタム入力の場合
        else:
            self.city_var.set("カスタム入力...")
            self.custom_city_var.set(city)
            self.custom_city_entry.pack(side=tk.LEFT, padx=(5, 0))
        
        self.threshold_var.set(os.getenv('PRESSURE_DROP_THRESHOLD', '5'))
        self.interval_var.set(os.getenv('CHECK_INTERVAL_MINUTES', '30'))
        self.auto_location_var.set(os.getenv('USE_AUTO_LOCATION', 'false').lower() == 'true')
    
    def on_city_selected(self, event=None):
        """都市選択時の処理"""
        if self.city_var.get() == "カスタム入力...":
            self.custom_city_entry.pack(side=tk.LEFT, padx=(5, 0))
            self.custom_city_entry.focus()
        else:
            self.custom_city_entry.pack_forget()
            
    def set_shichigahama(self):
        """七ヶ浜の座標を設定"""
        self.latitude_var.set("38.3069")
        self.longitude_var.set("141.0586")
        self.city_var.set("Sendai")
        self.custom_city_entry.pack_forget()
        self.add_log_to_parent("七ヶ浜（仙台）の座標を設定しました")
        
    def auto_detect_location(self):
        """IPアドレスから現在地を自動検出して設定に反映"""
        self.auto_detect_btn.config(state=tk.DISABLED, text="🔄 検出中...")
        self.dialog.update_idletasks()
        
        def _detect():
            location = get_location_from_ip()
            self.dialog.after(0, lambda: self._apply_detected_location(location))
        
        threading.Thread(target=_detect, daemon=True).start()
    
    def _apply_detected_location(self, location):
        """検出結果を設定フォームに反映"""
        self.auto_detect_btn.config(state=tk.NORMAL, text="🌍 現在地を自動検出")
        
        if location is None:
            messagebox.showwarning("検出失敗", "位置情報を取得できませんでした。\nインターネット接続を確認してください。")
            return
        
        # フォームに反映
        self.latitude_var.set(location['latitude'])
        self.longitude_var.set(location['longitude'])
        
        # 都市名をカスタム入力に設定
        self.city_var.set("カスタム入力...")
        self.custom_city_var.set(location['city'])
        self.custom_city_entry.pack(side=tk.LEFT, padx=(5, 0))
        
        self.add_log_to_parent(
            f"🌍 現在地を検出: {location['display_name']} "
            f"(緯度: {location['latitude']}, 経度: {location['longitude']})"
        )
        messagebox.showinfo(
            "位置検出完了",
            f"現在地を検出しました。\n\n"
            f"📍 {location['display_name']}\n"
            f"緯度: {location['latitude']}\n"
            f"経度: {location['longitude']}\n\n"
            f"保存ボタンを押すと設定に反映されます。"
        )
    
    def clear_coordinates(self):
        """緯度経度をクリア"""
        self.latitude_var.set("")
        self.longitude_var.set("")
        
    def add_log_to_parent(self, message):
        """親ウィンドウのログに追加（存在する場合）"""
        try:
            if self.parent_gui:
                self.parent_gui.add_log(message)
        except:
            pass
        
    def save_settings(self):
        """設定を保存"""
        try:
            # 入力検証
            city = self.city_var.get().strip()
            
            # カスタム入力の場合
            if city == "カスタム入力...":
                city = self.custom_city_var.get().strip()
                if not city:
                    messagebox.showerror("エラー", "都市名を入力してください")
                    return
            
            if not city:
                messagebox.showerror("エラー", "都市名を選択してください")
                return
            
            # 緯度経度の検証
            latitude = self.latitude_var.get().strip()
            longitude = self.longitude_var.get().strip()
            
            if latitude or longitude:
                # 片方だけ入力されている場合はエラー
                if not (latitude and longitude):
                    messagebox.showerror("エラー", "緯度と経度は両方入力してください")
                    return
                try:
                    lat_val = float(latitude)
                    lon_val = float(longitude)
                    if not (-90 <= lat_val <= 90) or not (-180 <= lon_val <= 180):
                        raise ValueError
                except ValueError:
                    messagebox.showerror("エラー", "緯度経度の値が不正です\n緯度: -90～90、経度: -180～180")
                    return
                
            try:
                threshold = float(self.threshold_var.get())
                if threshold <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("エラー", "気圧閾値は正の数値で入力してください")
                return
                
            try:
                interval = int(self.interval_var.get())
                if interval <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("エラー", "チェック間隔は正の整数で入力してください")
                return
            
            # .envファイルに保存
            print(f"保存開始: CITY={city}, LAT={latitude}, LON={longitude}")
            print(f"ファイルパス: {self.env_path}")
            
            # .envファイルの存在確認
            if not os.path.exists(self.env_path):
                messagebox.showerror("エラー", f".envファイルが見つかりません:\n{self.env_path}")
                return
            
            try:
                # 既存の.envファイルを読み込み
                env_vars = {}
                with open(self.env_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, value = line.split('=', 1)
                            env_vars[key.strip()] = value.strip()
                
                # 値を更新
                env_vars['CITY'] = city
                env_vars['PRESSURE_DROP_THRESHOLD'] = str(threshold)
                env_vars['CHECK_INTERVAL_MINUTES'] = str(interval)
                env_vars['USE_AUTO_LOCATION'] = 'true' if self.auto_location_var.get() else 'false'
                
                if latitude and longitude:
                    env_vars['LATITUDE'] = latitude
                    env_vars['LONGITUDE'] = longitude
                    print(f"緯度経度を設定: {latitude}, {longitude}")
                else:
                    # 緯度経度を削除
                    env_vars.pop('LATITUDE', None)
                    env_vars.pop('LONGITUDE', None)
                    print("緯度経度を削除")
                
                # .envファイルに書き込み
                with open(self.env_path, 'w', encoding='utf-8') as f:
                    f.write("# OpenWeatherMap API Key (無料枠: https://openweathermap.org/api)\n")
                    f.write(f"OPENWEATHER_API_KEY={env_vars.get('OPENWEATHER_API_KEY', '')}\n\n")
                    
                    f.write("# LINE Messaging API 設定 (https://developers.line.biz/)\n")
                    f.write("# LINE公式アカウントのチャンネルアクセストークン\n")
                    f.write(f"LINE_CHANNEL_ACCESS_TOKEN={env_vars.get('LINE_CHANNEL_ACCESS_TOKEN', '')}\n\n")
                    
                    f.write("# 通知を送るユーザーID（友だち追加したユーザーのID）\n")
                    f.write("# 複数のユーザーに送る場合はカンマ区切り: USER_ID1,USER_ID2,USER_ID3\n")
                    f.write(f"LINE_USER_ID={env_vars.get('LINE_USER_ID', '')}\n\n")
                    
                    f.write("# 位置情報（日本の都市名または緯度経度）\n")
                    f.write("# IP位置情報を自動取得する場合はtrueに設定\n")
                    f.write(f"USE_AUTO_LOCATION={env_vars.get('USE_AUTO_LOCATION', 'false')}\n")
                    f.write(f"CITY={env_vars.get('CITY', 'Tokyo')}\n")
                    
                    if 'LATITUDE' in env_vars and 'LONGITUDE' in env_vars:
                        f.write(f"LATITUDE={env_vars['LATITUDE']}\n")
                        f.write(f"LONGITUDE={env_vars['LONGITUDE']}\n")
                    else:
                        f.write("# LATITUDE=\n")
                        f.write("# LONGITUDE=\n")
                    
                    f.write("\n# 気圧低下の閾値（hPaで指定、この値以上下がったら通知）\n")
                    f.write(f"PRESSURE_DROP_THRESHOLD={env_vars.get('PRESSURE_DROP_THRESHOLD', '5')}\n\n")
                    
                    f.write("# チェック間隔（分）\n")
                    f.write(f"CHECK_INTERVAL_MINUTES={env_vars.get('CHECK_INTERVAL_MINUTES', '30')}\n\n")
                    
                    f.write("# 黄砂情報のエリアコード（空欄なら緯度経度から自動判定）\n")
                    f.write(f"JMA_AREA_CODE={env_vars.get('JMA_AREA_CODE', '')}\n")
                
                print(f"保存完了: {self.env_path}")
                
            except Exception as e:
                messagebox.showerror("エラー", f"ファイル保存エラー:\n{str(e)}")
                print(f"保存エラー: {e}")
                import traceback
                traceback.print_exc()
                return
            
            # configモジュールをリロード（モジュールとして）
            import importlib
            import sys
            
            # configモジュールを完全にリロード
            if 'config' in sys.modules:
                importlib.reload(sys.modules['config'])
            
            # .envファイルを再読み込み
            load_dotenv(self.env_path, override=True)
            
            # 親ウィンドウの設定表示を更新
            if self.parent_gui:
                self.parent_gui.update_config_display()
                self.parent_gui.add_log(f"✅ 設定を更新しました: {city}")
            
            # 成功メッセージ
            location_info = f"{city}"
            if latitude and longitude:
                location_info += f" (緯度: {latitude}, 経度: {longitude})"
            
            messagebox.showinfo(
                "設定保存完了",
                f"設定を保存し、メインウィンドウに反映しました。\n\n📍 監視地域: {location_info}\n📊 気圧閾値: {threshold} hPa\n⏱️  チェック間隔: {interval}分\n\n監視中の場合は再起動してください。"
            )
            
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("エラー", f"設定の保存に失敗しました:\n{e}")


class WeatherMonitorGUI:
    """天気監視アプリのGUI"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("天気痛マネジメントアプリ")
        self.root.geometry("750x720")
        self.root.minsize(650, 600)
        self.root.resizable(True, True)
        self.root.configure(bg="#F5F5F5")
        
        self.process = None
        self.monitoring = False
        
        self.setup_ui()
        self.update_status()
        
        # 起動時に位置情報を自動検出
        self.auto_detect_location_on_startup()
        
    def setup_ui(self):
        """UIをセットアップ"""
        # ヘッダー
        header_frame = tk.Frame(self.root, bg="#3B7DD8", height=50)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(
            header_frame, 
            text="🌡️  天気痛マネジメントアプリ  🌡️", 
            font=("メイリオ", 14, "bold"),
            bg="#3B7DD8",
            fg="white"
        )
        title_label.pack(pady=10)
        
        # メインコンテンツ
        main_frame = tk.Frame(self.root, padx=14, pady=6, bg="#F5F5F5")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # ステータス表示
        status_frame = tk.LabelFrame(main_frame, text="監視ステータス", font=("メイリオ", 9, "bold"), padx=10, pady=2, bg="#F5F5F5")
        status_frame.pack(fill=tk.X, pady=(0, 4))
        
        self.status_label = tk.Label(
            status_frame,
            text="● 停止中",
            font=("メイリオ", 10),
            fg="gray",
            bg="#F5F5F5"
        )
        self.status_label.pack(anchor=tk.W)
        
        # 設定情報
        config_frame = tk.LabelFrame(main_frame, text="現在の設定", font=("メイリオ", 9, "bold"), padx=10, pady=2, bg="#F5F5F5")
        config_frame.pack(fill=tk.X, pady=(0, 4))
        
        # 設定情報を動的に更新できるように
        config_info_frame = tk.Frame(config_frame, bg="#F5F5F5")
        config_info_frame.pack(fill=tk.X)
        
        self.config_label = tk.Label(
            config_info_frame,
            text="",
            font=("メイリオ", 9),
            justify=tk.LEFT,
            anchor=tk.W,
            bg="#F5F5F5"
        )
        self.config_label.pack(side=tk.LEFT, anchor=tk.W)
        
        settings_btn = tk.Button(
            config_info_frame,
            text="⚙ 設定",
            font=("メイリオ", 9),
            bg="#FF9800",
            fg="white",
            command=self.open_settings,
            cursor="hand2",
            relief=tk.RAISED,
            bd=2,
            padx=10,
            pady=2
        )
        settings_btn.pack(side=tk.RIGHT, padx=(10, 0))
        
        self.update_config_display()
        
        # 現在の天気 & 1時間後の予報を横並びで表示
        weather_container = tk.Frame(main_frame, bg="#F5F5F5")
        weather_container.pack(fill=tk.X, pady=(0, 4))
        weather_container.columnconfigure(0, weight=1, uniform="weather")
        weather_container.columnconfigure(1, weight=1, uniform="weather")
        
        # ── 左: 現在の天気 ──
        weather_frame = tk.LabelFrame(weather_container, text="現在の天気", font=("メイリオ", 9, "bold"), padx=10, pady=2, bg="#F5F5F5")
        weather_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 3))
        
        weather_grid = tk.Frame(weather_frame, bg="#F5F5F5")
        weather_grid.pack(anchor=tk.W, fill=tk.X)
        
        lbl_font = ("メイリオ", 9)
        lbl_bg = "#F5F5F5"
        
        self._weather_rows = {}
        weather_items = [
            ("temp",     "🌡",  "気温:"),
            ("pressure", "🔵",  "気圧:"),
            ("weather",  "☁",   "天気:"),
            ("humidity", "💧",  "湿度:"),
            ("updated",  "🕐",  "更新:"),
        ]
        
        weather_grid.columnconfigure(0, minsize=24)
        weather_grid.columnconfigure(1, minsize=50)
        weather_grid.columnconfigure(2, weight=1)
        
        for i, (key, icon, label_text) in enumerate(weather_items):
            icon_lbl = tk.Label(weather_grid, text=icon, font=("Segoe UI Emoji", 10), bg=lbl_bg, anchor=tk.CENTER)
            icon_lbl.grid(row=i, column=0, sticky=tk.W, padx=(0, 4), pady=1)
            
            name_lbl = tk.Label(weather_grid, text=label_text, font=lbl_font, bg=lbl_bg, anchor=tk.W)
            name_lbl.grid(row=i, column=1, sticky=tk.W, padx=(0, 4), pady=1)
            
            val_lbl = tk.Label(weather_grid, text="---", font=lbl_font, bg=lbl_bg, anchor=tk.W)
            val_lbl.grid(row=i, column=2, sticky=tk.W, pady=1)
            
            self._weather_rows[key] = val_lbl
        
        self._weather_rows["temp"].config(text="取得していません")
        for key in ("pressure", "weather", "humidity", "updated"):
            self._weather_rows[key].config(text="")
        
        # ── 右: 直近予報 ──
        self._forecast_frame = tk.LabelFrame(weather_container, text="直近予報", font=("メイリオ", 9, "bold"), padx=10, pady=2, bg="#F5F5F5")
        self._forecast_frame.grid(row=0, column=1, sticky="nsew", padx=(3, 0))
        
        forecast_grid = tk.Frame(self._forecast_frame, bg="#F5F5F5")
        forecast_grid.pack(anchor=tk.W, fill=tk.X)
        
        self._forecast_rows = {}
        forecast_items = [
            ("fc_temp",       "🌡",  "気温:"),
            ("fc_pressure",   "🔵",  "気圧:"),
            ("fc_weather",    "☁",   "天気:"),
            ("fc_humidity",   "💧",  "湿度:"),
            ("fc_pressure_diff", "📊", "気圧差:"),
            ("fc_updated",    "🔄",  "更新:"),
        ]
        
        forecast_grid.columnconfigure(0, minsize=24)
        forecast_grid.columnconfigure(1, minsize=50)
        forecast_grid.columnconfigure(2, weight=1)
        
        for i, (key, icon, label_text) in enumerate(forecast_items):
            icon_lbl = tk.Label(forecast_grid, text=icon, font=("Segoe UI Emoji", 10), bg=lbl_bg, anchor=tk.CENTER)
            icon_lbl.grid(row=i, column=0, sticky=tk.W, padx=(0, 4), pady=1)
            
            name_lbl = tk.Label(forecast_grid, text=label_text, font=lbl_font, bg=lbl_bg, anchor=tk.W)
            name_lbl.grid(row=i, column=1, sticky=tk.W, padx=(0, 4), pady=1)
            
            val_lbl = tk.Label(forecast_grid, text="---", font=lbl_font, bg=lbl_bg, anchor=tk.W)
            val_lbl.grid(row=i, column=2, sticky=tk.W, pady=1)
            
            self._forecast_rows[key] = val_lbl
        
        self._forecast_rows["fc_temp"].config(text="取得していません")
        for key in ("fc_pressure", "fc_weather", "fc_humidity", "fc_pressure_diff", "fc_updated"):
            self._forecast_rows[key].config(text="")
        
        # コントロールボタン
        button_frame = tk.Frame(main_frame, bg="#F5F5F5")
        button_frame.pack(fill=tk.X, pady=(4, 4))
        
        # gridレイアウトで均等配置
        button_frame.columnconfigure(0, weight=1, uniform="btn")
        button_frame.columnconfigure(1, weight=1, uniform="btn")
        
        # ボタン共通スタイル
        btn_font = ("メイリオ", 10, "bold")
        btn_height = 1
        btn_bd = 2
        btn_padx = 3
        btn_pady = 2
        
        # 1行目: 監視ボタン
        self.start_button = tk.Button(
            button_frame,
            text="▶  監視開始",
            font=btn_font,
            bg="#4CAF50",
            fg="white",
            activebackground="#43A047",
            activeforeground="white",
            command=self.start_monitoring,
            height=btn_height,
            relief=tk.RAISED,
            bd=btn_bd,
            cursor="hand2"
        )
        self.start_button.grid(row=0, column=0, padx=btn_padx, pady=btn_pady, sticky="ew")
        
        self.stop_button = tk.Button(
            button_frame,
            text="■  監視停止",
            font=btn_font,
            bg="#f44336",
            fg="white",
            activebackground="#E53935",
            activeforeground="white",
            command=self.stop_monitoring,
            height=btn_height,
            relief=tk.RAISED,
            bd=btn_bd,
            cursor="hand2",
            state=tk.DISABLED
        )
        self.stop_button.grid(row=0, column=1, padx=btn_padx, pady=btn_pady, sticky="ew")
        
        # 2行目: 情報取得・送信ボタン
        self.check_button = tk.Button(
            button_frame,
            text="🔄  天気を更新",
            font=btn_font,
            bg="#2196F3",
            fg="white",
            activebackground="#1E88E5",
            activeforeground="white",
            command=self.check_weather_now,
            height=btn_height,
            relief=tk.RAISED,
            bd=btn_bd,
            cursor="hand2"
        )
        self.check_button.grid(row=1, column=0, padx=btn_padx, pady=btn_pady, sticky="ew")
        
        self.send_line_button = tk.Button(
            button_frame,
            text="📱  LINEに送信",
            font=btn_font,
            bg="#00B900",
            fg="white",
            activebackground="#00A000",
            activeforeground="white",
            command=self.send_to_line_now,
            height=btn_height,
            relief=tk.RAISED,
            bd=btn_bd,
            cursor="hand2"
        )
        self.send_line_button.grid(row=1, column=1, padx=btn_padx, pady=btn_pady, sticky="ew")
        
        # ログ表示
        log_frame = tk.LabelFrame(main_frame, text="ログ", font=("メイリオ", 9, "bold"), padx=6, pady=3, bg="#F5F5F5")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(4, 0))
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=7,
            font=("Consolas", 9),
            bg="#FAFAFA",
            fg="#333",
            relief=tk.FLAT,
            borderwidth=1
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        
        # 初期ログ
        self.add_log("アプリケーションを起動しました")
        
    def add_log(self, message):
        """ログを追加"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        
    def open_settings(self):
        """設定ダイアログを開く"""
        if self.monitoring:
            response = messagebox.askyesno(
                "確認",
                "監視中です。設定を変更するには監視を停止する必要があります。\n\n監視を停止しますか？"
            )
            if response:
                self.stop_monitoring()
            else:
                return
        
        SettingsDialog(self.root, parent_gui=self)
        
    def update_config_display(self):
        """設定表示を更新"""
        import importlib
        import sys
        
        # .envファイルを再読み込み
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        load_dotenv(env_path, override=True)
        
        # configモジュールを完全にリロード
        if 'config' in sys.modules:
            importlib.reload(sys.modules['config'])
        else:
            import config
        
        # 最新の設定を取得
        city = os.getenv('CITY', 'Tokyo')
        latitude = os.getenv('LATITUDE', '')
        longitude = os.getenv('LONGITUDE', '')
        threshold = os.getenv('PRESSURE_DROP_THRESHOLD', '5')
        interval = os.getenv('CHECK_INTERVAL_MINUTES', '30')
        
        # 位置情報の表示
        if latitude and longitude:
            location = f"{city} (緯度: {latitude}, 経度: {longitude})"
        else:
            location = city
        
        config_text = f"""📍 監視地域: {location}
⏱️  チェック間隔: {interval}分
📊 気圧閾値: {threshold} hPa"""
        
        self.config_label.config(text=config_text)
        print(f"設定表示を更新: {location}")
        
    def start_monitoring(self):
        """監視を開始"""
        if self.monitoring:
            return
            
        try:
            self.add_log("監視を開始しています...")
            
            # weather_app.pyをサブプロセスで起動
            script_path = os.path.join(os.path.dirname(__file__), "weather_app.py")
            self.process = subprocess.Popen(
                [sys.executable, script_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            self.monitoring = True
            self.update_status()
            
            self.add_log(f"✅ 監視を開始しました (PID: {self.process.pid})")
            
            # 出力を別スレッドで監視
            threading.Thread(target=self.monitor_output, daemon=True).start()
            
        except Exception as e:
            self.add_log(f"❌ エラー: {e}")
            self.monitoring = False
            self.update_status()
            
    def stop_monitoring(self):
        """監視を停止"""
        if not self.monitoring or not self.process:
            return
            
        try:
            self.add_log("監視を停止しています...")
            
            # プロセスを終了
            if self.process.poll() is None:  # プロセスが実行中か確認
                parent = psutil.Process(self.process.pid)
                for child in parent.children(recursive=True):
                    child.terminate()
                parent.terminate()
                parent.wait(timeout=5)
                
            self.monitoring = False
            self.process = None
            self.update_status()
            
            self.add_log("✅ 監視を停止しました")
            
        except Exception as e:
            self.add_log(f"❌ エラー: {e}")
            
    def monitor_output(self):
        """プロセスの出力を監視"""
        try:
            for line in self.process.stdout:
                if line.strip():
                    # GUIのログに追加（スレッドセーフ）
                    self.root.after(0, self.add_log, line.strip())
        except Exception as e:
            self.root.after(0, self.add_log, f"出力監視エラー: {e}")
            
    def check_weather_now(self):
        """現在の天気を即座にチェック"""
        self.add_log("現在の天気を取得中...")
        threading.Thread(target=self._fetch_weather, daemon=True).start()
        
    def _fetch_weather(self):
        """天気情報を取得（別スレッド）"""
        try:
            params = {
                'appid': config.OPENWEATHER_API_KEY,
                'units': 'metric',
                'lang': 'ja'
            }
            
            if config.LATITUDE and config.LONGITUDE:
                params['lat'] = config.LATITUDE
                params['lon'] = config.LONGITUDE
            else:
                params['q'] = config.CITY
            
            response = requests.get(config.OPENWEATHER_API_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            # 天気情報を整形
            temp = data['main']['temp']
            pressure = data['main']['pressure']
            weather_desc = data['weather'][0]['description']
            humidity = data['main']['humidity']
            updated = datetime.now().strftime('%H:%M:%S')
            
            # ── 1時間後の予報を取得 ──
            fc_temp = None
            fc_pressure = None
            fc_weather = None
            fc_humidity = None
            fc_pressure_diff = None
            fc_time_str = None
            
            try:
                fc_params = {
                    'appid': config.OPENWEATHER_API_KEY,
                    'units': 'metric',
                    'lang': 'ja',
                    'cnt': 4,  # 数件取得し、現在時刻より後の最初の予報を選ぶ
                }
                if config.LATITUDE and config.LONGITUDE:
                    fc_params['lat'] = config.LATITUDE
                    fc_params['lon'] = config.LONGITUDE
                else:
                    fc_params['q'] = config.CITY
                
                fc_response = requests.get(config.OPENWEATHER_FORECAST_URL, fc_params, timeout=10)
                fc_response.raise_for_status()
                fc_data = fc_response.json()
                
                if fc_data.get('list'):
                    # 現在時刻より後の最初の予報を選ぶ
                    # （現在時刻が予報スロットと重なると list[0] は現在と同じになるため）
                    now_ts = datetime.now().timestamp()
                    fc_list = fc_data['list']
                    fc_entry = next(
                        (e for e in fc_list if e.get('dt', 0) > now_ts),
                        fc_list[-1],  # すべて過去なら最後の予報を使用
                    )
                    fc_temp = fc_entry['main']['temp']
                    fc_pressure = fc_entry['main']['pressure']
                    fc_weather = fc_entry['weather'][0]['description']
                    fc_humidity = fc_entry['main']['humidity']
                    fc_pressure_diff = fc_pressure - pressure
                    # 予報対象時刻を取得（UTC→JST変換）
                    from datetime import timezone, timedelta
                    fc_dt_txt = fc_entry.get('dt_txt', '')
                    if fc_dt_txt:
                        try:
                            fc_dt_utc = datetime.strptime(fc_dt_txt, '%Y-%m-%d %H:%M:%S')
                            fc_dt_jst = fc_dt_utc + timedelta(hours=9)
                            fc_time_str = fc_dt_jst.strftime('%H:%M')
                        except ValueError:
                            fc_time_str = fc_dt_txt
                    else:
                        fc_time_str = '---'
            except Exception as fc_e:
                self.root.after(0, self.add_log, f"⚠️ 予報取得エラー: {fc_e}")
            
            # GUIを更新（メインスレッドで）
            def _update_weather():
                self._weather_rows["temp"].config(text=f"{temp}°C")
                self._weather_rows["pressure"].config(text=f"{pressure} hPa")
                self._weather_rows["weather"].config(text=weather_desc)
                self._weather_rows["humidity"].config(text=f"{humidity}%")
                self._weather_rows["updated"].config(text=updated)
                
                # 予報エリアを更新
                if fc_temp is not None:
                    # パネルタイトルに予報対象時刻を表示
                    title = f"直近予報（{fc_time_str}）" if fc_time_str else "直近予報"
                    self._forecast_frame.config(text=title)
                    self._forecast_rows["fc_temp"].config(text=f"{fc_temp}°C")
                    self._forecast_rows["fc_pressure"].config(text=f"{fc_pressure} hPa")
                    self._forecast_rows["fc_weather"].config(text=fc_weather)
                    self._forecast_rows["fc_humidity"].config(text=f"{fc_humidity}%")
                    self._forecast_rows["fc_updated"].config(text=updated)
                    # 気圧差の表示（色分け）
                    diff_text = f"{fc_pressure_diff:+.1f} hPa"
                    if fc_pressure_diff < -config.PRESSURE_DROP_THRESHOLD:
                        diff_text += " ⚠️ 低下注意"
                        self._forecast_rows["fc_pressure_diff"].config(text=diff_text, fg="#D32F2F")
                    elif fc_pressure_diff < 0:
                        self._forecast_rows["fc_pressure_diff"].config(text=diff_text, fg="#F57C00")
                    elif fc_pressure_diff > 0:
                        self._forecast_rows["fc_pressure_diff"].config(text=diff_text, fg="#388E3C")
                    else:
                        self._forecast_rows["fc_pressure_diff"].config(text=diff_text, fg="#333")
                else:
                    self._forecast_frame.config(text="直近予報")
                    self._forecast_rows["fc_temp"].config(text="取得失敗")
                    for k in ("fc_pressure", "fc_weather", "fc_humidity", "fc_pressure_diff", "fc_updated"):
                        self._forecast_rows[k].config(text="")
            
            self.root.after(0, _update_weather)
            
            log_msg = f"✅ 天気情報を更新 (気圧: {pressure} hPa"
            if fc_pressure is not None:
                log_msg += f" → 予報: {fc_pressure} hPa, 差: {fc_pressure_diff:+.1f}"
            log_msg += ")"
            self.root.after(0, self.add_log, log_msg)
            
        except Exception as e:
            self.root.after(0, self.add_log, f"❌ 天気取得エラー: {e}")
    
    def send_to_line_now(self):
        """現在の天気情報をLINEに送信"""
        self.add_log("LINEに送信中...")
        threading.Thread(target=self._send_to_line, daemon=True).start()
    
    def _send_to_line(self):
        """天気情報を取得してLINEに送信（別スレッド）"""
        try:
            # WeatherMonitorインスタンスを作成
            from weather_app import WeatherMonitor
            monitor = WeatherMonitor()
            
            # 天気情報を取得
            weather_data = monitor.get_weather_data()
            if not weather_data:
                self.root.after(0, self.add_log, "❌ 天気情報の取得に失敗しました")
                return
            
            # 位置情報
            lat = weather_data['coord']['lat']
            lon = weather_data['coord']['lon']
            
            # 大気汚染情報を取得
            air_data = monitor.get_air_pollution_data(lat, lon)
            
            # メッセージをフォーマット
            message = monitor.format_weather_message(weather_data, air_data)
            message += "\n\n※ GUIから手動送信されました"
            
            # LINEに送信
            success = monitor.send_line_notification(message)
            
            if success:
                self.root.after(0, self.add_log, "✅ LINEに送信しました")
            else:
                self.root.after(0, self.add_log, "❌ LINE送信に失敗しました")
            
        except Exception as e:
            import traceback
            error_msg = f"❌ エラー: {str(e)}"
            print(traceback.format_exc())
            self.root.after(0, self.add_log, error_msg)
            
    def update_status(self):
        """ステータス表示を更新"""
        if self.monitoring:
            self.status_label.config(text="● 監視中", fg="#4CAF50", font=("メイリオ", 10, "bold"))
            self.start_button.config(state=tk.DISABLED)
            self.stop_button.config(state=tk.NORMAL)
        else:
            self.status_label.config(text="● 停止中", fg="gray", font=("メイリオ", 10))
            self.start_button.config(state=tk.NORMAL)
            self.stop_button.config(state=tk.DISABLED)
            
    def auto_detect_location_on_startup(self):
        """起動時にIP位置情報を検出し、設定表示を自動更新
        ただし、ユーザーが手動で緯度経度を設定済みの場合は上書きしない"""
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        load_dotenv(env_path, override=True)
        
        existing_lat = os.getenv('LATITUDE', '').strip()
        existing_lon = os.getenv('LONGITUDE', '').strip()
        
        if existing_lat and existing_lon:
            # 手動設定済みの場合はスキップ
            city = os.getenv('CITY', '')
            self.add_log(f"📍 設定済みの地域を使用: {city} (緯度: {existing_lat}, 経度: {existing_lon})")
            return
        
        def _detect_and_update():
            location = get_location_from_ip()
            if location:
                self.root.after(0, lambda: self._apply_startup_location(location))
            else:
                self.root.after(0, lambda: self.add_log("⚠️ 自動位置検出に失敗しました（手動設定を使用）"))
        
        self.add_log("🌍 位置情報を自動検出中...")
        threading.Thread(target=_detect_and_update, daemon=True).start()
    
    def _apply_startup_location(self, location):
        """起動時の自動検出結果を.envに保存して設定表示を更新"""
        try:
            env_path = os.path.join(os.path.dirname(__file__), ".env")
            
            # 現在の.env設定を読み込み
            env_vars = {}
            with open(env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_vars[key.strip()] = value.strip()
            
            # 位置情報を更新
            env_vars['CITY'] = location['city']
            env_vars['LATITUDE'] = location['latitude']
            env_vars['LONGITUDE'] = location['longitude']
            
            # .envに書き込み
            with open(env_path, 'w', encoding='utf-8') as f:
                f.write("# OpenWeatherMap API Key (無料枠: https://openweathermap.org/api)\n")
                f.write(f"OPENWEATHER_API_KEY={env_vars.get('OPENWEATHER_API_KEY', '')}\n\n")
                
                f.write("# LINE Messaging API 設定 (https://developers.line.biz/)\n")
                f.write("# LINE公式アカウントのチャンネルアクセストークン\n")
                f.write(f"LINE_CHANNEL_ACCESS_TOKEN={env_vars.get('LINE_CHANNEL_ACCESS_TOKEN', '')}\n\n")
                
                f.write("# 通知を送るユーザーID（友だち追加したユーザーのID）\n")
                f.write("# 複数のユーザーに送る場合はカンマ区切り: USER_ID1,USER_ID2,USER_ID3\n")
                f.write(f"LINE_USER_ID={env_vars.get('LINE_USER_ID', '')}\n\n")
                
                f.write("# 位置情報（日本の都市名または緯度経度）\n")
                f.write("# IP位置情報を自動取得する場合はtrueに設定\n")
                f.write(f"USE_AUTO_LOCATION={env_vars.get('USE_AUTO_LOCATION', 'false')}\n")
                f.write(f"CITY={env_vars.get('CITY', 'Tokyo')}\n")
                f.write(f"LATITUDE={env_vars['LATITUDE']}\n")
                f.write(f"LONGITUDE={env_vars['LONGITUDE']}\n")
                
                f.write("\n# 気圧低下の閾値（hPaで指定、この値以上下がったら通知）\n")
                f.write(f"PRESSURE_DROP_THRESHOLD={env_vars.get('PRESSURE_DROP_THRESHOLD', '5')}\n\n")
                
                f.write("# チェック間隔（分）\n")
                f.write(f"CHECK_INTERVAL_MINUTES={env_vars.get('CHECK_INTERVAL_MINUTES', '30')}\n\n")
                
                f.write("# 黄砂情報のエリアコード（空欄なら緯度経度から自動判定）\n")
                f.write(f"JMA_AREA_CODE={env_vars.get('JMA_AREA_CODE', '')}\n")
            
            # 環境変数・configを再読み込み
            load_dotenv(env_path, override=True)
            import importlib
            if 'config' in sys.modules:
                importlib.reload(sys.modules['config'])
            
            # 表示を更新
            self.update_config_display()
            self.add_log(
                f"🌍 現在地を自動検出: {location['display_name']} "
                f"(緯度: {location['latitude']}, 経度: {location['longitude']})"
            )
        except Exception as e:
            self.add_log(f"⚠️ 自動位置更新エラー: {e}")
    
    def on_closing(self):
        """ウィンドウを閉じる時の処理"""
        if self.monitoring:
            self.stop_monitoring()
        self.root.destroy()


def main():
    """メイン関数"""
    root = tk.Tk()
    app = WeatherMonitorGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
