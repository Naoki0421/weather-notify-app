"""
天気痛マネジメントアプリ
気圧変化を監視してLINE通知を送信する総合天気アプリ
"""
import requests
import schedule
import time
from datetime import datetime
import json
import config


class WeatherMonitor:
    """天気情報を監視するクラス"""
    
    def __init__(self):
        self.previous_pressure = None
        self.previous_check_time = None
        self.last_notified_time = None  # 最後に通知した時刻（重複通知を防ぐため）
        self._cached_location = None  # IP位置情報のキャッシュ
        
    def get_location_from_ip(self):
        """IPアドレスから位置情報を取得（キャッシュあり）"""
        # キャッシュがあればそのまま返す（IPベースの位置は頻繁に変わらない）
        if self._cached_location is not None:
            lat, lon, location_name = self._cached_location
            print(f"🌍 キャッシュ済み位置を使用: {location_name}")
            return lat, lon, location_name
        
        # 複数のジオロケーションAPIを順番に試す
        apis = [
            self._fetch_location_ipapi,
            self._fetch_location_ipwho,
            self._fetch_location_freeipapi,
        ]
        
        for api_func in apis:
            result = api_func()
            if result and result[0] is not None:
                self._cached_location = result
                return result
        
        print(f"⚠️  すべてのIP位置情報APIの取得に失敗しました")
        print(f"   デフォルト位置を使用します")
        return None, None, None
    
    def _fetch_location_ipapi(self):
        """ipapi.co から位置情報を取得"""
        try:
            response = requests.get('https://ipapi.co/json/', timeout=5)
            response.raise_for_status()
            data = response.json()
            lat = data.get('latitude')
            lon = data.get('longitude')
            city = data.get('city', 'Unknown')
            region = data.get('region', '')
            country = data.get('country_name', '')
            location_name = self._build_location_name(city, region, country)
            print(f"🌍 自動検出された位置 (ipapi.co): {location_name}")
            print(f"   緯度: {lat}, 経度: {lon}")
            return lat, lon, location_name
        except Exception as e:
            print(f"   ipapi.co 取得失敗: {e}")
            return None, None, None
    
    def _fetch_location_ipwho(self):
        """ipwho.is から位置情報を取得（フォールバック）"""
        try:
            response = requests.get('https://ipwho.is/', timeout=5)
            response.raise_for_status()
            data = response.json()
            if not data.get('success', True):
                return None, None, None
            lat = data.get('latitude')
            lon = data.get('longitude')
            city = data.get('city', 'Unknown')
            region = data.get('region', '')
            country = data.get('country', '')
            location_name = self._build_location_name(city, region, country)
            print(f"🌍 自動検出された位置 (ipwho.is): {location_name}")
            print(f"   緯度: {lat}, 経度: {lon}")
            return lat, lon, location_name
        except Exception as e:
            print(f"   ipwho.is 取得失敗: {e}")
            return None, None, None
    
    def _fetch_location_freeipapi(self):
        """freeipapi.com から位置情報を取得（フォールバック）"""
        try:
            response = requests.get('https://freeipapi.com/api/json', timeout=5)
            response.raise_for_status()
            data = response.json()
            lat = data.get('latitude')
            lon = data.get('longitude')
            city = data.get('cityName', 'Unknown')
            region = data.get('regionName', '')
            country = data.get('countryName', '')
            location_name = self._build_location_name(city, region, country)
            print(f"🌍 自動検出された位置 (freeipapi.com): {location_name}")
            print(f"   緯度: {lat}, 経度: {lon}")
            return lat, lon, location_name
        except Exception as e:
            print(f"   freeipapi.com 取得失敗: {e}")
            return None, None, None
    
    @staticmethod
    def _build_location_name(city, region, country):
        """位置名の文字列を組み立てる"""
        location_name = f"{city}"
        if region:
            location_name += f", {region}"
        if country:
            location_name += f", {country}"
        return location_name
        
    def get_weather_data(self):
        """OpenWeatherMap APIから天気情報を取得"""
        try:
            params = {
                'appid': config.OPENWEATHER_API_KEY,
                'units': 'metric',  # 摂氏温度
                'lang': 'ja'  # 日本語
            }
            
            # 位置情報の設定
            if config.USE_AUTO_LOCATION:
                # IP位置情報から自動取得
                lat, lon, location_name = self.get_location_from_ip()
                if lat and lon:
                    params['lat'] = lat
                    params['lon'] = lon
                else:
                    # 取得失敗時はデフォルト位置を使用
                    if config.LATITUDE and config.LONGITUDE:
                        params['lat'] = config.LATITUDE
                        params['lon'] = config.LONGITUDE
                    else:
                        params['q'] = config.CITY
            elif config.LATITUDE and config.LONGITUDE:
                params['lat'] = config.LATITUDE
                params['lon'] = config.LONGITUDE
            else:
                params['q'] = config.CITY
            
            response = requests.get(config.OPENWEATHER_API_URL, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"天気情報の取得に失敗: {e}")
            return None
    
    def get_air_pollution_data(self, lat, lon):
        """大気汚染情報を取得（黄砂情報の代替）"""
        try:
            params = {
                'appid': config.OPENWEATHER_API_KEY,
                'lat': lat,
                'lon': lon
            }
            response = requests.get(config.OPENWEATHER_AIR_POLLUTION_URL, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"大気汚染情報の取得に失敗: {e}")
            return None
    
    def get_forecast_data(self, lat, lon):
        """予報データを取得（一時間後の気圧予測）"""
        try:
            params = {
                'appid': config.OPENWEATHER_API_KEY,
                'units': 'metric',
                'lang': 'ja',
                'lat': lat,
                'lon': lon
            }
            response = requests.get(config.OPENWEATHER_FORECAST_URL, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"予報データの取得に失敗: {e}")
            return None
    
    def get_jma_dust_info(self):
        """気象庁から黄砂情報を取得（参考情報）"""
        try:
            response = requests.get(config.JMA_WEATHER_URL)
            response.raise_for_status()
            data = response.json()
            # 気象庁の予報データから関連情報を抽出
            return data
        except Exception as e:
            print(f"気象庁情報の取得に失敗: {e}")
            return None
    
    def calculate_feels_like(self, temp, humidity, wind_speed):
        """体感温度を計算（簡易版）"""
        # 風冷え指数を考慮した体感温度
        if wind_speed > 0:
            feels_like = 13.12 + 0.6215 * temp - 11.37 * (wind_speed ** 0.16) + 0.3965 * temp * (wind_speed ** 0.16)
            return round(feels_like, 1)
        return temp
    
    def get_wind_direction(self, degree):
        """風向を日本語で取得"""
        directions = ['北', '北北東', '北東', '東北東', '東', '東南東', '南東', '南南東',
                     '南', '南南西', '南西', '西南西', '西', '西北西', '北西', '北北西']
        index = int((degree + 11.25) / 22.5) % 16
        return directions[index]
    
    def format_weather_message(self, weather_data, air_data=None, forecast_pressure=None, pressure_change=None):
        """天気情報をフォーマット"""
        if not weather_data:
            return "天気情報の取得に失敗しました"
        
        # 基本情報の抽出
        temp = weather_data['main']['temp']
        feels_like = weather_data['main']['feels_like']
        humidity = weather_data['main']['humidity']
        pressure = weather_data['main']['pressure']
        weather_desc = weather_data['weather'][0]['description']
        wind_speed = weather_data['wind']['speed']
        wind_deg = weather_data['wind'].get('deg', 0)
        wind_dir = self.get_wind_direction(wind_deg)
        
        # 表示地域名を決定（設定に緯度経度がある場合は設定のCITY名を優先）
        display_location = weather_data['name']
        if config.LATITUDE and config.LONGITUDE:
            # 緯度経度で指定している場合、APIの最寄り観測地点名ではなく
            # ユーザーが設定した都市名を使い、API地点名も併記する
            user_city = config.CITY
            api_name = weather_data['name']
            if user_city and user_city != api_name:
                display_location = f"{user_city}（{api_name}付近）"
        
        # メッセージの構築
        message = f"\n🌤️ 総合天気情報 🌤️\n"
        message += f"━━━━━━━━━━━━━━━\n"
        message += f"📍 地域: {display_location}\n"
        message += f"🕐 時刻: {datetime.now().strftime('%Y/%m/%d %H:%M')}\n\n"
        
        # 気圧情報（重要）
        message += f"【気圧】\n"
        message += f"  現在: {pressure} hPa\n"
        if forecast_pressure is not None:
            pressure_change = forecast_pressure - pressure
            change_icon = "📉" if pressure_change < 0 else "📈"
            message += f"  1時間後予報: {forecast_pressure} hPa\n"
            message += f"  予報変化: {change_icon} {pressure_change:+.1f} hPa\n"
            if abs(pressure_change) >= config.PRESSURE_DROP_THRESHOLD:
                if pressure_change < 0:
                    message += f"  ⚠️ 気圧が著しく低下する予報です！\n"
                else:
                    message += f"  ⚠️ 気圧が著しく上昇する予報です！\n"
                message += f"  天気痛にご注意ください\n"
        message += "\n"
        
        # 天気・気温
        message += f"【天気・気温】\n"
        message += f"  天気: {weather_desc}\n"
        message += f"  気温: {temp}°C\n"
        message += f"  体感: {feels_like}°C\n"
        message += f"  湿度: {humidity}%\n\n"
        
        # 風
        message += f"【風】\n"
        message += f"  風向: {wind_dir}\n"
        message += f"  風速: {wind_speed} m/s\n\n"
        
        # 大気質（黄砂の代替指標）
        if air_data and 'list' in air_data:
            aqi = air_data['list'][0]['main']['aqi']
            aqi_levels = ['良好', 'やや良好', '普通', 'やや悪い', '悪い', '非常に悪い']
            aqi_text = aqi_levels[min(aqi - 1, 5)] if aqi > 0 else '不明'
            message += f"【大気質】\n"
            message += f"  状態: {aqi_text}\n"
            
            # PM2.5とPM10（黄砂の指標）
            components = air_data['list'][0]['components']
            if 'pm10' in components:
                pm10 = components['pm10']
                message += f"  PM10: {pm10:.1f} μg/m³"
                if pm10 > 50:
                    message += " (黄砂の可能性)\n"
                else:
                    message += "\n"
        
        return message
    
    def send_line_notification(self, message):
        """LINE Messaging APIで通知を送信"""
        if not config.LINE_CHANNEL_ACCESS_TOKEN or not config.LINE_USER_ID:
            print("LINE Messaging API の設定がされていません")
            return False
        
        try:
            headers = {
                'Authorization': f'Bearer {config.LINE_CHANNEL_ACCESS_TOKEN}',
                'Content-Type': 'application/json'
            }
            
            # メッセージの長さチェック（LINEの制限は5000文字）
            if len(message) > 5000:
                print(f"⚠️  メッセージが長すぎます（{len(message)}文字）。5000文字以下に切り詰めます。")
                message = message[:4900] + "\n\n...（メッセージが長いため省略されました）"
            
            # 複数ユーザー対応
            user_ids = [uid.strip() for uid in config.LINE_USER_ID.split(',')]
            
            # 各ユーザーにメッセージを送信
            for user_id in user_ids:
                print(f"📱 LINE送信開始:")
                print(f"   User ID: {user_id}")
                print(f"   メッセージ長: {len(message)}文字")
                
                data = {
                    'to': user_id,
                    'messages': [
                        {
                            'type': 'text',
                            'text': message
                        }
                    ]
                }
                
                response = requests.post(
                    config.LINE_MESSAGING_API_URL, 
                    headers=headers, 
                    data=json.dumps(data)
                )
                
                # エラーの詳細を表示
                if response.status_code != 200:
                    print(f"❌ LINE APIエラー:")
                    print(f"   ステータスコード: {response.status_code}")
                    print(f"   レスポンス: {response.text}")
                    
                response.raise_for_status()
            
            print(f"✅ LINE通知を送信しました: {datetime.now()}")
            return True
        except requests.exceptions.HTTPError as e:
            print(f"❌ LINE通知の送信に失敗: {e}")
            if hasattr(e.response, 'text'):
                print(f"   エラー詳細: {e.response.text}")
            return False
        except Exception as e:
            print(f"❌ LINE通知の送信に失敗: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def check_weather(self):
        """天気をチェックして必要に応じて通知"""
        print(f"\n{'='*50}")
        print(f"天気チェック開始: {datetime.now().strftime('%Y/%m/%d %H:%M:%S')}")
        print(f"{'='*50}")
        
        # 天気情報を取得
        weather_data = self.get_weather_data()
        if not weather_data:
            print("天気情報の取得に失敗しました")
            return
        
        # 位置情報
        lat = weather_data['coord']['lat']
        lon = weather_data['coord']['lon']
        
        # 大気汚染情報と予報データを取得
        air_data = self.get_air_pollution_data(lat, lon)
        forecast_data = self.get_forecast_data(lat, lon)
        
        # 現在の気圧
        current_pressure = weather_data['main']['pressure']
        forecast_pressure = None
        pressure_change = None
        
        # 1時間後の気圧予報を取得
        if forecast_data and 'list' in forecast_data and len(forecast_data['list']) > 0:
            # 最初の予報データ（約1時間後）を使用
            forecast_pressure = forecast_data['list'][0]['main']['pressure']
            pressure_change = forecast_pressure - current_pressure
            print(f"現在の気圧: {current_pressure} hPa")
            print(f"1時間後予報気圧: {forecast_pressure} hPa")
            print(f"予報気圧変化: {pressure_change:+.1f} hPa")
            
            # 気圧が著しく変化する場合は通知
            if abs(pressure_change) >= config.PRESSURE_DROP_THRESHOLD:
                if pressure_change < 0:
                    print(f"⚠️ 気圧が {abs(pressure_change):.1f} hPa 低下する予報です！")
                else:
                    print(f"⚠️ 気圧が {abs(pressure_change):.1f} hPa 上昇する予報です！")
                message = self.format_weather_message(weather_data, air_data, forecast_pressure, pressure_change)
                self.send_line_notification(message)
            else:
                print("気圧変化は閾値以下です")
        else:
            print("予報データの取得に失敗しました")
        
        # 気圧を更新（参考情報として保持）
        self.previous_pressure = current_pressure
        self.previous_check_time = datetime.now()
        
        # コンソールに情報を表示
        print(self.format_weather_message(weather_data, air_data, forecast_pressure, pressure_change))
    
    def show_current_weather(self):
        """現在の天気を表示（手動確認用）"""
        weather_data = self.get_weather_data()
        if not weather_data:
            print("天気情報の取得に失敗しました")
            return
        
        lat = weather_data['coord']['lat']
        lon = weather_data['coord']['lon']
        air_data = self.get_air_pollution_data(lat, lon)
        forecast_data = self.get_forecast_data(lat, lon)
        
        current_pressure = weather_data['main']['pressure']
        forecast_pressure = None
        pressure_change = None
        
        if forecast_data and 'list' in forecast_data and len(forecast_data['list']) > 0:
            forecast_pressure = forecast_data['list'][0]['main']['pressure']
            pressure_change = forecast_pressure - current_pressure
        
        message = self.format_weather_message(weather_data, air_data, forecast_pressure, pressure_change)
        print(message)
        return message
    
    def start_monitoring(self):
        """定期監視を開始"""
        print("=" * 60)
        print("🌡️  天気痛マネジメントアプリを起動しました  🌡️")
        print("=" * 60)
        print(f"監視対象: {config.CITY if not config.LATITUDE else f'緯度{config.LATITUDE}, 経度{config.LONGITUDE}'}")
        print(f"チェック間隔: {config.CHECK_INTERVAL_MINUTES}分")
        print(f"気圧低下閾値: {config.PRESSURE_DROP_THRESHOLD} hPa")
        print("=" * 60)
        
        # 初回チェック
        self.check_weather()
        
        # 定期実行をスケジュール
        schedule.every(config.CHECK_INTERVAL_MINUTES).minutes.do(self.check_weather)
        
        print(f"\n次回チェック: {config.CHECK_INTERVAL_MINUTES}分後")
        print("監視を開始しました... (Ctrl+Cで終了)\n")
        
        # スケジュール実行
        try:
            while True:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n監視を終了しました")


def main():
    """メイン関数"""
    # 設定チェック
    if not config.OPENWEATHER_API_KEY:
        print("エラー: OPENWEATHER_API_KEY が設定されていません")
        print(".env ファイルを作成し、APIキーを設定してください")
        return
    
    if not config.LINE_CHANNEL_ACCESS_TOKEN or not config.LINE_USER_ID:
        print("警告: LINE Messaging API の設定がされていません")
        print("LINE通知は無効です（コンソール表示のみ）")
    
    # モニター開始
    monitor = WeatherMonitor()
    
    # コマンドライン引数で手動確認モード
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == '--now':
        monitor.show_current_weather()
    else:
        monitor.start_monitoring()


if __name__ == '__main__':
    main()
