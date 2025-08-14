# Dgraph 数据库设置指南

## ✅ 问题已解决

`Predicate community is not indexed` 错误已经通过运行 `schema_setup.py` 脚本成功解决。

## 问题描述

如果您遇到以下错误：
```
Predicate community is not indexed
```

这意味着 Dgraph 数据库中的 `community` 字段缺少必要的索引，导致查询失败。

## 解决方案

### 方案 1：运行模式设置脚本（推荐）

1. 确保 Dgraph 数据库正在运行
2. 运行模式设置脚本：

```bash
python schema_setup.py
```

这个脚本会：
- 为 `community` 字段添加 `exact` 索引
- 为其他相关字段添加适当的索引
- 定义完整的数据库模式

### 方案 2：手动设置索引

如果您更喜欢手动设置，可以通过 Dgraph 的 HTTP API 或 Ratel UI 执行以下模式：

```graphql
community: string @index(exact) .
human_readable_id: string @index(exact) .
level: int @index(int) .
title: string @index(fulltext, trigram) .
description: string @index(fulltext) .
```

### 方案 3：使用 curl 命令

```bash
curl -X POST localhost:8087/alter -H "Content-Type: application/rdf" -d '
community: string @index(exact) .
human_readable_id: string @index(exact) .
'
```

## 验证设置

运行以下命令验证索引是否已正确设置：

```bash
curl -X POST localhost:8087/query -H "Content-Type: application/graphql+-" -d '
schema {}
'
```

您应该能在输出中看到 `community` 字段带有 `@index(exact)` 标记。

## 备注

- 代码已经添加了错误处理，即使索引暂时未设置，API 也会尝试使用备用查询策略
- 建议尽快设置正确的索引以获得最佳性能
- 如果您的数据库已有大量数据，索引创建可能需要一些时间

## 常见问题

**Q: 为什么需要索引？**
A: Dgraph 要求在使用 `eq()`, `lt()`, `gt()` 等函数进行查询时，相关字段必须有适当的索引。

**Q: 会影响现有数据吗？**
A: 不会。添加索引不会影响现有数据，只是为查询提供性能优化。

**Q: 如果我不想添加索引怎么办？**
A: 代码已经包含了备用查询策略，会自动降级到使用 `has()` 函数，但性能会较低。
