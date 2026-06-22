@echo off
echo ========================================
echo 天気痛マネジメントアプリ - セットアップ
echo ========================================
echo.

REM 依存パッケージのインストール
echo [1/3] 依存パッケージをインストールしています...
pip install -r requirements.txt
if errorlevel 1 (
    echo エラー: パッケージのインストールに失敗しました
    pause
    exit /b 1
)
echo.

REM .envファイルの作成
echo [2/3] 設定ファイルを作成しています...
if not exist .env (
    copy .env.example .env
    echo .envファイルを作成しました
) else (
    echo .envファイルは既に存在します
)
echo.

REM 設定の案内
echo [3/3] 設定を行ってください
echo ========================================
echo.
echo 次の手順で設定を完了してください:
echo.
echo 1. OpenWeatherMap APIキーを取得
echo    https://openweathermap.org/
echo.
echo 2. LINE Messaging API チャネルを作成
echo    https://developers.line.biz/
echo    - チャネルアクセストークン（長期）を発行
echo    - 公式アカウントを友だち追加
echo    - ユーザーIDを取得（Webhook経由）
echo.
echo 3. .envファイルを編集してAPIキーを設定
echo    notepad .env
echo.
echo 4. アプリを起動
echo    python weather_app.py
echo.
echo ========================================
echo セットアップが完了しました！
echo ========================================
pause
