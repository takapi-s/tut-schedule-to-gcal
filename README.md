# tut-schedule-to-gcal

豊橋技術科学大学 教務情報システム（KYOMU）の時間割を取得し、Google Calendar に授業予定として登録する CLI ツールです。

各科目の `LectureList.aspx`（授業明細スケジュール）から **日付・時刻・教室** を取得し、回ごとにカレンダーへ登録します。

## 技術選定

自分の時間割を毎学期転記する手間を減らすために作りました。個人利用にはコマンド操作で十分で、CLI 開発を経験したいという目的もありました。

| 技術スタック | 選定理由 |
| --- | --- |
| Python | 教務サイトのスクレイピングを想定し、その用途で最初に思い浮かんだ言語だったため。 |
| Playwright | ブラウザで手動ログインした状態を再利用し、時間割の表が表示されるまで待つため。 |
| Beautiful Soup | 取得済みの HTML から授業日・時刻・教室を抽出するため。 |
| Pydantic | AI が生成した処理が返すデータを、授業モデルの型や制約に照らして検証するため。 |
| Typer | Python の関数をログイン・取得・同期などのコマンドとして公開するため。 |
| Rich | 取得結果をターミナルで読みやすく表示するため。 |
| PyYAML | カレンダーなどの設定をコードから分離するため。 |
| Google Calendar API | 授業予定を照合し、追加・更新・削除するため。 |
| OAuth 2.0 | 自分の Google カレンダーへのアクセスをアプリに許可するため。 |
| Hatchling | CLI を Python パッケージとして配布・インストールできる形にするため。 |

[仕組み・代替案・依存関係](docs/tech-stack.md)

## コマンド

```bash
tut-gcal login        # 教務システムにログイン
tut-gcal auth-google  # Google 認証（初回のみ）
tut-gcal fetch        # 時間割 + 授業明細を表示
tut-gcal sync         # Google Calendar に同期
```

引数は基本的に不要です。設定は同梱の `config.yaml` を編集してください。

## セットアップ

```bash
cd tut-schedule-to-gcal
python -m venv .venv
.venv\Scripts\activate
pip install -e .
playwright install chromium
tut-gcal login
tut-gcal auth-google
tut-gcal sync
```

### 設定

`config.yaml` の主な項目:

- `google.calendar_id` — 同期先カレンダー（デフォルト: `primary`）
- `event_prefix` — イベント名の接頭辞（デフォルト: `[TUT]`）
- `term` / `half` — 同期する学期
- `headless` — スクレイピング時のヘッドレスモード

### Google Calendar 認証（初回のみ）

OAuth 2.0（デスクトップアプリ）を使います。初回は GCP で OAuth クライアントを作成してください。

1. [Google Cloud Console](https://console.cloud.google.com/) でプロジェクトを作成
2. Google Calendar API を有効化
3. OAuth 同意画面を設定（テストユーザーに自分の Gmail を追加）
4. OAuth クライアント ID（**デスクトップアプリ**）を作成して JSON をダウンロード
5. 次のいずれか:
   - プロジェクトルートに `credentials.json` として配置（対話スキップ）
   - `tut-gcal auth-google` を実行し、JSON のパスを入力（`credentials.json` に自動保存）

トークンは `~/.tut-gcal/token.json` に保存されます。
2回目以降は保存済みトークンを自動再利用し、期限切れ時は自動更新されます。

> **Note:** OAuth クライアント情報は GitHub の secret 検出によりリポジトリに含められません。
> rclone のように組み込む方式は公開リポジトリでは使えないため、初回のみ各自で設定してください。

代替として、環境変数 `TUT_GCAL_GOOGLE_CLIENT_ID` / `TUT_GCAL_GOOGLE_CLIENT_SECRET` や
`config.yaml` の `google.client_id` / `google.client_secret` でも指定できます。

## 動作の流れ

1. `RegistList.aspx` から時間割グリッドを取得
2. 履修中の各科目について `LectureList.aspx` を取得
3. 授業日・時刻・教室をパース
4. Google Calendar に **各回ごとの予定** として登録

## 注意事項

- 本ツールは非公認です。利用は自己責任でお願いします。
- セッションは約 60 分で切れることがあります。エラー時は `tut-gcal login` を再実行してください。
- 教室が未設定の科目もあります。

## フィードバック

バグ報告・機能要望・Pull Request は Issue / Pull Request で歓迎します。

## ライセンス

MIT
