"""
設定ファイル
環境変数から設定を読み込みます
"""
import os
import sys
import math
from pathlib import Path
from dotenv import load_dotenv

# EXE化時はexeと同じフォルダ、スクリプト実行時はconfig.pyと同じフォルダの.envを読む
if getattr(sys, 'frozen', False):
    _base_dir = Path(sys.executable).parent
else:
    _base_dir = Path(__file__).parent

load_dotenv(_base_dir / '.env')

# API Keys
OPENWEATHER_API_KEY = os.getenv('OPENWEATHER_API_KEY')
LINE_CHANNEL_ACCESS_TOKEN = os.getenv('LINE_CHANNEL_ACCESS_TOKEN')
LINE_USER_ID = os.getenv('LINE_USER_ID')

# 位置情報
USE_AUTO_LOCATION = os.getenv('USE_AUTO_LOCATION', 'false').lower() == 'true'
CITY = os.getenv('CITY', 'Tokyo')
LATITUDE = os.getenv('LATITUDE')
LONGITUDE = os.getenv('LONGITUDE')

# 気圧閾値（hPa）
PRESSURE_DROP_THRESHOLD = float(os.getenv('PRESSURE_DROP_THRESHOLD', 5))

# チェック間隔（分）
CHECK_INTERVAL_MINUTES = int(os.getenv('CHECK_INTERVAL_MINUTES', 30))


# ── 気象庁エリアコード自動判定 ──

# 都道府県の代表座標とエリアコードのマッピング
_JMA_PREFECTURES = [
    # (エリアコード, 都道府県名, 緯度, 経度)
    ('011000', '北海道（宗谷）', 45.4155, 141.6730),
    ('012000', '北海道（上川・留萌）', 43.7709, 142.3650),
    ('013000', '北海道（石狩・空知・後志）', 43.0646, 141.3468),
    ('014100', '北海道（胆振・日高）', 42.3246, 141.0056),
    ('015000', '北海道（釧路・根室）', 42.9849, 144.3820),
    ('016000', '北海道（網走・北見・紋別）', 43.8040, 144.2730),
    ('017000', '北海道（十勝）', 42.9236, 143.1966),
    ('020000', '青森県', 40.8244, 140.7400),
    ('030000', '岩手県', 39.7036, 141.1527),
    ('040000', '宮城県', 38.2688, 140.8721),
    ('050000', '秋田県', 39.7186, 140.1024),
    ('060000', '山形県', 38.2405, 140.3633),
    ('070000', '福島県', 37.7503, 140.4676),
    ('080000', '茨城県', 36.3418, 140.4468),
    ('090000', '栃木県', 36.5658, 139.8836),
    ('100000', '群馬県', 36.3911, 139.0608),
    ('110000', '埼玉県', 35.8569, 139.6489),
    ('120000', '千葉県', 35.6047, 140.1233),
    ('130000', '東京都', 35.6895, 139.6917),
    ('140000', '神奈川県', 35.4478, 139.6425),
    ('150000', '新潟県', 37.9026, 139.0236),
    ('160000', '富山県', 36.6953, 137.2113),
    ('170000', '石川県', 36.5947, 136.6256),
    ('180000', '福井県', 36.0652, 136.2216),
    ('190000', '山梨県', 35.6642, 138.5684),
    ('200000', '長野県', 36.2332, 138.1810),
    ('210000', '岐阜県', 35.3912, 136.7223),
    ('220000', '静岡県', 34.9769, 138.3831),
    ('230000', '愛知県', 35.1802, 136.9066),
    ('240000', '三重県', 34.7303, 136.5086),
    ('250000', '滋賀県', 35.0045, 135.8686),
    ('260000', '京都府', 35.0214, 135.7556),
    ('270000', '大阪府', 34.6864, 135.5200),
    ('280000', '兵庫県', 34.6913, 135.1830),
    ('290000', '奈良県', 34.6853, 135.8329),
    ('300000', '和歌山県', 34.2261, 135.1675),
    ('310000', '鳥取県', 35.5039, 134.2381),
    ('320000', '島根県', 35.4723, 133.0505),
    ('330000', '岡山県', 34.6618, 133.9344),
    ('340000', '広島県', 34.3966, 132.4596),
    ('350000', '山口県', 34.1861, 131.4714),
    ('360000', '徳島県', 34.0658, 134.5593),
    ('370000', '香川県', 34.3401, 134.0434),
    ('380000', '愛媛県', 33.8416, 132.7658),
    ('390000', '高知県', 33.5597, 133.5311),
    ('400000', '福岡県', 33.6064, 130.4183),
    ('410000', '佐賀県', 33.2494, 130.2998),
    ('420000', '長崎県', 32.7448, 129.8737),
    ('430000', '熊本県', 32.7898, 130.7417),
    ('440000', '大分県', 33.2382, 131.6126),
    ('450000', '宮崎県', 31.9111, 131.4239),
    ('460100', '鹿児島県', 31.5602, 130.5581),
    ('471000', '沖縄県', 26.3345, 127.8056),
]


def get_jma_area_code_from_coords(lat, lon):
    """緯度経度から最寄りの気象庁エリアコードと都道府県名を返す"""
    if lat is None or lon is None:
        return '130000', '東京都'
    
    try:
        lat = float(lat)
        lon = float(lon)
    except (ValueError, TypeError):
        return '130000', '東京都'
    
    best_code = '130000'
    best_name = '東京都'
    best_dist = float('inf')
    
    for code, name, plat, plon in _JMA_PREFECTURES:
        # 簡易距離計算（平面近似で十分）
        dlat = lat - plat
        dlon = (lon - plon) * math.cos(math.radians(lat))
        dist = dlat * dlat + dlon * dlon
        if dist < best_dist:
            best_dist = dist
            best_code = code
            best_name = name
    
    return best_code, best_name


# 気象庁エリアコード（緯度経度があれば自動判定、なければ.env/デフォルト）
_env_jma_code = os.getenv('JMA_AREA_CODE', '').strip()

if LATITUDE and LONGITUDE and not _env_jma_code:
    # 緯度経度があり手動指定がない場合は自動判定
    JMA_AREA_CODE, _jma_pref_name = get_jma_area_code_from_coords(LATITUDE, LONGITUDE)
    print(f"📍 気象庁エリアを自動判定: {_jma_pref_name} ({JMA_AREA_CODE})")
elif _env_jma_code:
    JMA_AREA_CODE = _env_jma_code
else:
    JMA_AREA_CODE = '130000'

# APIエンドポイント
OPENWEATHER_API_URL = 'https://api.openweathermap.org/data/2.5/weather'
OPENWEATHER_FORECAST_URL = 'https://api.openweathermap.org/data/2.5/forecast'
OPENWEATHER_AIR_POLLUTION_URL = 'https://api.openweathermap.org/data/2.5/air_pollution'
LINE_MESSAGING_API_URL = 'https://api.line.me/v2/bot/message/push'
JMA_WEATHER_URL = f'https://www.jma.go.jp/bosai/forecast/data/forecast/{JMA_AREA_CODE}.json'
