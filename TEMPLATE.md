# Unity 向け GitHub Actions テンプレート

## 初期設定

1. Unity プロジェクトをリポジトリ直下に置く。サブフォルダーを使う場合は、`.github/project.json` の `unity_project_path` に相対パスを指定する。
2. `app_name`（表示名）、`app_exe_name`（拡張子なしの ASCII 実行ファイル名）、`app_id`（インストール先名）、`app_publisher`（発行者）を設定する。Discord の見出しは `workflow_display_name`。
3. Git LFS をセットアップし、Actions Secrets に `UNITY_EMAIL`、`UNITY_PASSWORD`、`UNITY_LICENSE` を登録する。Discord を使う場合は `DISCORD_WEBHOOK_URL` も登録する。

Pages を使う場合は、リポジトリの Settings → Pages で Source を **GitHub Actions** にする。タグからの Pages 配布を停止する場合は `deploy_pages_on_release` を `false` にする。手動の Pages 配布は引き続き使える。OGP は `.github/index/meta.yml` と `.github/index/icon.png` で設定する。

以前のテンプレートから移行する場合は、`.github/project.yml` の設定値を `.github/project.json` に移す。

## Actions の使い方

| ワークフロー | 操作と結果 |
|---|---|
| **Build for Download** | Windows、unityroom 用 WebGL、macOS から選ぶ。公開処理は行わず、実行画面の Artifacts から取得する。macOS は中の `macOS.tar.gz` も展開する。 |
| **Deploy to GitHub Pages** | 配信したいブランチで手動実行する。WebGL をビルドし、Summary に公開 URL を表示する。 |
| **Publish GitHub Release** | `v1.2.3` 形式のタグを push するか、手動実行で公開状態を選ぶ。Windows のインストーラーと ZIP を配布する。タグに接尾辞がある場合はプレリリースにする。 |
| **Check Project** | PR または手動実行で、Unity の JSON・バージョン・meta・GUID と C# の書式・規約を検査する。 |

- **Unity Editor バージョン**は既定で `ProjectSettings/ProjectVersion.txt`。手動フォームの `unity_version` で、その実行だけ上書きできる。
- **ゲームのバージョン**は既定で Unity の Project Settings → Player → Version。手動フォームの `player_version` で、その実行だけ上書きできる。タグ実行ではタグのバージョンを使う。明示する場合と GitHub Release を作る場合は `1.2.3` または `1.2.3-beta.1` の形式を使う。
- **unityroom** は専用の Web Build Profile を Unity で作り、Unity プロジェクトからの相対パスを `unityroom_build_profile` に指定する。Development Build はオフ、Compression Format は Gzip、Decompression Fallback はオフ。Pages でも専用設定を使う場合は `pages_build_profile` に指定する。 [unityroom のビルド手順](https://help.unityroom.com/unityroom-351dc3ed5de980eebd79eef3b153be31)
- macOS の対象バックエンドやネイティブプラグインによってはランナー構成の調整が必要。公開用の署名・公証は別途設定する。

## C# の規約とエディター設定

規則の正本は [`.editorconfig`](.editorconfig)。Allman、波括弧、アクセス修飾子、組み込み型、命名の設定に診断 ID と説明を付けている。VS Code では Microsoft の C# 拡張を使い、Unity からプロジェクトファイルを生成して Unity プロジェクトを開くと、Roslyn が規則を読み込む。Visual Studio や Rider でも同じファイルを参照する。

CI は Unity の `Assets/` にある C# の書式と、IDE0011・IDE0040・IDE0049・IDE1006 を検査する。同梱パッケージや生成コードは対象外。プロジェクト固有の除外は `.editorconfig` と `.github/style/CodeStyle.csproj` で指定できる。型解決を伴う Unity のコンパイルはビルドワークフローで行う。C# 規約の CI は Unity ライセンスなしで動く。

## Git の設定

テキストは LF に統一する。`.bat` と `.cmd` の作業ツリーは CRLF。フォントは配置先にかかわらず拡張子で LFS に割り当て、`.meta` とライセンス文書は通常の Git で管理する。TextMesh Pro の同梱資産は GitHub の言語統計から外す。

Unity をサブフォルダーに置き、独自 asmdef から IDE プロジェクトが生成される場合は、その Unity フォルダー内の `.gitignore` に生成される `.csproj`・`.sln` の除外を追加できる。

## ワークフローの構成

`prepare-build.yml` がプロジェクト設定とバージョンを解決し、`build-unity.yml` が Unity をビルドして成果物を渡す。配布が必要な入口から `create-installer.yml`、`deploy-webgl.yml`、`notify-discord.yml` を呼ぶ。
