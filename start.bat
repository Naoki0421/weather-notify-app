@echo off
echo ========================================
echo 天気痛マネジメントアプリを起動します
echo ========================================
echo.

REM .envファイルの確認
if not exist .env (
    echo エラー: .envファイルが見つかりません
    echo setup.batを実行してセットアップを完了してください
    pause
    exit /b 1
)

REM アプリの起動
python weather_app.py

pause
