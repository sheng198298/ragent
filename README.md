<p align="center">
  <picture>
    <source srcset="assets/ragent-ai-banner.png">
    <img src="assets/ragent-ai-banner.png" alt="Ragent AI" />
  </picture>
</p>

<p align="center">
  <strong>RAG 综合智能体平台</strong><br/>
  基于 Spring Boot 的智能文档处理与检索系统
</p>

<p align="center">
  <img alt="License" src="https://img.shields.io/badge/license-Apache--2.0-4a9b8f?style=flat-square" />
  <img src="https://img.shields.io/badge/Spring%20AI-2.0-6DB33F?style=flat-square&logo=springboot&logoColor=white" />
</p>

## 项目简介

Ragent 是一个面向 Agentic RAG 演进的生产级 Java AI 应用平台，覆盖从文档入库到智能问答的完整链路。

- **混合检索**：向量、关键词、知识图谱、联网搜索并行召回，支持去重、RRF 融合与 Rerank。
- **问题理解**：支持查询词映射、问题重写与拆分、树形意图识别和多知识库路由。
- **模型与工具**：支持模型档位、首包探测、熔断降级，以及 MCP 工具发现与参数校验。
- **会话记忆**：最近 N 轮消息结合持久化摘要，控制 Token 成本并保留关键上下文。
- **流量保护**：Redis 公平排队与分布式并发控制，避免突发请求压垮模型服务。
- **知识闭环**：提供可编排入库 Pipeline、远程刷新、回答溯源、用户反馈、Trace 和管理后台。

## 系统架构

### 整体架构

采用前后端分离的模块化单体架构，后端按职责分为四个 Maven 模块：

| 模块 | 职责 |
|:---|:---|
| `framework` | 统一响应与异常、认证上下文、幂等、分布式 ID、MQ 适配、Trace 与 SSE 等通用基础能力 |
| `infra-ai` | Chat / Embedding / Rerank / VLM 模型客户端、模型档位、路由、首包探测、健康状态与降级 |
| `bootstrap` | RAG 问答、知识库、入库 Pipeline、意图树、检索、会话、审计及管理端 API |
| `mcp-server` | 基于 MCP Java SDK 的独立工具服务，内置天气、票务、销售与联网搜索示例 |

这个分层把业务编排、AI 供应商差异和通用基础设施隔离开。切换模型、向量库或对象存储时，核心问答流程不需要跟着重写。

![](assets/ragent-module-layering-v2.png)

### 核心请求链路

一次用户提问在 Ragent 服务里经过的核心链路：

> 实际项目代码中，逻辑比图表上更加复杂。下图仅展示核心流程。

![](assets/ragent-chain-v3.png)

### 多路检索架构

Ragent 提供向量、Elasticsearch 关键词、LightRAG 知识图谱和 You.com 联网搜索四类通道，按配置启用后并行执行：

![](assets/multi-channel-retrieval.png)

每个通道独立执行、互不影响，通过专用线程池并行调度。后处理链依次完成去重、加权 RRF 融合、Rerank 和元数据富化；召回预算、Rerank 候选池与最终上下文条数分段配置，并在启动时校验漏斗不变式。

### 模型路由与容错

生产环境不可能只依赖一个模型供应商，Ragent 的模型路由机制提供多候选模型自动切换，首包超时、空响应或异常时触发降级；三态熔断隔离故障节点。

![](assets/model-routing-failover.svg)

关键设计：三态熔断器，用于保护系统不会持续调用已经故障的模型。

![](assets/model-health-store.svg)

### 入库 Pipeline

文档从上传到可检索，经过一条基于节点编排的 Pipeline：

<img src="assets/ingestion-pipeline.png" width="25%" />

每个节点的配置存储在数据库中，支持条件执行和输出链式传递。每个任务和节点都有独立的执行日志，出了问题能精确定位到哪一步。

### 设计模式应用

Ragent 不是为了用设计模式而用，每个模式都对应一个具体的工程问题：

| 设计方式 | 业务场景 | 解决的问题 |
|:---|:---|:---|
| 策略 | 检索通道、结果后处理、文档来源 | 不同实现可独立替换 |
| 工厂 | 意图树、分块策略、流式回调创建 | 集中复杂对象的创建逻辑 |
| 模板方法 | 并行检索、模型请求 | 固定通用流程，仅开放差异步骤 |
| 注册表 | MCP 工具发现、意图节点管理 | 统一注册、查找和调用组件 |
| 装饰器 | 向量写入时同步关键词和图谱索引 | 在不修改主流程的前提下增强能力 |
| 责任链 | 检索后处理、模型故障降级 | 按顺序组合处理步骤 |
| 事件回调 | 模型流式响应、首包探测、SSE 输出 | 解耦事件生产与消费 |
| AOP | 链路追踪、幂等、审计日志 | 将横切逻辑与业务解耦 |

## 核心特性

### 混合检索

向量 / 关键词 / 知识图谱 / 联网搜索四路并行召回，RRF 融合与 Rerank，按召回、Rerank、TopK 分层控制检索规模。

### 问题理解

支持查询词映射、问题重写与拆分、树形意图识别和多知识库路由，让检索更精准。

### 模型容错

多候选模型自动切换，首包超时、空响应或异常时触发降级；三态熔断隔离故障节点。

### 流量保护

Redis ZSET 公平排队，结合 Lua 原子抢占、过期信号量和 Pub/Sub 唤醒；支持进度、超时、取消与许可回收。

### 数据一致性

RocketMQ 事务消息保障分块与删除任务可靠执行；关键操作支持幂等，远程刷新使用分布式锁和状态机。

### 可观测与审计

记录 Trace Run / Node 的耗时、输入输出和异常；管理端提供趋势、详情及配置变更 Diff。

### 流式体验

SSE 分事件输出思考、正文、来源和推荐问题；支持全局超时及客户端断开取消。

### 会话与证据

最近 N 轮消息结合持久化摘要控制上下文；保存引用来源与 Grounding Chunk，支持原文预览、追问和反馈。

### 安全基础

Sa-Token 认证、数据归属校验、上传限流、参数校验和统一异常处理；敏感配置支持环境变量注入。

## 前端控制台

Ragent 提供覆盖普通用户与管理员用户的 React 控制台，不只是聊天页面，也把检索证据和运维入口暴露出来。

### 用户问答界面

用户访问 Ragent 首页后，可在输入框中直接输入问题发起问答，同时支持开启深度思考模式。

- 支持自然语言输入
- 支持示例问题快速填充
- 支持深度思考模式
- 支持 Markdown 格式渲染、代码高亮
- 支持回答来源、原文预览和推荐追问
- 支持回答评价（点赞 / 点踩）

![](assets/qa-home.png)

### 管理后台

管理员可以通过后台查看仪表盘，管理知识库与 Chunk、知识图谱、意图树、查询词映射、入库任务、示例问题、用户和系统设置，并查看 RAG Trace 与业务变更日志。

<details>
<summary><b>管理后台界面截图</b>（点击展开）</summary>

![](assets/admin-overview.png)

![](assets/admin-settings.png)

![](assets/admin-knowledge-base.png)

![](assets/admin-datasets.png)

![](assets/admin-trace.png)

![](assets/admin-models.png)

</details>

#### 管理主题

Ragent 的控制台经过多轮 AI 辅助设计与优化，逐步迭代完善，最终呈现出当前简洁、美观且实用的界面效果。

![](assets/admin-theme.png)

## 扩展能力

核心能力通过接口、注册表和配置隔离，新增实现可以复用现有编排、容错、日志和管理能力：

| 扩展维度 | 如何接入 | 接入后的效果 |
|:---|:---|:---|
| 模型 | 实现 `ChatClient` / `EmbeddingClient` / `RerankClient`，加入模型候选配置 | 新供应商可进入模型档位与候选路由，复用首包探测、健康检查和熔断降级 |
| 存储 | 实现向量存取或 `ObjectStorageClient`，通过配置选择实现 | 可替换向量库或对象存储，知识入库与问答主流程保持不变 |
| 检索 | 实现 `SearchChannel` 或后处理器，注册为 Spring Bean 并设置顺序 | 新通道参与并行召回，新处理器可插入去重、融合、精排与富化链路 |
| 入库 | 实现 `IngestionNode` 或 `DocumentFetcher`，补充节点类型和配置 | 新处理步骤或文档来源进入 Pipeline，继续使用任务状态、节点日志和失败定位 |
| MCP | 暴露 MCP 工具规范，或在客户端配置外部 MCP Server | 工具可被远程发现，并复用参数提取、Schema 校验与调用流程 |

扩展的改动主要收敛在新实现和配置中，不必复制一套检索、会话或 Trace 主链路。

## 项目规模

按当前仓库统计，代码行数包含注释和空行：

- **后端**：4 个 Maven 模块，约 **6.1** 万行 Java 主代码、553 个主代码文件
- **前端**：约 **2.75** 万行代码、27 个页面级 TSX 文件
- **数据与测试**：**22** 张业务表、30 个 Java 测试文件、84 个 `@Test` 测试点

## 技术栈

| 层级 | 技术 |
|:---|:---|
| 后端框架 | Spring Boot 3.x |
| 前端框架 | React 18 + TypeScript |
| 向量数据库 | Milvus / pgvector |
| 关键词检索 | Elasticsearch |
| 知识图谱 | LightRAG |
| 消息队列 | RocketMQ |
| 缓存与限流 | Redis |
| 认证 | Sa-Token |
| ORM | MyBatis-Plus |
| 文档解析 | Apache Tika |
| MCP | Model Context Protocol Java SDK |

## 开源协议

本项目基于 [Apache License 2.0](LICENSE) 开源。
