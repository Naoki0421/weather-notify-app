"""
LINE Messaging API ユーザーID取得ツール
公式アカウントを友だち追加した後、このスクリプトを実行してメッセージを送信すると
ユーザーIDを取得できます。
"""
from flask import Flask, request, jsonify
import threading
import time

app = Flask(__name__)
received_user_ids = []

@app.route('/webhook', methods=['POST'])
def webhook():
    """Webhookエンドポイント"""
    try:
        data = request.get_json()
        print("\n" + "="*60)
        print("Webhookイベントを受信しました！")
        print("="*60)
        
        if 'events' in data:
            for event in data['events']:
                if 'source' in event and 'userId' in event['source']:
                    user_id = event['source']['userId']
                    if user_id not in received_user_ids:
                        received_user_ids.append(user_id)
                    
                    print(f"\n✅ ユーザーIDを取得しました:")
                    print(f"   {user_id}")
                    print("\nこのIDを .env ファイルの LINE_USER_ID に設定してください")
                    print(f"\nLINE_USER_ID={user_id}")
                    print("\n" + "="*60)
        
        return jsonify({'status': 'ok'}), 200
    except Exception as e:
        print(f"エラー: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """ヘルスチェック"""
    return jsonify({'status': 'ok', 'received_ids': received_user_ids}), 200

def run_server():
    """サーバーを起動"""
    print("\n" + "="*60)
    print("LINE ユーザーID取得サーバーを起動しました")
    print("="*60)
    print("\n次の手順でユーザーIDを取得してください:\n")
    print("1. ngrokをインストール (https://ngrok.com/)")
    print("   または")
    print("   CloudflareのQuick Tunnelsを使用")
    print("   cloudflared tunnel --url http://localhost:5000")
    print("\n2. 別のターミナルでトンネルを起動:")
    print("   ngrok http 5000")
    print("\n3. 表示されたHTTPS URLをコピー (例: https://xxxx.ngrok.io)")
    print("\n4. LINE Developersコンソールで設定:")
    print("   - Messaging API設定 > Webhook設定")
    print("   - Webhook URL: https://xxxx.ngrok.io/webhook")
    print("   - Webhookの利用: オン")
    print("   - 応答メッセージ: オフ（推奨）")
    print("\n5. LINE公式アカウントに任意のメッセージを送信")
    print("\n6. ユーザーIDが表示されたら、.envファイルに設定")
    print("\n" + "="*60)
    print("\nサーバー起動中... (Ctrl+Cで終了)")
    print("="*60 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=False)

if __name__ == '__main__':
    try:
        run_server()
    except KeyboardInterrupt:
        print("\n\nサーバーを終了しました")
        if received_user_ids:
            print("\n取得したユーザーID:")
            for user_id in received_user_ids:
                print(f"  - {user_id}")
