# AWS Bedrock Claude Prompt Caching 测试

测试不同客户端模式对 Bedrock Claude 模型 prompt caching 的影响。

## 快速开始

```bash
# 运行所有测试（场景 1-4）
./run_tests.sh

# 如果有远程机器，指定 SSH 主机名
REMOTE_HOST=dev ./run_tests.sh
```

## 测试场景

| 场景 | 描述 | 预期结果 |
|------|------|----------|
| 场景 1 | 同一程序，**相同** boto3.client 实例 | Cache hit ✓ |
| 场景 2 | 同一程序，**不同** boto3.client 实例 | Cache hit ✓ |
| 场景 3 | 两个不同的 Python 程序 | Cache hit ✓ |
| 场景 4 | 两台不同机器（本地 + 远程） | Cache hit ✓ |
| 场景 5 | **不同 AWS 账号** | Cache miss ✗ |

## 测试结果

所有场景测试通过 ✓

**核心发现**: 
- Cache 存储在 AWS Bedrock 服务端
- 在**同一 AWS 账号内**全局共享
- 不受 client 实例、进程或机器的影响
- **不同 AWS 账号之间完全隔离**，无法共享 cache

## 单独测试

```bash
# 基本用法
python3 test_cache.py "What is AWS Lambda?"

# 指定标识
python3 test_cache.py "What is AWS Lambda?" "my-test"
```

## 配置

- **模型**: Claude Sonnet 4.5 (`us.anthropic.claude-sonnet-4-5-20250929-v1:0`)
- **Region**: us-east-1
- **Cache tokens**: ~1298 tokens
- **Cache TTL**: 5 分钟

## 输出说明

```
============================================================
测试: local-machine - What is Amazon ECS?
时间: 2025-12-29 14:05:04
响应时间: 19.97秒
Input tokens: 11              # 动态部分的 tokens
Cache creation: 1295          # 创建的 cache tokens（首次 > 0）
Cache read: 0                 # 从 cache 读取的 tokens（> 0 表示 hit）
Output tokens: 1024           # 模型输出的 tokens
Cache hit: ✗ NO               # 是否命中 cache
============================================================
```

## 文件说明

- `test_cache.py` - Python 测试脚本（核心逻辑）
- `run_tests.sh` - Shell 自动化测试脚本（所有场景）
- `README.md` - 本文档

## 注意事项

1. **Cache TTL**: 5 分钟，连续测试需在此时间内完成
2. **最小 tokens**: Instructions 约 1298 tokens，满足 1024 最小要求
3. **精确匹配**: Cache 需要 prompt prefix 完全匹配
4. **账号隔离**: Cache 在同一 AWS 账号内共享，**不同账号完全隔离**

## 场景 5: 不同 AWS 账号测试

```bash
# 切换到另一个 AWS 账号的 credentials
# 然后运行测试
python3 test_cache.py "What is Amazon VPC?" "account2"
```

**测试结果**: 
- 第一次调用: Cache creation = 1295, Cache read = 0 ✗
- 第二次调用: Cache creation = 0, Cache read = 1295 ✓

**结论**: 不同 AWS 账号之间的 cache 完全隔离，无法共享。每个账号需要独立创建和维护自己的 cache。
