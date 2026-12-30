# Obsidian RAG CLI (V0.1)

一个面向本地 Obsidian Markdown 知识库的轻量命令行问答工具（V0.1）。支持目录扫描、SHA-256 内容指纹增量检测、Markdown 元数据与标题分块、加权关键词检索、LLM 查询扩展（Query Expansion）以及带出处路径引用的问答与诚实拒答。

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
  ▼  ask.py + search.py
[用户提问] ─▶ [LLM 查询扩展 (Query Expansion，失败自动降级)]
  │
  ▼
[中英文混合切词 + 多字段加权检索 Top-K] ─▶ (0 命中直接拒答)
  │
  ▼
[拼接参考片段 + 引用约束 Prompt] ─▶ [OpenAI 兼容大模型 API] ─▶ 带路径引用回答 / 诚实拒答
```

## 目录结构

| 文件 | 职责 |
|---|---|
| `indexer.py` | 递归扫描 `.md`（跳过 `.` 开头隐藏目录）、计算 SHA-256 增量账本、解析 frontmatter 与 `#`/`##` 分块，生成 `chunks.json` |
| `search.py` | 中英文混合切词（英文保留整词，中文 2-gram 滑动窗口）与多字段加权打分检索（`title`/`tags` +3，`content` +1） |
| `ask.py` | 命令行问答入口：LLM 查询扩展（带异常降级）→ 检索 Top-3 → 拼接带来源 Prompt 调用大模型 → 输出带引用答案或拒答 |
| `test_smoke.py` | 最小自动化冒烟测试：空目录扫描、隐藏目录拦截与两轮增/改/删增量对比、无匹配检索验证 |
| `.env.example` | 环境变量配置模板（真实密钥仅存本地 `.env`，已由 `.gitignore` 隔离） |
| `requirements.txt` | 第三方依赖清单 |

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
VAULT_DIR=D:\Obsidian\YourVault
```

### 3. 构建本地知识库索引
```bash
python indexer.py
```
运行后会在当前目录生成 `newjson.json`（哈希账本）与 `chunks.json`（分块卡片库）。

### 4. 开始命令行问答
```bash
python ask.py
```

### 5. 运行本地冒烟测试（不消耗 API 额度）
```bash
python test_smoke.py
```

## V0.1 已知局限与后续规划（V0.2）

- **当前局限**：
  - 检索层仍基于 2-gram 关键词打分，长中文词权重偏高、短英文易子串误命中，且强依赖查询扩展补齐同义词；
  - 增量检测已算出 `added / modified / deleted`，但目前切块仍全量重建 `chunks.json`，尚未按变更列表做局部增量重切；
  - 分块仅按 `#`/`##` 标题切分，超长单节尚未做二次长度切分。
- **V0.2 演进方向**：
  - **路线 A（深化 RAG）**：引入 Embedding 向量检索与余弦相似度，搭建小型评测集对比“关键词 + Query Expansion”与“向量 / 混合检索”的召回差异；
  - **路线 B（Agent 雏形）**：将“搜索笔记 / 读取指定笔记”封装为 Function Calling Tool，让模型自主决策多步检索。
