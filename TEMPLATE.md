# Unity 向け GitHub Actions テンプレート

## 初期設定

1. Unity プロジェクトをリポジトリ直下に置く。サブフォルダーを使う場合は、`.github/project.json` の `unity_project_path` に相対パスを指定する。
2. `app_name`（表示名）、`app_exe_name`（拡張子なしの ASCII 実行ファイル名）、`app_id`（インストール先名）、`app_publisher`（発行者）を設定する。Discord の見出しは `workflow_display_name`。
3. Git LFS をセットアップし、Actions Secrets に `UNITY_EMAIL`、`UNITY_PASSWORD`、`UNITY_LICENSE` を登録する。Discord を使う場合は `DISCORD_WEBHOOK_URL` も登録する。

以前のテンプレートから移行する場合は、`.github/project.yml` の設定値を `.github/project.json` に移す。

### Git のハッシュ方式

Actions のチェックアウトは SHA-1 と SHA-256 の両方のリポジトリに対応する。SHA-256 の新規リポジトリを作る場合は、GitHub の作成画面で SHA-256 を選び、Git 2.41 以降でクローンする。既存の SHA-1 の履歴はそのまま push できない。ファイル一式を作成先へコピーし、新しくコミットする。 [GitHub の SHA-256 リポジトリ仕様](https://docs.github.com/en/repositories/creating-and-managing-repositories/about-repositories#about-sha-256-repositories)

## Actions の使い方

**Actions → ▶ START HERE - Unity Build & Publish → Run workflow** を開く。Windows と WebGL はそれぞれ一つのモードを選び、必要なものを同じ実行に含められる。Windows・WebGL を使わない場合は `Skip` のままにする。

| 入力 | 選んだときの動作 |
|---|---|
| **Windows output** | `ZIP` はポータブル ZIP。 `ZIP and Installer` は同じビルドから ZIP と Inno Setup インストーラーを作る。 `GitHub Release - …` は両方を作り、選んだ公開状態（下書き・通常公開・プレリリース）で Release に添付する。 |
| **WebGL output** | `Download for unityroom` は投稿用ビルドをダウンロードできる。 `Deploy to GitHub Pages` は Pages に公開し、Summary に URL を出す。 `Download for unityroom and Deploy to Pages` は両方を行う。 |
| **Download macOS build** | macOS ビルドを追加する。Actions の成果物を展開し、中の `macOS.tar.gz` も macOS で展開する。 |
| **Check Unity metadata and C# style** | Unity の設定・meta・GUID と C# の規約を検査する。検査だけでも実行できる。PR でも `CI - Check Project` が自動で動く。 |

**成果物**は実行結果の **Summary → Artifacts** から取得する。Windows の ZIP とインストーラーは別々にダウンロードできる。Actions がダウンロード時に付ける外側の ZIP を展開すると、配布用の `.zip` または `.exe` がある。Pages の公開だけを選んだときは、デプロイ用の一時成果物だけを作る。

- **Unity Editor バージョン**は既定で `ProjectSettings/ProjectVersion.txt`。手動フォームの `unity_version` で、その実行だけ上書きできる。
- **ゲームのバージョン**は既定で Unity の Project Settings → Player → Version。手動フォームの `player_version` で、その実行だけ上書きできる。タグ実行ではタグのバージョンを使う。上書きする場合と GitHub Release を作る場合は `1.2.3` または `1.2.3-beta.1` の形式を使う。
- **unityroom** 用には Web Build Profile を作り、Unity プロジェクトからの相対パスを `unityroom_build_profile` に指定する。Development Build はオフ、Compression Format は Gzip、Decompression Fallback はオフ。 [unityroom のビルド手順](https://help.unityroom.com/unityroom-351dc3ed5de980eebd79eef3b153be31)
- **Pages** を使う場合は、リポジトリの Settings → Pages で Source を **GitHub Actions** にする。専用設定を使う場合は `pages_build_profile` に指定する。OGP は `.github/index/meta.yml` と `.github/index/icon.png` で設定する。unityroom 用と Pages 用を同時に選ぶと、それぞれの設定で WebGL をビルドする。
- **macOS** の対象バックエンドやネイティブプラグインによってはランナー構成の調整が必要。公開用の署名・公証は別途設定する。

### タグから自動配布する場合

`v1.2.3` 形式のタグを push すると、`.github/project.json` の設定に従って配布する。既定は Windows の GitHub Release のみ。WebGL だけの作品なら `release_windows_on_tag` を `false`、`deploy_pages_on_release` を `true` にする。どちらも `false` ならタグではビルドも配布も行わない。接尾辞付きのタグで Windows 版を出す場合はプレリリースになる。

## C# の規約とエディター設定

規則の正本は [`.editorconfig`](.editorconfig)。Allman、波括弧、アクセス修飾子、組み込み型、命名の設定に診断 ID と説明を付けている。VS Code では Microsoft の C# 拡張を使い、Unity からプロジェクトファイルを生成して Unity プロジェクトを開くと、Roslyn が規則を読み込む。Visual Studio や Rider でも同じファイルを参照する。

CI は Unity の `Assets/` にある C# の書式と、IDE0011・IDE0040・IDE0049・IDE1006 を検査する。同梱パッケージや生成コードは対象外。プロジェクト固有の除外は `.editorconfig` と `.github/style/CodeStyle.csproj` で指定できる。型解決を伴う Unity のコンパイルはビルドワークフローで行う。C# 規約の CI は Unity ライセンスなしで動く。

## Git の設定

テキストは LF に統一する。`.bat` と `.cmd` の作業ツリーは CRLF。フォントは配置先にかかわらず拡張子で LFS に割り当て、`.meta` とライセンス文書は通常の Git で管理する。TextMesh Pro の同梱資産は GitHub の言語統計から外す。

Unity をサブフォルダーに置き、独自 asmdef から IDE プロジェクトが生成される場合は、その Unity フォルダー内の `.gitignore` に生成される `.csproj`・`.sln` の除外を追加できる。

## ワークフローの構成

`unity.yml` が手動実行とタグ実行の入口。選択とプロジェクト設定を確認し、一覧で `Internal -` が付いたワークフローを呼ぶ。Unity のセットアップとビルド手順は `.github/actions/build-unity/action.yml` で共有する。
