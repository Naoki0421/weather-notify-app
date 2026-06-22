@echo off
echo ========================================
echo 天気痛マネジメントアプリ - GUI起動
echo ========================================
echo.

python weather_gui.py

if errorlevel 1 (
    echo.
    echo エラーが発生しました
    pause
)
