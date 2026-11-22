<div align="center">
  <img src="https://raw.githubusercontent.com/gofenix/fskill/main/assets/logo.svg" width="120" />
  <h1>fskill</h1>
  <p><b>gofenix のエンジニアリング習慣を、あなたのスキルに</b></p>
  <p><a href="README.md">English</a> · <a href="README_CN.md">中文</a> · <a href="README_TW.md">繁體</a> · 日本語 · <a href="README_KR.md">한국어</a> · <a href="README_DE.md">Deutsch</a> · <a href="README_FR.md">Français</a></p>
  <a href="https://github.com/gofenix/fskill/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/gofenix/fskill/test.yml?branch=main&style=flat-square&label=tests" alt="Tests"></a>
  <a href="https://github.com/gofenix/fskill/stargazers"><img src="https://img.shields.io/github/stars/gofenix/fskill?style=flat-square" alt="Stars"></a>
  <a href="https://github.com/gofenix/fskill/releases"><img src="https://img.shields.io/github/v/tag/gofenix/fskill?label=version&style=flat-square" alt="Version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg?style=flat-square" alt="License"></a>
  <a href="https://twitter.com/Higofenix"><img src="https://img.shields.io/badge/follow-gofenix-red?style=flat-square&logo=Twitter" alt="Twitter"></a>
</div>

<br/>

## スキル一覧

fskill は **8 つのスリムなワークフロー + 決定論的スクリプト** で構成され、`pstack` 風のエンジニアリング原則は各ワークフローへ直接組み込まれています。各スキルは `/name` または `$name` で開始し、`think`・`hunt`・`check` はタスクに応じて自動選択されます（残り 5 つは明示呼び出し専用）。[Waza](https://github.com/tw93/Waza)、[Matt Pocock skills](https://github.com/mattpocock/skills)、[pstack](https://github.com/cursor/plugins/tree/main/pstack) を基にしています。

| スキル | グループ | 役割 |
| :--- | :--- | :--- |
| [`/think`](skills/think/SKILL.md) | 方向を決める | 計画、価値判断、範囲分類、`grill me`、削減と型境界の設計。 |
| [`/hunt`](skills/hunt/SKILL.md) | 問題を探す | 実行時証拠に基づく根本原因特定、Red-to-Green テスト、単一仮説の指標改善。 |
| [`/check`](skills/check/SKILL.md) | 確認する | diff/PR レビュー、実動作検証、リリース可否判断、プロジェクト監査、事故台帳検証。 |
| [`/ui`](skills/ui/SKILL.md) | 画面 | 反 AI slop の UI 設計と実画面スクリーンショット検証（明示呼び出し）。 |
| [`/learn`](skills/learn/SKILL.md) [`/write`](skills/write/SKILL.md) | 読む・書く | URL/PDF 取得と一次資料調査、AI 臭除去・リリースノート（明示呼び出し）。 |
| [`/handoff`](skills/handoff/SKILL.md) [`/health`](skills/health/SKILL.md) | 次も使える | セッション引き継ぎ、Agent 設定・hooks・MCP・省トークン監査とルール削減（明示呼び出し）。 |

一覧と境界は [skills/RESOLVER.md](skills/RESOLVER.md) を参照してください。

## インストール

**Claude Code、Codex、Cursor、その他のエージェント**

```bash
npx skills add gofenix/fskill -a claude-code codex cursor -g -y
```

スキルは共通の `~/.agents/skills` ディレクトリに保存されます。Claude Code はシンボリックリンク経由で連携し、Codex、Cursor、Gemini CLI、Copilot、Amp、Kimi Code CLI など、このディレクトリを読み込む各エージェントは 8 ワークフローを読み込みます。専用ディレクトリを持つエージェントは `-a` の後にID（例：`antigravity-cli`、`qwen-code`）を指定してください。更新は `npx skills update -g -y` で行います。AIエージェントに直接インストールを依頼することも可能です：
> https://github.com/gofenix/fskill/blob/main/llms.txt を読んで fskill をインストールして

**ホストのプラグイン機能を利用する場合**（スキル名に名前空間が付きます：`/fskill:check`）：

```bash
# Claude Code（更新：claude plugin update fskill）
/plugin marketplace add gofenix/fskill
/plugin install fskill@fskill

# Codex（更新：codex plugin marketplace upgrade fskill、その後 codex plugin add fskill@fskill）
codex plugin marketplace add gofenix/fskill
codex plugin add fskill@fskill
```

**Claude Desktop**：[fskill.zip](https://github.com/gofenix/fskill/releases/latest/download/fskill.zip) をダウンロードし、Customize > Skills > "+" > Create skill からZIPをアップロードします。更新時はカードの "..." から Replace を選択し、最新のZIPを再度アップロードしてください。

**Pi**：`pi install npm:@gofenix/fskill`、更新は `pi update npm:@gofenix/fskill` で行います。

## スキルの連携

順番は自分で決めます。各スキルは自分の結果を出したら止まります。次は `/name` または `$name` で呼び出します。

**一般的なワークフロー：**

- **新機能の開発**：`/think` で設計を固める。承認後に現在のエージェントが実装し、`/check` でレビューしてマージ
- **不具合の修正**：`/hunt` で原因を特定し修正した後、`/check` で変更とリリース証拠を確認
- **調査と執筆**：`/learn` で資料を整理し、`/write` で文章を磨く

## プロジェクトコンテキスト

fskill は汎用的なエンジニアリング原則とスクリプトのみを提供します。`/check` は実行時に対象リポジトリの公開情報（README、パッケージ定義、Makefile、CI設定）とタスク要件を読み取り、非公開のパスや認証情報、トークンは読みません。詳細は [`skills/check/references/review-patterns.md`](skills/check/references/review-patterns.md) と [`skills/check/references/release-artifacts.md`](skills/check/references/release-artifacts.md) を参照してください。

## 追加ツールとルール

curl の URL は最新の GitHub リリースアセットを使います。main の最新スクリプトを使いたい場合は、コマンドの前に `FSKILL_REF=main` を指定してください。

### ステータスライン

Claude Code 向けのミニマルなステータスライン：コンテキストウィンドウ、5時間制限、7日間制限の使用率を色分け表示し、プログレスバーや余計なノイズはありません。

<div align="center">
  <img src="https://raw.githubusercontent.com/gofenix/fskill/main/assets/statusline.png" width="1000" />
</div>

```bash
(
  set -e
  FSKILL_STATUSLINE_SCRIPT="$(mktemp -t fskill-statusline.XXXXXX)"
  trap 'rm -f "$FSKILL_STATUSLINE_SCRIPT"' EXIT
  curl -fL https://github.com/gofenix/fskill/releases/latest/download/setup-statusline.sh -o "$FSKILL_STATUSLINE_SCRIPT"
  # 実行前に内容を確認：less "$FSKILL_STATUSLINE_SCRIPT"
  bash "$FSKILL_STATUSLINE_SCRIPT"
)
```

**Codex** は標準でステータスライン表示に対応しています。`~/.codex/config.toml` に追加してください：

```toml
[tui]
status_line = ["model-with-reasoning", "current-dir", "context-used", "five-hour-limit", "weekly-limit"]
status_line_use_colors = true
```

Codex は残りの枠を、上の Claude Code ステータスラインは使用済みの割合を表示します（上流がまだ `five-hour-used` / `weekly-used` を提供していないため）。

## 開発の背景

fskill は gofenix 自身のスキル集です。[tw93/Waza](https://github.com/tw93/Waza) の決定論的スクリプトと [pstack](https://github.com/cursor/plugins/tree/main/pstack) の原則重視設計を合わせ、**8 つの軽量ワークフロー**（`think`・`hunt`・`check`・`ui`・`learn`・`write`・`handoff`・`health`）に必要な原則をそのまま組み込んでいます。

各スキルは `/name` または `$name` で呼び出せます。`think`・`hunt`・`check` はタスクが合えば自動でも始まり、残り 5 つは明示的な呼び出し専用です。

## アンインストール

```bash
npx skills remove gofenix/fskill -g
rm -f ~/.claude/statusline.sh
```

ステータスラインを導入していた場合は、`~/.claude/settings.json` から `statusLine` エントリも削除してください。Claude Desktop では Customize > Skills から fskill を削除してください。

## サポート

役に立ったら、リポジトリに Star を付けるか Issue を開いてください。

## ライセンス

MIT。UI の参考資料には Apache-2.0 の内容を含みます。[Waza](https://github.com/tw93/Waza)、[Matt Pocock skills](https://github.com/mattpocock/skills)、[pstack](https://github.com/cursor/plugins/tree/main/pstack) に感謝します。UI の手法は [Impeccable](https://github.com/pbakaus/impeccable)、[taste-skill](https://github.com/Leonxlnx/taste-skill)、[apple-design](https://github.com/emilkowalski/skills) も参考に翻訳・再構成しています。元の版、変更内容、完全なライセンスはルートの [LICENSE](LICENSE) で管理します。gofenix の記載は独自の追加と変更、元の作者の記載はそれぞれ再利用した内容に適用されます。
