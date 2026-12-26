# rules/env.md — Environment, Architecture, and Reference

このファイルは一次情報（docs に記載のない事実）と、詳細を持つ docs へのポインタのみを載せる。手順・値の詳細は該当 docs を参照すること。

## Target environment

- **Python:** 3.14 (`pyproject.toml` `requires-python = ">=3.14"`)
- **Package manager:** uv 一本化。実行方法は `rules/toolchain.md` の「Environment setup」を参照。
- **DB:** SQLite + `sqlite-vec` 拡張

導入手順・依存パッケージ・llama.cpp ビルド: `docs/90_deployment/deployment_01_deployment.md`

```bash
export PATH="$HOME/.local/bin:$PATH"   # uv, fd, ast-grep を使うために追加
```

## Service endpoints and ports

MCP サーバ 8 種のポート一覧・役割: `docs/22_mcp/mcp_01_system_overview.md`（表）

上記に含まれないポート:

| Service | Port |
|---|---|
| `agent-llm`（LLM 本体） | 8080 |
| `embed-llm` | 8081 |
| Event Bus (`eventbus.app`) | 8015 |

ポートの正 (SSOT) は各サーバ実装の `http_port` クラス変数（`scripts/mcp_servers/server.py` 基底）と `config/agent.toml` の `[mcp_servers.*]` の `url`。個別の `config/*_mcp_server.toml` にはポート設定を持たない。8011, 8016 は未使用。

## Service management

常駐サービス（`embed-llm`/`agent-llm`/`eventbus`）の起動・ヘルスチェック手順、MCP サーバの subprocess 自動起動: `docs/90_deployment/deployment_01_deployment.md` §2.3, §2.4

```bash
tail -f /opt/llm/logs/agent.log
```

## Architecture

7 層構成（トップレベル `scripts/{agent,audit_store,db,eventbus,mcp_servers,rag,shared}/`）。`.importlinter`（リポジトリ直下）が依存方向を強制する。

```
shared  → external only（リーフ層。他レイヤーに依存しない）
db      → shared
rag     → db, shared
mcp_servers → db, shared
agent   → rag, db, shared, mcp_servers（MCP tool schema version 定数の参照のみ）
eventbus → shared（agent, mcp_servers, rag, db には依存不可）
audit_store → shared（agent, mcp_servers, rag, db には依存不可）
```

`lint-imports` で違反を検出。各レイヤーの責務・ファイル構成:

| ディレクトリ | エントリポイント docs |
|---|---|
| `scripts/agent/` | `docs/23_agent/agent_00_document-guide.md` |
| `scripts/audit_store/` | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` |
| `scripts/db/` | `docs/40_shared/shared_00_document-guide.md` |
| `scripts/eventbus/` | `docs/24_eventbus/eventbus_00_document-guide.md` |
| `scripts/mcp_servers/` | `docs/22_mcp/mcp_00_document-guide.md` |
| `scripts/rag/` | `docs/21_rag/rag_00_document-guide.md` |
| `scripts/shared/` | `docs/40_shared/shared_00_document-guide.md` |

ファイル単位の詳細一覧: `docs/01_overview/overview_00_document-guide.md`（→ `overview_02_files.md`）

Config directory resolution: `scripts/shared/config_loader.py` の `Path(__file__).resolve().parent.parent.parent / "config"`（開発時）。本番は Python ソースを持たない binary が `LLMAGENT_CONFIG_DIR=/opt/llm/config` で解決する。

`deploy/deploy.sh` は `scripts/` `tests/` `docs/` を `/opt/llm/` へ配置しない（本番は Python ソースを持たない。`scripts/` の変更は binary の再ビルドでのみ届く）。デプロイ時の Python 処理（スキーマゲート・workflow 検証・Audit Writer・取込）は `/opt/llm/bin/llmctl <module>` が実行し、開発時は `LLMCTL_BIN=deploy/dev_ctl.sh` でソースから実行する。したがって Python ファイルの追加/削除時に `deploy.sh` の更新は不要。一方 `config/*.toml` は依然として個別 `cp` 文で列挙しているため、**新規 config toml を追加したら `deploy.sh` に `cp` 行を追記する**こと。

## SQLite schema

rag・session・workflow の DDL は `scripts/db/schema_sql.py` が SSOT（`db/create_schema.py` の `create_schema()` が rag → session → workflow の順に一括作成）。eventbus.sqlite は `scripts/eventbus/schema.sql` を元に `python -m eventbus.db_tools ensure` が作成する。`SQLiteHelper(target)` で切り替える。audit.sqlite の DDL は `scripts/audit_store/ddl.py`、mcp_dedup.sqlite は `scripts/shared/mcp_dedup_schema.py`、mdq.sqlite は `scripts/shared/mdq_schema.py` が持つ。

テーブル定義・カラム詳細:

| DB | 参照先 |
|---|---|
| `rag.sqlite` | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` §5 |
| `session.sqlite` | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` §6 |
| `workflow.sqlite` | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` §7 |
| `eventbus.sqlite` | `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` |

DB 構成・接続管理の全体像: `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`。マイグレーション/スケーリング: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`。

## Config files

各 MCP サーバは自分専用の `*_mcp_server.toml` のみを読み込み、`agent.toml` は読まない（プロセス分離方針。`MCPServer.run_http()` が `ConfigLoader.restrict_to()` で強制）。MCP サーバ↔config ファイルの対応表、API キー env files (`conf.d/`): `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`

上記ドキュメントに含まれない config ファイル:

| File | Description |
|---|---|
| `config/agent.toml` | AgentREPL 専用設定。DB パス、embed/llm URL、RAG パラメータ、tool definitions、`mcp_servers.*`、`tool_safety_tiers`、`system_prompts` 等 |
| `config/eventbus.toml` | Event Bus 設定。`port`(8015), `db_path`, `storage_dir`, `deadletter_dir`, `max_retry` |
| `config/crawler.toml` | `rag/ingestion/crawler.py` 専用設定 |
| `config/chunk_splitter.toml` | `rag/ingestion/chunk_splitter.py` 専用設定 |
| `config/ingester.toml` | `rag/ingestion/ingester.py` 専用設定 |
| `config/workflows/default.json` | ワークフロー定義。デプロイ時に存在チェック・スキーマ検証・SHA256 照合が行われる必須アーティファクト |

agent.toml の全設定項目・ホットリロード可否・分類: `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` 以降（`agent_08_02〜04`）

## Reference documents

| File | Content |
|---|---|
| `docs/00_index.md` | ドキュメント全体索引 |
| `docs/01_overview/overview_00_document-guide.md` | システム全体のアーキテクチャ・ファイル構成索引 |
| `docs/90_deployment/deployment_01_deployment.md` | 導入手順・デプロイ |
| `docs/21_rag/rag_00_document-guide.md` | RAG ドキュメントセット入口 |
| `docs/22_mcp/mcp_00_document-guide.md` | MCP ドキュメントセット入口 |
| `docs/23_agent/agent_00_document-guide.md` | Agent ドキュメントセット入口 |
| `docs/24_eventbus/eventbus_00_document-guide.md` | Event Bus ドキュメントセット入口 |
| `docs/40_shared/shared_00_document-guide.md` | shared/DB ドキュメントセット入口 |
| `routing.md` | タスク種別 → ロードすべき skill/docs のルーティング表 |

各ドキュメントセットの詳細な章立ては `routing.md` の「Docs → task mapping」を参照。

## Deploy commands

実行順序・各スクリプトの責務・ワークフロー検証・トラブルシューティング: `docs/90_deployment/deployment_01_deployment.md` §2, §3

```bash
bash deploy/build_sqlite_vec.sh   # 初回のみ
bash deploy/build_modules.sh      # 変更のあった package を再ビルド (引数で指定 package のみ, --force で全件, NUTKA_JOBS=N で同時ビルド数)
bash deploy/build_launcher_stub.sh  # launcher stub (deploy/launcher_stub.c 等が変わったとき)
bash deploy/deploy.sh
bash deploy/init_db.sh
bash deploy/setup_services.sh
bash deploy/start_agent.sh
python3 tools/manage_binaries.py rollback --modules --root /opt/llm   # 直前の module set へ戻す (Nuitka 不要)
```

## Ingestion pipeline

コマンド例・引数・`--force` の挙動・RAG 整合性チェック: `docs/21_rag/rag_05_2-execution-guide.md`
