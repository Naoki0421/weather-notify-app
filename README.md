# 🌡️ 天気痛マネジメントアプリ

気圧変化を監視して、天気痛（気圧の変化による頭痛・体調不良）をマネジメントするための総合天気アプリです。
低気圧を感知すると自動的にLINEに通知します。

> ⚠️ **重要なお知らせ**: LINE Notifyは2025年3月31日にサービス終了しました。
> このアプリはLINE Messaging APIを使用しています（無料枠: 月200通）。

## 📋 機能

- ✅ **気圧監視**: 定期的に気圧をチェックし、大きな低下を検知
- ✅ **LINE通知**: 気圧が閾値以上低下したら自動でLINE通知
- ✅ **総合天気情報**:
  - 🌡️ 気圧（現在値と変化量）
  - ☁️ 天気
  - 🌡️ 気温・体感温度
  - 💨 風向・風速
  - 🌫️ 大気質（PM10で黄砂指標）
- ✅ **無料API**: OpenWeatherMapとLINE Messaging APIの無料枠を使用
- ✅ **リアルタイム更新**: 設定可能な間隔で自動更新

## � プロジェクト構成

```
weather-notify-app/
├── weather_app.py          # メインアプリケーション
├── config.py               # 設定管理
├── get_user_id.py          # LINE ユーザーID取得ツール
├── requirements.txt        # 依存パッケージ
├── .env.example            # 環境変数のテンプレート
├── .gitignore             # Git除外設定
├── README.md              # このファイル
├── SETUP_GUIDE.md         # 詳細なセットアップガイド
├── QUICK_USERID_GUIDE.md  # ユーザーID取得の簡単ガイド
├── setup.bat              # Windowsセットアップスクリプト
└── start.bat              # Windows起動スクリプト
```

## �🚀 セットアップ

**📖 詳細なセットアップ手順は [SETUP_GUIDE.md](SETUP_GUIDE.md) をご覧ください**

**⚡ ユーザーID取得の簡単ガイド: [QUICK_USERID_GUIDE.md](QUICK_USERID_GUIDE.md)**

### 1. 必要なAPIキーの取得

#### OpenWeatherMap API キー（無料）
1. [OpenWeatherMap](https://openweathermap.org/) にアクセス
2. アカウントを作成（Sign Up）
3. API keysページからAPIキーをコピー
4. 無料プラン: 60回/分、1,000,000回/月まで

**注意**: APIキー発行後、有効になるまで数時間かかる場合があります。

#### LINE Messaging API（無料枠あり）

**簡単3ステップ**:

1. **チャネル作成**: [LINE Developers](https://developers.line.biz/) でMessaging APIチャネルを作成
2. **トークン発行**: チャネルアクセストークン（長期）を発行
3. **ユーザーID取得**: [webhook.site](https://webhook.site/) を使って簡単に取得
   - 詳しくは → **[QUICK_USERID_GUIDE.md](QUICK_USERID_GUIDE.md)**

**無料枠**: 月200通まで無料（1時間ごとのチェックなら十分）

### 2. インストール

```powershell
# 依存パッケージのインストール
pip install -r requirements.txt
```

### 3. 環境設定

`.env.example` を `.env` にコピーして、APIキーを設定します。

```powershell
# .envファイルを作成
Copy-Item .env.example .env
```

`.env` ファイルを編集して、APIキーと設定を入力：

```env
# OpenWeatherMap API Key
OPENWEATHER_API_KEY=あなたのAPIキー

# LINE Messaging API
LINE_CHANNEL_ACCESS_TOKEN=あなたのチャネルアクセストークン
LINE_USER_ID=あなたのユーザーID

# 位置情報（都市名または緯度経度）
CITY=Tokyo
# または
# LATITUDE=35.6762
# LONGITUDE=139.6503

# 気圧低下の閾値（hPa）
PRESSURE_DROP_THRESHOLD=5

# チェック間隔（分）
CHECK_INTERVAL_MINUTES=30

# 気象庁エリアコード（東京=130000、大阪=270000など）
JMA_AREA_CODE=130000
```

## 💻 使い方

### 定期監視モード（推奨）

```powershell
python weather_app.py
```

設定した間隔で自動的に気圧をチェックし、大きな低下があればLINE通知します。
`Ctrl+C` で終了できます。

### 手動確認モード

```powershell
python weather_app.py --now
```

現在の天気情報を即座に表示します（通知は送信されません）。

## 📊 表示される情報

```
🌤️ 総合天気情報 🌤️
━━━━━━━━━━━━━━━
📍 地域: Tokyo
🕐 時刻: 2026/02/24 22:00

【気圧】
  現在: 1013 hPa
  変化: 📉 -6.2 hPa
  ⚠️ 気圧が大きく低下しています！
  天気痛にご注意ください

【天気・気温】
  天気: 曇りがち
  気温: 8.5°C
  体感: 6.2°C
  湿度: 65%

【風】
  風向: 北東
  風速: 3.2 m/s

【大気質】
  状態: 良好
  PM10: 25.3 μg/m³
```

## ⚙️ カスタマイズ

### 気圧低下の閾値を変更

`.env` ファイルの `PRESSURE_DROP_THRESHOLD` を変更します。
デフォルトは5 hPaですが、感度を調整できます。

```env
# より敏感に検知（3 hPa以上で通知）
PRESSURE_DROP_THRESHOLD=3

# 大きな変化のみ検知（8 hPa以上で通知）
PRESSURE_DROP_THRESHOLD=8
```

### チェック間隔を変更

```env
# 15分ごとにチェック
CHECK_INTERVAL_MINUTES=15

# 1時間ごとにチェック
CHECK_INTERVAL_MINUTES=60
```

### 位置情報の設定

都市名で指定：
```env
CITY=Osaka
CITY=Fukuoka
```

緯度経度で指定（より正確）：
```env
LATITUDE=35.6762
LONGITUDE=139.6503
```

## 🔧 トラブルシューティング

### API キーのエラー
```
エラー: OPENWEATHER_API_KEY が設定されていません
```
→ `.env` ファイルにAPIキーが正しく設定されているか確認してください。

### LINE通知が届かない
1. LINE Messaging APIのチャネルアクセストークンが正しいか確認
2. ユーザーIDが正しいか確認
3. 公式アカウントを友だち追加しているか確認
4. チャットをブロックしていないか確認
5. Messaging API設定で「応答メッセージ」を無効にしているか確認

### 位置情報が見つからない
```
天気情報の取得に失敗: 404
```
→ 都市名のスペルを確認するか、緯度経度で指定してください。

## 📱 バックグラウンド実行

### Windows Task Schedulerで定期実行

1. タスクスケジューラを開く
2. 「基本タスクの作成」を選択
3. トリガー: システム起動時
4. 操作: プログラムの開始
   - プログラム: `python`
   - 引数: `C:\Users\Naoki\weather-notify-app\weather_app.py`
   - 開始: `C:\Users\Naoki\weather-notify-app`

### サーバーでの常駐実行（Linux）

```bash
# tmuxやscreenを使用
tmux new -s weather
python weather_app.py

# デタッチ: Ctrl+B → D
```

## 📖 API制限について

### OpenWeatherMap（無料プラン）
- 60回/分
- 1,000,000回/月

30分間隔でチェックする場合：
- 1日48回 × 30日 = 1,440回/月（十分余裕あり）

### LINE Messaging API（無料プラン）
- 月200通まで無料

30分間隔でチェックする場合：
- 1日48回 × 30日 = 1,440回/月（無料枠超過）

**推奨設定**: チェック間隔を**60分**に設定
- 1日24回 × 30日 = 720回/月（余裕あり）

または、気圧低下時のみ通知するので、実際の通知回数はかなり少なくなります。

## 🛡️ 免責事項

- このアプリは天気痛の予防を補助するものであり、医療的なアドバイスではありません
- 気圧データはAPIからの情報であり、完全な正確性を保証するものではありません
- 体調に異常を感じた場合は医療機関にご相談ください

## 📝 ライセンス

MIT License

## 🤝 貢献

問題や改善案があれば、お気軽にご連絡ください！
