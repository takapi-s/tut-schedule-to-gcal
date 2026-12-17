# 技術スタックと選定理由

## 1. プロダクトの概要

自分の時間割を毎学期 Google Calendar に転記する手間を減らすために作りました。教務システムの時間割と科目ごとの授業明細を取得し、各回の日付・時刻・教室をカレンダーに反映します。

## 2. 技術選定の方針

- **教務システムの操作**　開発時に利用できる公式 API がなかったため、ブラウザでログインして授業情報を取得する方針にしました。
- **個人利用と学習**　自分で使うにはコマンド操作で十分でした。初めて CLI を開発してみたいという動機もありました。
- **AI を活用した開発**　HTML から抽出した値を授業データに変換する段階で、AI が生成した処理が想定どおりの形式でデータを渡しているか確認できるようにしました。

## 3. 技術スタック一覧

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

Python、CLI、Playwright、Pydantic は開発時の意図を反映しています。その他の項目は現行実装での役割を示し、以下の代替案は実装後に比較しています。

## 4. 各技術の選定理由

### Python と CLI

スクレイピングと聞いて最初に思い浮かんだのが Python でした。[CLI](../src/tut_gcal/cli.py) では、取得結果を確認する `tut-gcal fetch` とカレンダーに書き込む `tut-gcal sync` を分けています。Typer が関数をコマンドに対応させ、Rich が結果を表示します。[パッケージ設定](../pyproject.toml)ではビルドに Hatchling を使い、起動コマンドを定義しています。

Python ではブラウザ操作、HTML 解析、Google API 呼び出しを同じプロセスで記述できる。TypeScript と Playwright でも同じ分割は可能で、Web UI と型を共有する場合には利点がある。現状は CLI が中心で、移行時には HTML の解析規則と認証処理を移植する必要がある。標準の argparse は依存を減らせる一方、型注釈とは別に引数定義を書くことになる。

### Playwright と Beautiful Soup

教務システムの SSO では、利用者がブラウザでログインし、必要な多要素認証を済ませます。Playwright は認証後の遷移を待ちます。ページを開いた後も時間割の表が HTML に現れるまで待つため、画面の読み込みにかかる時間を固定する必要がありません。

[取得処理](../src/tut_gcal/scraper/fetch.py)は履修一覧から科目を特定し、科目ごとに授業明細を取得する。[ブラウザ操作](../src/tut_gcal/scraper/navigator.py)は保存済みのセッションを利用する。Playwright はクリック前に対象が操作可能になるのを待てるが、全授業の取得完了まで保証するわけではない。

[時間割](../src/tut_gcal/scraper/parser.py)と[授業明細](../src/tut_gcal/scraper/lecture_parser.py)は取得済み HTML を解析するので、サンプルだけで表の変更を検証できる。Requests ならブラウザ起動は不要だが、ログイン状態と画面遷移を HTTP で再現できることが前提になる。安定した公式 API が使えるなら、表の構造への依存を減らせる。

### Pydantic と PyYAML

例えば、AI が作った解析処理が学期を「前期」という文字列のまま返した場合、[Timetable モデル](../src/tut_gcal/models.py)の term は `spring` と `fall` だけを受け付けるため、モデル生成時に不一致を検出できます。一方、学期の取り違えや科目の欠落は、形式が正しくても起こり得ます。

[設定の読み込み](../src/tut_gcal/config.py)には PyYAML を使います。同期先のカレンダーなどを変更するときは、解析処理に手を加えずに設定ファイルを編集できます。

### Google Calendar API と OAuth 2.0

教務システムへのログインとは別に、OAuth 2.0 で Google カレンダーへのアクセスを許可します。

[OAuth 認証](../src/tut_gcal/calendar/google_auth.py)と[予定の変換](../src/tut_gcal/calendar/events.py)を分離する。[同期処理](../src/tut_gcal/calendar/sync.py)は非公開の拡張プロパティで管理対象を絞り、年度・学期・科目 ID・回数・日付からキーを作る。

| 入力と既存予定の関係 | API 操作 |
| --- | --- |
| 両方に同じキーがある | 既存 ID に patch |
| 入力にだけある | insert |
| 管理対象にだけある | delete |

同じ入力でも patch は発生する。日付変更はキー変更になるため、新規作成と旧予定削除に分かれる。ICS の一回限りの取り込みに比べ、追従更新が可能な分、認証と削除範囲の管理が必要になる。部分取得を完全な一覧として渡すと予定の誤削除につながるため、改善候補は取得件数の検証と削除前の差分表示。

## 5. 技術選定の振り返り

今後は次のケースで、誤登録や誤削除をどこまで防げるか確認します。

| ケース | 確認すること |
| --- | --- |
| 教務サイトの表が変わった | 保存済み HTML から日付・時刻・教室を正しく抽出できるか |
| AI で解析処理を変更した | 不正な形式を検出できるか。形式が正しい場合も期待する科目数と一致するか |
| 一部の明細だけ取得に失敗した | 不完全な入力を同期する前に検出し、既存予定の削除を止められるか |
| 授業日が変更された | 新しい日の予定が1件だけ残り、他の予定に影響しないか |

## 直接依存の一覧

依存定義ごとの宣言です。開発用・任意のものを含み、実行時の利用を保証しません。バージョンはリンク先を参照してください。

### [pyproject.toml](../pyproject.toml)

- dependencies · `beautifulsoup4`, `google-api-python-client`, `google-auth-oauthlib`, `playwright`, `pydantic`, `pyyaml`, `rich`, `typer`

- build-system · `hatchling`

## 比較に使った公式資料

- [requests.readthedocs.io — quickstart](https://requests.readthedocs.io/en/latest/user/quickstart/)
- [developers.google.com — list](https://developers.google.com/workspace/calendar/api/v3/reference/events/list)
- [playwright.dev — actionability](https://playwright.dev/python/docs/actionability)
