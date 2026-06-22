# LINE Messaging API セットアップガイド

LINE Notifyのサービス終了に伴い、LINE Messaging APIを使用します。
このガイドでは、ステップバイステップでセットアップ方法を説明します。

## 📋 必要なもの

- LINEアカウント
- OpenWeatherMap APIキー
- インターネット接続

## 🚀 セットアップ手順

### ステップ1: OpenWeatherMap APIキーの取得

1. [OpenWeatherMap](https://openweathermap.org/) にアクセス
2. 「Sign Up」をクリックしてアカウントを作成
3. メール認証を完了
4. ログイン後、「API keys」タブに移動
5. 表示されているデフォルトのキーをコピー（または新規作成）

⚠️ **注意**: APIキーが有効になるまで数時間かかる場合があります

### ステップ2: LINE公式アカウントとMessaging APIチャネルの作成

#### 2-1. LINE Developersにログイン

1. [LINE Developers](https://developers.line.biz/console/) にアクセス
2. LINEアカウントでログイン
3. 初回の場合、開発者登録を完了

#### 2-2. プロバイダーを作成（初回のみ）

1. コンソール画面で「作成」をクリック
2. プロバイダー名を入力（例: 個人開発）
3. 「作成」をクリック

#### 2-3. Messaging APIチャネルを作成

1. 作成したプロバイダーを選択
2. 「新規チャネル作成」→「Messaging API」を選択
3. 以下の情報を入力:
   - **チャネルの種類**: Messaging API
   - **プロバイダー**: 作成したプロバイダー
   - **会社・事業者の所在国・地域**: 日本
   - **チャネル名**: 天気痛アプリ（任意の名前）
   - **チャネル説明**: 気圧変化を通知するアプリ
   - **大業種**: 個人
   - **小業種**: 個人（その他）
4. 利用規約に同意して「作成」をクリック

#### 2-4. チャネルアクセストークンの発行

1. 作成したチャネルの「Messaging API設定」タブに移動
2. 「チャネルアクセストークン（長期）」セクションまでスクロール
3. 「発行」ボタンをクリック
4. 表示されたトークンをコピーして安全な場所に保存

⚠️ **重要**: このトークンは一度しか表示されません！

#### 2-5. Webhook設定（オプションだが推奨）

1. 同じ「Messaging API設定」タブで:
   - **応答メッセージ**: オフ（重要）
   - **あいさつメッセージ**: お好みで
   - **Webhook**: 後で設定（ユーザーID取得時に必要）

### ステップ3: ユーザーIDの取得

[webhook.site](https://webhook.site/) を使って簡単にユーザーIDを取得します。

1. [webhook.site](https://webhook.site/) にアクセス
2. 表示された「Your unique URL」をコピー（例: `https://webhook.site/xxxxx-xxxxx`）
3. [LINE Developers Console](https://developers.line.biz/console/) で作成したチャネルを開く
4. 「Messaging API設定」タブで以下を設定:
   - **Webhook URL**: コピーしたURL（そのまま貼り付け）
   - **Webhookの利用**: オン
   - **検証**: 不要（スキップ）
5. 同じページの「**応答メッセージ**」を**オフ**に設定（重要！）
6. QRコードまたはLINE IDから**LINE公式アカウントを友だち追加**
7. 公式アカウントに**任意のメッセージを送信**（「こんにちは」など）
8. webhook.siteのページに戻り、受信したデータを確認
9. 左側のリクエスト一覧から最新のPOSTリクエストをクリック
10. 右側の「Raw Content」または「JSON」タブで以下を探す:
    ```json
    "events": [
      {
        "source": {
          "userId": "Uxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
        }
      }
    ]
    ```
11. この `userId` の値（`U` で始まる文字列）があなたのユーザーIDです！

✅ **取得できたら**: このIDを `.env` ファイルの `LINE_USER_ID` に設定してください

### ステップ4: 環境変数の設定

1. `.env.example` を `.env` にコピー:
```powershell
Copy-Item .env.example .env
```

2. `.env` ファイルを編集:
```powershell
notepad .env
```

3. 以下の情報を入力:
```env
# OpenWeatherMap API Key
OPENWEATHER_API_KEY=あなたのOpenWeatherMapキー

# LINE Messaging API
LINE_CHANNEL_ACCESS_TOKEN=あなたのチャネルアクセストークン
LINE_USER_ID=あなたのユーザーID

# 位置情報
CITY=Tokyo

# 気圧低下の閾値（hPa）
PRESSURE_DROP_THRESHOLD=5

# チェック間隔（分）※60分推奨（無料枠対策）
CHECK_INTERVAL_MINUTES=60
```

### ステップ5: アプリのテスト

```powershell
# 現在の天気を即座に確認（通知なし）
python weather_app.py --now
```

エラーがなければ、天気情報が表示されます。

### ステップ6: 監視を開始

```powershell
# 定期監視モードで起動
python weather_app.py
```

気圧が大きく低下すると、LINEに通知が届きます！

## 🔧 トラブルシューティング

### 「Invalid access token」エラー

- チャネルアクセストークンが正しくコピーされているか確認
- トークンが発行されてから時間が経っている場合、再発行を試す

### 「Invalid reply token」エラー

- ユーザーIDが正しいか確認
- 公式アカウントを友だち追加しているか確認

### 通知が届かない

1. 公式アカウントをブロックしていないか確認
2. .envファイルのLINE_USER_IDが正しいか確認
3. LINEアプリの通知設定を確認
4. 手動テスト: `python weather_app.py --now` で天気情報が表示されるか確認

### API制限エラー

- OpenWeatherMap: 無料枠（60回/分）を超えていないか確認
- LINE Messaging API: 月200通を超えていないか確認
  → CHECK_INTERVAL_MINUTESを60以上に設定

## 💡 ヒント

### 複数人に通知を送る

`.env` ファイルで複数のユーザーIDをカンマ区切りで指定:
```env
LINE_USER_ID=USER_ID1,USER_ID2,USER_ID3
```

### 無料枠を最大限活用

チェック間隔を60分に設定すると:
- 1日24回 × 30日 = 720回/月
- 気圧低下時のみ通知されるため、実際の通知数はさらに少ない

### デバッグモード

コンソールに詳細なログを表示しているため、エラーが発生した場合は
ターミナルの出力を確認してください。

## 📞 サポート

問題が解決しない場合は、以下を確認してください:
- [LINE Messaging API ドキュメント](https://developers.line.biz/ja/docs/messaging-api/)
- [OpenWeatherMap FAQ](https://openweathermap.org/faq)

Happy weather monitoring! 🌤️
