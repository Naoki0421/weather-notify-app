# 簡単なユーザーID取得方法（webhook.site使用）

最も簡単にLINE Messaging APIのユーザーIDを取得する方法です。

## 手順

### 1. webhook.siteにアクセス

1. ブラウザで [https://webhook.site/](https://webhook.site/) を開く
2. 自動的に一意のURLが生成されます（例: `https://webhook.site/12345678-1234-1234-1234-123456789abc`）
3. このURLをコピーしておく

### 2. LINE Developers Consoleで設定

1. [LINE Developers Console](https://developers.line.biz/console/) にアクセス
2. 作成したMessaging APIチャネルを選択
3. 「Messaging API設定」タブを開く
4. 以下を設定:

#### Webhook設定
- **Webhook URL**: コピーしたwebhook.siteのURL（そのまま貼り付け）
  - 例: `https://webhook.site/12345678-1234-1234-1234-123456789abc`
- **Webhookの利用**: **オン**
- 「検証」ボタンは押さなくてOK

#### 応答設定（重要！）
同じページの少し下にある「LINE公式アカウント機能」セクション:
- **応答メッセージ**: **オフ**（必ずオフにする）
- **あいさつメッセージ**: お好みで（オフ推奨）

### 3. LINE公式アカウントを友だち追加

1. 同じ「Messaging API設定」タブの上部にQRコードがあります
2. スマホのLINEアプリでQRコードを読み取る
3. または、「LINE ID」の情報から検索して友だち追加

### 4. メッセージを送信

1. 友だち追加したLINE公式アカウントに**任意のメッセージを送信**
   - 例: 「こんにちは」「test」など何でもOK
2. メッセージを送信したら、すぐwebhook.siteのページを確認

### 5. ユーザーIDを確認

1. webhook.siteのページに戻る
2. 左側に新しいリクエストが表示されているはず（自動更新されます）
3. 最新のPOSTリクエストをクリック
4. 右側の「Raw Content」タブまたは「JSON」タブを開く
5. 以下のようなJSONデータを探す:

```json
{
  "destination": "...",
  "events": [
    {
      "type": "message",
      "message": {
        "type": "text",
        "id": "...",
        "text": "こんにちは"
      },
      "timestamp": 1234567890123,
      "source": {
        "type": "user",
        "userId": "U1234567890abcdef1234567890abcdef"
      },
      "replyToken": "...",
      "mode": "active"
    }
  ]
}
```

6. **`source.userId`** の値を探す
   - `U` で始まる33文字の文字列
   - 例: `U1234567890abcdef1234567890abcdef`
7. この値があなたの**ユーザーID**です！

### 6. .envファイルに設定

1. プロジェクトフォルダの `.env` ファイルを開く
2. 取得したユーザーIDを設定:

```env
LINE_USER_ID=U1234567890abcdef1234567890abcdef
```

3. ファイルを保存

## トラブルシューティング

### webhook.siteにデータが届かない

- LINE Developers Consoleで「Webhookの利用」がオンになっているか確認
- 公式アカウントをブロックしていないか確認
- もう一度メッセージを送信してみる

### JSONデータに`userId`が見つからない

- `events[0].source.userId` を探す
- データ構造を確認: `events` → `[0]` → `source` → `userId`

### 「応答メッセージ」をオフにしていない

- オンのままだと自動返信が送信されてしまいます
- LINE Developers Consoleで必ずオフにしてください

## 完了！

ユーザーIDが取得できたら、アプリのテストができます:

```powershell
# 天気情報を確認（通知なし）
python weather_app.py --now

# 監視を開始
python weather_app.py
```

おめでとうございます！🎉
