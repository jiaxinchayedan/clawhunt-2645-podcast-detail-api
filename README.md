# 节目详情聚合接口（会员空间平台 · 创始人播客栏目）

`GET /api/mini/podcast/episodes/{slug}`：基本信息、服务端清洗后的 rich-text 摘要、章节、嘉宾卡、相关推荐、合作披露、播放形态与外部收听链接。

技术栈：Python 3.11+ / FastAPI / SQLAlchemy 2 / Alembic / PostgreSQL 16（compose 提供）/ httpx。测试默认 SQLite。

## 目录

```
app/
  main.py        FastAPI 入口与路由
  service.py     详情聚合（章节、嘉宾、相关推荐、播放信息）
  contract.py    响应白名单序列化器（联系方式字段一律不返回）
  richtext.py    Markdown → 小程序 rich-text 节点数组（服务端清洗）
  external.py    外部依赖客户端：800ms 超时、失败降级
  stubs.py       同进程 /_stub/* 接口桩（会员数据 / CRM 活动 / 课程 / 商机）
  models.py      业务表（统一审计字段 + 软删除）
  schemas.py     响应模型（OpenAPI 来源）
  config.py      配置：只读环境变量
  db.py / errors.py
migrations/      Alembic 迁移（0001_initial）
scripts/         seed.py、export_openapi.py、check_response.py、check_junit.py、check_openapi.py
fixtures/podcast.json  虚构测试数据（7 期节目）
tests/           pytest 用例
openapi.json     导出的 OpenAPI
docker-compose.yml  PostgreSQL 16 + pgvector
Makefile
```

## 运行

```bash
make dev     # docker compose 起 db + alembic upgrade head + seed + uvicorn
```

等价手动步骤：

```bash
docker compose up -d db
export DATABASE_URL=postgresql+psycopg://podcast:podcast@localhost:5432/podcast
alembic upgrade head
python scripts/seed.py            # 输出 seeded episodes=7
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

无 docker 时可先用 SQLite 跑通全流程：

```bash
export DATABASE_URL=sqlite:///./.artifacts/app.db
alembic upgrade head && python scripts/seed.py && uvicorn app.main:app --port 8000
```

## 测试

```bash
mkdir -p .artifacts
python -m pytest -s --junitxml=.artifacts/junit.xml
python scripts/check_junit.py .artifacts/junit.xml
python scripts/export_openapi.py && python scripts/check_openapi.py
```

四条验收标准对应的用例：

| 验收标准 | 用例 |
| --- | --- |
| 1 响应不含 phone/mobile/wechat/email | `tests/test_episode_detail.py::test_no_contact_fields_in_response`（先断言库里确有联系方式，再断言响应里没有）、`tests/test_contract.py` |
| 2 下架节目 404 + EPISODE_UNAVAILABLE | `tests/test_episode_detail.py::test_removed_episode_returns_404_with_code`（draft/archived/未知 slug/软删除另有用例） |
| 3 桩延迟 2s 时 1s 内返回且 related_items 为空 | `tests/test_related.py::test_related_timeout_returns_empty_within_one_second` |
| 4 script 标签与 onclick 属性不产生节点 | `tests/test_richtext.py`（多处单元测试） |

## 接口行为要点

- **summary**：服务端把 Markdown 转成 rich-text 节点数组。丢弃 script/style/iframe/object/embed 及其内容、所有 `on*` 事件属性、外链图片（http/https///），只保留 `data:` 图片；标签与属性走白名单；`javascript:` 链接去掉 href。
- **guests**：白名单 `display_name / title / role / company`；company 白名单 `id / short_name / logo_url / capability_tags（最多 5 个）/ cert_level`。嘉宾与企业的 phone、mobile、wechat、email 在库里存在，但序列化器不返回。
- **related_items**：只保留 `public` / `enrolling` 的活动与课程、`public` 的商机，其余直接丢弃；最多 6 条。三个外部接口各自独立 800ms 超时，超时该块返回空数组，主体照常返回。
- **play**：`self_hosted` 返回播放链接接口路径；`external_embed` 返回外部平台名与外链。
- **404**：未发布（draft）、已下架（removed）、已归档（archived）、软删除、不存在的 slug 一律 404，`{"code":"EPISODE_UNAVAILABLE", ...}`。

## 对接点（当前均为同进程桩）

| 依赖 | 桩路径 | 真实系统对接方式 |
| --- | --- | --- |
| 会员数据模块（企业档案） | `GET /_stub/member/companies/{company_id}` | 设置 `EXTERNAL_API_BASE_URL` 后，`app/external.py::fetch_company` 会请求 `{BASE}/_stub/member/companies/{id}`，对接时把该路径常量改为真实路径（`MEMBER_COMPANY_PATH`） |
| CRM 活动（S2-CRM） | `GET /_stub/crm/activities` | `RELATED_SOURCES` 中的 `("activity", "/_stub/crm/activities")` |
| 课程 | `GET /_stub/courses` | `RELATED_SOURCES` 中的 `("course", "/_stub/courses")` |
| 商机 | `GET /_stub/deals` | `RELATED_SOURCES` 中的 `("deal", "/_stub/deals")` |

桩返回的字段约定：相关推荐接口返回 `{"items": [{id, title, subtitle, status, cover_url, url}]}`；企业接口返回完整档案（含联系方式，由白名单过滤）。状态白名单在 `app/external.py::ALLOWED_STATUS`。

环境变量：

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///./.artifacts/app.db` | 换 PostgreSQL 时同一套代码可跑 |
| `RELATED_TIMEOUT_MS` | `800` | 相关推荐每个外部接口的超时 |
| `MEMBER_TIMEOUT_MS` | `800` | 企业档案接口超时（失败则 company 置空） |
| `RELATED_STUB_DELAY_MS` | `0` | 桩延迟，**每次请求重新读取** |
| `MEMBER_STUB_DELAY_MS` | `0` | 企业桩延迟 |
| `RELATED_LIMIT` | `6` | 相关推荐条数上限 |
| `EXTERNAL_API_BASE_URL` | 空 | 置空走同进程桩；设置后指向真实系统 |

## 合规与约定

- 业务表统一含 `id(UUID) / org_id / site_id / created_at / created_by / updated_at / deleted_at`（软删除）。
- 金额以「分」存整数（商机桩 `budget_cents`）。
- 配置与密钥只从环境变量读取；未引入向境外发送数据的第三方 SDK。
- 数据全部为虚构（`fixtures/podcast.json`），交付物不含客户名称、真实会员数据与密钥。

## 证据与限制

实际运行产物见 `.artifacts/`：`test.log`、`junit.xml`、`resp.json`、`resp_delay2000.json`、`evidence.txt`。汇总见 `.artifacts/evidence.txt`。

已产出：

- `alembic upgrade head`（SQLite 全新库）+ `alembic current` → `0001_initial (head)`
- `seed.py` → `seeded episodes=7`
- `pytest` → 38 passed；`check_junit` → `tests=38 failures=0 errors=0 skipped=0`
- 超时用例 → `elapsed_s=0.807 stub_calls=3 related_items=0 cancelled=3`
- 真实 HTTP（uvicorn + curl）→ `check_response` 输出 `banned_keys=0 related_items=4 cap=6 basic_ok=1 links_ok=1`
- draft / removed / archived / 未知 slug → 均 404 且 `code=EPISODE_UNAVAILABLE`
- 真实 HTTP + `RELATED_STUB_DELAY_MS=2000` → 0.83s 返回，`related_items=[]`，主体完整
- `check_openapi` → `extra_fields=0 required_missing=0 checked=8`（checked 为合同点名的 8 个响应字段数；required_missing 指这 8 个字段中未出现在响应模型里的数量）

未产出（本环境无法验证）：

- **`make dev` / docker compose（pg16 + pgvector）**：本机没有 docker，未运行。复现：`docker compose up -d db && make migrate && make seed`。
- **PostgreSQL 16 上的迁移、HTTP 与契约校验**：已在远程 PostgreSQL 16（容器 `clawhunt-pg16`，库 `clawhunt_2645`）上实跑——`alembic upgrade head` exit 0、`psql \dt` 8 张表、seed 7 集、真实 uvicorn + curl（200×2、404×4 均 `EPISODE_UNAVAILABLE`、`banned_keys=0`）、超时用例 0.846s 返回 `related_items=[]`、`check_openapi` → `extra_fields=0 required_missing=0 checked=8`。日志见 `evidence-server/pg2645_*.log`。**pytest 仍在本机 SQLite 上跑，未在 PG16 上重跑**；`make dev` 与 docker compose 仍未运行。
- 合同预估的 `tests=37` 是竞标时的估计值，实际为 38，以实测为准。
