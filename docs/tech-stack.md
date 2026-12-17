# 技術選定

自分の時間割を毎学期 Google Calendar に転記する手間を減らすために作りました。

## 開発の背景と設計

開発時に利用できる教務システムの公式 API がなかったため、最初からスクレイピングを想定して Python を選びました。主な利用者は開発者自身です。初めて CLI を作ってみたいという学習目的もあり、コマンドで操作する形にしました。

時間割の一覧だけでは各回の開催日が分かりません。Playwright でログイン後の一覧と授業明細を取得し、Beautiful Soup で別々に解析します。Google Calendar 側では自分で作った他の予定を巻き込まないように、同期対象を管理用の印で絞ります。

開発の背景は開発者の説明に基づきます。以下の代替案は事後比較です。個々のライブラリについて、明記したもの以外は採用時の比較の有無や決め手が不明です。

## 処理の流れと事後比較

### Python と CLI

[CLI](../src/tut_gcal/cli.py) では Typer が関数の引数をコマンドの入力に対応させ、Rich が結果を表示する。[設定](../src/tut_gcal/config.py)には YAML、[授業モデル](../src/tut_gcal/models.py)には Pydantic を使う。文字列を授業データに変換する段階で形式を検査できるが、取得できた科目数が正しいかは型だけでは判断できない。

Python ではブラウザ操作、HTML 解析、Google API 呼び出しを同じプロセスで記述できる。TypeScript と Playwright でも同じ分割は可能で、Web UI と型を共有する場合には利点がある。現状は CLI が中心で、移行時には HTML の解析規則と認証処理を移植する必要がある。標準の argparse は依存を減らせる一方、型注釈とは別に引数定義を書くことになる。

### Playwright と Beautiful Soup の分担

[取得処理](../src/tut_gcal/scraper/fetch.py)は履修一覧から科目を特定し、科目ごとに授業明細を取得する。[ブラウザ操作](../src/tut_gcal/scraper/navigator.py)は保存済みのセッションを利用する。Playwright はクリック前に対象が操作可能になるのを待てるが、全授業の取得完了まで保証するわけではない。

[時間割](../src/tut_gcal/scraper/parser.py)と[授業明細](../src/tut_gcal/scraper/lecture_parser.py)は取得済み HTML を解析するので、サンプルだけで表の変更を検証できる。Requests ならブラウザ起動は不要だが、ログイン状態と画面遷移を HTTP で再現できることが前提になる。安定した公式 API が使えるなら、表の構造への依存を減らせる。

### Google Calendar の同期

[OAuth 認証](../src/tut_gcal/calendar/google_auth.py)と[予定の変換](../src/tut_gcal/calendar/events.py)を分離する。[同期処理](../src/tut_gcal/calendar/sync.py)は非公開の拡張プロパティで管理対象を絞り、年度・学期・科目 ID・回数・日付からキーを作る。

| 入力と既存予定の関係 | API 操作 |
| --- | --- |
| 両方に同じキーがある | 既存 ID に patch |
| 入力にだけある | insert |
| 管理対象にだけある | delete |

同じ入力でも patch は発生する。日付変更はキー変更になるため、新規作成と旧予定削除に分かれる。ICS の一回限りの取り込みに比べ、追従更新が可能な分、認証と削除範囲の管理が必要になる。部分取得を完全な一覧として渡すと予定の誤削除につながるため、改善候補は取得件数の検証と削除前の差分表示。

## 直接依存の一覧

依存定義ごとの宣言です。開発用・任意のものを含み、実行時の利用を保証しません。バージョンはリンク先を参照してください。

### [pyproject.toml](../pyproject.toml)

- dependencies · `beautifulsoup4`, `google-api-python-client`, `google-auth-oauthlib`, `playwright`, `pydantic`, `pyyaml`, `rich`, `typer`

- build-system · `hatchling`

## 比較に使った公式資料

- [requests.readthedocs.io — quickstart](https://requests.readthedocs.io/en/latest/user/quickstart/)
- [developers.google.com — list](https://developers.google.com/workspace/calendar/api/v3/reference/events/list)
- [playwright.dev — actionability](https://playwright.dev/python/docs/actionability)
