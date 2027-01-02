# Obsidian RAG CLI (V0.2)

一个面向本地 Obsidian Markdown 知识库的轻量命令行 RAG 问答工具。零重型框架依赖，纯 Python 从零实现目录扫描、SHA-256 增量指纹账本、Markdown 元数据与标题分块、**关键词 / Embedding 向量 / RRF 混合检索**三模式切换、LLM 查询扩展、带出处路径引用问答与量化评测。

## 核心链路

```text
Obsidian Vault (.md)
  │
  ▼  indexer.py
[目录扫描 & 隐藏目录过滤] ─▶ [SHA-256 指纹增量对比 (added/modified/deleted)]
  │
  ▼
[逐行剥离 Frontmatter (date/tags)] ─▶ [按 # / ## 标题分块] ─▶ chunks.json
  │
  ▼  embed.py
[分批 Embedding (batch_size=10)] ─▶ [SHA-256 卡片级缓存复用 (0 重复调用)] ─▶ embeddings.json
  │
  ▼  ask.py + search.py + embed.py
[用户提问] ─▶ 三模式可选：
              1) 关键词 + LLM 查询扩展 (Query Expansion)
              2) 纯向量检索 (纯 Python 余弦相似度 + 阈值过滤)
              3) RRF 混合检索 (关键词 Top-10 + 向量 Top-10 倒数排名融合, k=60)
  │
  ▼
[拼接参考片段 + 引用约束 Prompt] ─▶ [OpenAI 兼容大模型 API] ─▶ 带路径引用回答 / 诚实拒答
```

## 目录结构

| 文件 | 职责 |
|---|---|
| `indexer.py` | 递归扫描 `.md`（跳过 `.` 开头隐藏目录）、SHA-256 增量账本、解析 frontmatter 与 `#`/`##` 分块，生成 `chunks.json` |
| `search.py` | 中英文混合切词（英文保留整词，中文 2-gram 滑动窗口）与多字段加权打分检索（`title`/`tags` +3，`content` +1） |
| `embed.py` | 分批调用 Embedding API、SHA-256 增量向量缓存、纯 Python 手写余弦相似度、`vector_search` 与 **RRF `hybrid_search`** |
| `ask.py` | 命令行问答入口：支持 `1=关键词+扩展 / 2=纯向量 / 3=RRF混合` 三模式切换，带路径引用与双重拒答闸门 |
| `eval.py` | 本地检索评测脚本：读取本地 `eval_cases.json`，自动对比三种检索方案的 Top-1 / Top-3 命中率与库外拦截率 |
| `test_smoke.py` | 本地冒烟测试：空目录扫描、隐藏目录拦截与两轮增/改/删增量对比、无匹配检索验证 |
| `.env.example` | 环境变量模板（真实密钥与本地 JSON 缓存均由 `.gitignore` 隔离） |
| `requirements.txt` | 第三方依赖清单（仅 `openai` 与 `python-dotenv`） |

## 实测评测对比（V0.1 → V0.2）

在真实个人 Obsidian 知识库（36 篇笔记 / 214 个 Markdown 标题分块）上，使用 10 道本地评测题（直白原词 3 题、同义/缩写 3 题、精确工具 2 题、库外拒答 2 题），向量模型采用 `qwen3.7-text-embedding-flash`（1024 维，`min_score=0.38`），对比三种检索策略：

| 检索策略 | 库内 Top-1 命中 | 库内 Top-3 召回 | 检索层库外拦截 | 实测观察 |
|---|---:|---:|---:|---|
| **纯关键词（V0.1）** | 6 / 8 (75.0%) | 6 / 8 (75.0%) | 0 / 2 | 精确原词强，但无法处理缩写/同义词（如 `CET4` vs `四级`） |
| **纯向量（V0.2）** | 5 / 8 (62.5%) | 6 / 8 (75.0%) | **1 / 2** | 零重合词同义召回强，但精确工具词易被泛语义笔记稀释 |
| **RRF 混合检索（V0.2）** | 5 / 8 (62.5%) | **7 / 8 (87.5%)** | 0 / 2 | **Top-3 召回率最高**，同时兼顾同义词与精确词；库外拒答由后端 Prompt 兜底 |

> **关键工程发现**：
> 1. 纯向量在单维度召回上并未天然压倒关键词（两者 Top-3 均为 75.0%），而是互补于不同题型；通过 RRF（`k=60`）无参融合两路 Top-10 候选池后，Top-3 召回率提升至 **87.5%**；
> 2. 卡片级 SHA-256 向量缓存在二次索引时实现 **0 次多余 Embedding API 调用**；
> 3. 混合检索的剩余漏召回主要来自“同一篇长笔记的多张卡片霸占全部 Top-3 席位”，以及关键词路低分噪点拉低了检索层库外拦截率。

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 配置环境变量
复制 `.env.example` 为 `.env` 并填入你自己的配置（支持阿里云百炼或任意 OpenAI 兼容接口）：
```env
DASHSCOPE_API_KEY=sk-your-api-key-here
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
MODEL_NAME=qwen4-max
EMBEDDING_MODEL=qwen3.7-text-embedding-flash
VAULT_DIR=D:\Obsidian\YourVault
```

### 3. 构建分块索引与向量缓存
```bash
python indexer.py
python embed.py
```

### 4. 启动命令行问答（三模式可选）
```bash
python ask.py
```

### 5. 运行冒烟测试与本地评测
```bash
python test_smoke.py
python eval.py   # 需自行准备本地 eval_cases.json
```

## 后续规划（V0.3）

- **检索质量继续打磨**：给关键词路增加最低分阈值、引入按文档去重（防止单篇笔记霸榜）与 Rerank 重排；
- **Agent 化（路线 B）**：将搜索与“按路径读取整篇笔记”封装为 Function Calling Tool，让模型自主决定多步检索；
- **Web 服务化（路线 C）**：基于 FastAPI 封装后端 API 与轻量网页对话界面。
