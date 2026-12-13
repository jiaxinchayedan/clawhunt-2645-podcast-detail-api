# 节目详情聚合接口交付说明（订单 2645）

交付方式：GitHub 公开仓库，附 README（运行与测试方法、对接点）、`openapi.json` 与 pytest 输出。仓库地址见本单交付资产（github_repo）。

## 做了什么

实现 `GET /api/mini/podcast/episodes/{slug}`：一次返回基本信息、服务端清洗后的 rich-text 摘要、章节、嘉宾卡、相关推荐、合作披露、播放信息与外部收听链接。

- 路由与错误处理：`repo/app/main.py`；聚合：`repo/app/service.py`（章节、嘉宾、相关推荐、播放形态）。
- rich-text 清洗：`repo/app/richtext.py` 把 Markdown 转成小程序 rich-text 节点数组，服务端丢弃 script/style/iframe/object/embed 及其内容、所有 `on*` 事件属性与外链图片，`javascript:` 链接去掉 href，标签与属性走白名单。
- 白名单序列化：`repo/app/contract.py`，联系方式字段一律不返回；企业卡片只出 id/简称/logo/能力标签（最多 5 个）/认证等级；相关推荐最多 6 条。
- 外部依赖客户端：`repo/app/external.py`，相关推荐三路并行、每路独立 800ms 超时，超时该块返回空数组；企业档案超时或失败时 company 置空。
- 接口桩：`repo/app/stubs.py` 提供同进程 `/_stub/*`（会员数据 / CRM 活动 / 课程 / 商机），对接点写在 `repo/README.md`。
- 数据层与工程：`repo/app/models.py` + `repo/migrations/versions/0001_initial.py`（业务表统一审计字段与软删除）、`repo/docker-compose.yml`（PostgreSQL 16 + pgvector）、`repo/Makefile`、`repo/scripts/`（seed、export_openapi、check_response、check_junit、check_openapi）、`repo/fixtures/podcast.json`（7 期节目）、`repo/tests/`、`repo/openapi.json`。
- 数据全部为虚构测试数据，不含真实个人信息、企业信息与密钥；配置只从环境变量读取。

## 逐条验收对照

**标准 1：测试断言响应 JSON 中不出现 phone、mobile、wechat、email 字段**

- 满足方式：嘉宾联系方式在库里存在（`repo/app/service.py` 的 `build_episode_detail` 把 contact_phone/contact_wechat/contact_email 放进原始字典），响应由白名单序列化器生成，`GUEST_FIELDS` / `COMPANY_FIELDS` 不含任何联系方式。
- 证据：`repo/tests/test_episode_detail.py:53` `test_no_contact_fields_in_response`（先断言库中确有联系方式，再断言响应文本不含四个键名且递归扫描为空）；`repo/tests/test_contract.py:7` `test_guest_contact_fields_are_dropped`；`repo/tests/test_openapi.py:34` `test_no_contact_fields_in_schema`；真实 HTTP 落盘响应经 `repo/scripts/check_response.py` 校验输出 `banned_keys=0`（`repo/.artifacts/evidence.txt` 第 [6] 节）。

**标准 2：下架节目返回 404 且 code=EPISODE_UNAVAILABLE（有测试）**

- 满足方式：`repo/app/service.py` 的 `get_available_episode` 只放行未软删除且状态为已发布的节目，其余抛 `EpisodeUnavailable`，由 `repo/app/main.py` 映射为 404 + `EPISODE_UNAVAILABLE`。
- 证据：`repo/tests/test_episode_detail.py:92` `test_removed_episode_returns_404_with_code`、`:99` 未发布与已归档、`:106` 未知 slug、`:112` 软删除；真实 curl 四个 slug 均返回 `http=404` 且 `code=EPISODE_UNAVAILABLE`（`repo/.artifacts/evidence.txt` 第 [6] 节）。

**标准 3：相关推荐接口桩延迟 2 秒时，详情接口仍在 1 秒内返回且 related_items 为空数组（有测试）**

- 满足方式：`repo/app/external.py` 的 `_fetch_related_one` 用 `asyncio.wait_for` 限 800ms，超时取消内部任务并返回空数组；`fetch_related` 用 `asyncio.gather` 并行三路，主体照常返回。
- 证据：`repo/tests/test_related.py:47` `test_related_timeout_returns_empty_within_one_second`（注入 `RELATED_STUB_DELAY_MS=2000`，断言 200、related_items 为空、耗时 < 1.0s、三桩各调用 1 次且均被取消），反证见 `:70` `test_related_non_empty_when_no_delay`；pytest 实测 `elapsed_s=0.807 stub_calls=3 related_items=0 cancelled=3`；真实 HTTP 独立进程延迟 2 秒下 `http=200 time=0.831666s`、related_items=0、主体完整（`repo/.artifacts/evidence.txt` 第 [3][7] 节）。

**标准 4：含 script 标签与 onclick 属性的节目介绍经转换后不含对应节点（单元测试）**

- 满足方式：`repo/app/richtext.py` 丢弃危险标签连同其内容，丢弃所有 `on*` 属性。
- 证据：`repo/tests/test_richtext.py:26` `test_script_tag_produces_no_node`、`:33` `test_onclick_attribute_is_dropped`、`:40` 段落内联 onclick、`:47` 未闭合 script。

## 运行与验证

```bash
make dev                      # docker compose 起 db + alembic upgrade head + seed + uvicorn
# 无 docker 时：export DATABASE_URL=sqlite:///./.artifacts/app.db
python -m pytest -s --junitxml=.artifacts/junit.xml && python scripts/check_junit.py .artifacts/junit.xml
python scripts/export_openapi.py && python scripts/check_openapi.py
python scripts/check_response.py .artifacts/resp.json
```

本机实际运行并留证的输出（汇总见 `repo/.artifacts/evidence.txt`，原始 pytest 输出见 `repo/.artifacts/test.log`、`junit.xml`，真实 HTTP 响应见 `resp.json`、`resp_delay2000.json`）：

- Alembic 全新库升级 → `0001_initial (head)`；`python scripts/seed.py` → `seeded episodes=7`。
- `pytest` → `38 passed`（测试夹具使用 SQLite，见 `repo/tests/conftest.py`）；`check_junit` → `tests=38 failures=0 errors=0 skipped=0`。
- 超时用例 → `elapsed_s=0.807 stub_calls=3 related_items=0 cancelled=3`。
- 真实 uvicorn + curl → `http=200 time=0.038095s`；`check_response` → `banned_keys=0 related_items=4 cap=6 basic_ok=1 links_ok=1`。
- 不可用节目四个 slug → 均 404 / `EPISODE_UNAVAILABLE`。
- OpenAPI 导出与校验 → `extra_fields=0 required_missing=0 checked=8`。

PostgreSQL 16 环境（远程服务器 `clawhunt-pg16` 容器，库 `clawhunt_2645`，日志在 `evidence-server/`）：

- `alembic upgrade head` → 退出码 0；`alembic current` → `0001_initial (head)`（`pg2645_alembic.log`、`pg2645_alembic_check.log`）；psql 查表结构 → 8 张表（`pg2645_psql_schema.log`）。
- `python scripts/seed.py` → `seeded episodes=7`（`pg2645_seed.log`，数据来自 `repo/fixtures/podcast.json` 虚构数据）。
- `uvicorn app.main:app --host 127.0.0.1 --port 8102` + 真实 curl（`pg2645_uvicorn_curl.log`）：`founders-001` → `http_code=200`，`founders-002`（external_embed）→ `http_code=200`；`founders-004`/`005`/`006` 与未知 slug → 均 `http_code=404` 且 `code=EPISODE_UNAVAILABLE`；`check_response.py` 对两份 200 响应均输出 `banned_keys=0 related_items=4 cap=6 basic_ok=1 links_ok=1`。
- 超时用例（`RELATED_STUB_DELAY_MS=2000`，`pg2645_uvicorn_timeout.log`）→ `http_code=200 time_total=0.845585`，`related_items=[]`、主体完整；`check_response.py` → `banned_keys=0 related_items=0 cap=6 basic_ok=1 links_ok=1`；同日志 psql 计数 `podcast_episodes=7`、`podcast_guests=4`。
- `python scripts/export_openapi.py && python scripts/check_openapi.py` → `extra_fields=0 required_missing=0 checked=8`（`pg2645_openapi.log`）。

## 已知限制

- 会员数据、CRM 活动、课程、商机目前是同进程 `/_stub/*` 接口桩，生产接入时按 `repo/README.md` 的对接点把 `EXTERNAL_API_BASE_URL` 指向真实系统即可，同一套客户端代码无需改动。
- 企业档案与相关推荐两段在 `repo/app/service.py` 中依次 await（多家企业之间并行、相关推荐三路之间并行），企业档案慢时会叠加到端到端耗时。
- 播放接口 `/play`、音频存储与小程序前端不在本单范围，`play.path` 只是自托管播放接口的路径约定。

## 回滚方式

- 本单为新增只读接口，无存量数据变更：回滚即下线该路由或回退到上一版本镜像，不影响其他工单。
- 数据库：`0001_initial` 为本单新建表，确认无其他工单共用后用 `alembic downgrade base` 回退；回退会删除节目/章节/嘉宾与四类桩表。
- 外部依赖：`EXTERNAL_API_BASE_URL` 置空即回到同进程桩模式；超时、条数上限、桩延迟全部来自环境变量，回滚无需改代码。
