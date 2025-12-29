#!/bin/bash
# AWS Bedrock Prompt Caching 完整测试脚本

set -e

REMOTE_HOST="${REMOTE_HOST:-dev}"

echo "================================================================================"
echo "AWS Bedrock Claude Prompt Caching 测试"
echo "================================================================================"
echo "开始时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo "模型: Claude Sonnet 4.5"
echo "Region: us-east-1"
echo ""

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 测试结果统计
PASS=0
FAIL=0

# 测试函数
run_test() {
    local scenario=$1
    local query=$2
    local machine=${3:-"test"}
    local extra_args=${4:-""}
    
    echo ""
    echo "--------------------------------------------------------------------------------"
    echo "场景: $scenario"
    echo "--------------------------------------------------------------------------------"
    
    if python3 test_cache.py "$query" "$machine" $extra_args; then
        echo -e "${GREEN}✓ PASS${NC}"
        ((PASS++))
        return 0
    else
        echo -e "${RED}✗ FAIL (no cache hit)${NC}"
        ((FAIL++))
        return 1
    fi
}

# 场景 1: 同一程序，相同 boto3.client 实例
echo ""
echo "================================================================================"
echo "场景 1: 同一程序，相同 boto3.client 实例"
echo "================================================================================"
echo "说明: 通过 Python 脚本内部复用 client 实例"

# 创建临时 Python 脚本来测试相同 client
cat > /tmp/test_same_client.py << 'EOFPYTHON'
import sys
sys.path.insert(0, '.')
from test_cache import invoke_bedrock, print_result
import boto3

# 创建一个 client 实例
client = boto3.client('bedrock-runtime', region_name='us-east-1')

# 第一次调用
print("\n第一次调用（创建 cache）:")
result1 = invoke_bedrock("What is AWS Lambda?", client=client)
print_result("场景1-调用1 (相同client)", result1)

# 第二次调用，使用相同的 client
print("\n第二次调用（使用相同 client）:")
result2 = invoke_bedrock("What is Amazon S3?", client=client)
print_result("场景1-调用2 (相同client)", result2)

# 判断结果
if result2['cache_read'] > 0:
    print("\n✓ 场景 1 通过: 相同 client 可以使用 cache")
    sys.exit(0)
else:
    print("\n✗ 场景 1 失败: 未检测到 cache hit")
    sys.exit(1)
EOFPYTHON

if python3 /tmp/test_same_client.py; then
    echo -e "${GREEN}✓ 场景 1 PASS${NC}"
    ((PASS++))
else
    echo -e "${RED}✗ 场景 1 FAIL${NC}"
    ((FAIL++))
fi

sleep 2

# 场景 2: 同一程序，不同 boto3.client 实例
echo ""
echo "================================================================================"
echo "场景 2: 同一程序，不同 boto3.client 实例"
echo "================================================================================"
echo "说明: 每次调用创建新的 client 实例"

run_test "场景2-调用1 (新client)" "What is Amazon EC2?" "scenario2-call1"
sleep 2
run_test "场景2-调用2 (另一个新client)" "What is Amazon RDS?" "scenario2-call2"

# 场景 3: 不同程序
echo ""
echo "================================================================================"
echo "场景 3: 不同的 Python 程序"
echo "================================================================================"
echo "说明: 模拟两个独立的程序调用"

run_test "场景3-程序A" "What is Amazon DynamoDB?" "program-A"
sleep 2
run_test "场景3-程序B" "What is Amazon CloudWatch?" "program-B"

# 场景 4: 不同机器（可选）
echo ""
echo "================================================================================"
echo "场景 4: 不同机器测试"
echo "================================================================================"

# 检查是否可以连接到远程机器
if ssh -o ConnectTimeout=5 -o BatchMode=yes ${REMOTE_HOST} exit 2>/dev/null; then
    echo "检测到远程机器: ${REMOTE_HOST}"
    echo ""
    
    echo "步骤 1: 本地机器调用"
    echo "--------------------------------------------------------------------------------"
    run_test "场景4-本地机器" "What is Amazon ECS?" "local-machine"
    
    echo ""
    echo "步骤 2: 复制脚本到远程机器"
    echo "--------------------------------------------------------------------------------"
    scp -q test_cache.py ${REMOTE_HOST}:~/
    echo "✓ 文件已复制到 ${REMOTE_HOST}"
    
    echo ""
    echo "步骤 3: 远程机器调用 (5分钟内)"
    echo "--------------------------------------------------------------------------------"
    if ssh ${REMOTE_HOST} "python3 test_cache.py 'What is Amazon EKS?' 'remote-machine'"; then
        echo -e "${GREEN}✓ 场景 4 PASS: 不同机器可以共享 cache${NC}"
        ((PASS++))
    else
        echo -e "${RED}✗ 场景 4 FAIL${NC}"
        ((FAIL++))
    fi
else
    echo -e "${YELLOW}⊘ 跳过场景 4: 无法连接到远程机器 ${REMOTE_HOST}${NC}"
    echo "  提示: 设置 REMOTE_HOST 环境变量来指定远程机器"
    echo "  示例: REMOTE_HOST=dev ./run_tests.sh"
fi

# 清理临时文件
rm -f /tmp/test_same_client.py

# 总结
echo ""
echo "================================================================================"
echo "测试总结"
echo "================================================================================"
echo -e "通过: ${GREEN}${PASS}${NC}"
echo -e "失败: ${RED}${FAIL}${NC}"
echo "结束时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

if [ $FAIL -eq 0 ]; then
    echo -e "${GREEN}✓ 所有测试通过!${NC}"
    exit 0
else
    echo -e "${RED}✗ 有测试失败${NC}"
    exit 1
fi
