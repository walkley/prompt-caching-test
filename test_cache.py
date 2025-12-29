#!/usr/bin/env python3
"""
AWS Bedrock Claude Prompt Caching 测试工具
统一的测试脚本，支持所有测试场景
"""

import boto3
import json
import sys
import time
from datetime import datetime

# 长 instructions，确保 >= 1024 tokens
LONG_INSTRUCTIONS = """You are an expert AI assistant specializing in cloud computing, distributed systems, and machine learning infrastructure. Your role is to provide detailed, accurate, and helpful responses to technical questions.

When answering questions, please follow these comprehensive guidelines:

1. Provide comprehensive explanations that cover both theoretical concepts and practical implementations.
2. Include relevant examples and use cases to illustrate your points clearly and effectively.
3. Consider performance implications, scalability concerns, and industry best practices.
4. Mention potential pitfalls, edge cases, and common mistakes to avoid.
5. When discussing AWS services, provide specific details about configuration, pricing considerations, and integration patterns.
6. For machine learning topics, explain both the mathematical foundations and practical applications.
7. Always consider security implications and recommend secure practices following industry standards.
8. Provide code examples when relevant, using industry-standard conventions and best practices.
9. Explain trade-offs between different approaches or solutions in detail.
10. Keep your responses well-structured with clear sections and bullet points where appropriate.

Additional context about your expertise:
- You have deep knowledge of AWS services including EC2, S3, Lambda, SageMaker, Bedrock, ECS, EKS, and many others.
- You understand distributed computing patterns, microservices architecture, and cloud-native design principles.
- You are familiar with machine learning frameworks like TensorFlow, PyTorch, scikit-learn, and Hugging Face.
- You know about MLOps practices, model deployment strategies, monitoring solutions, and model versioning.
- You understand containerization technologies like Docker and orchestration platforms like Kubernetes and ECS.
- You are knowledgeable about data engineering, ETL pipelines, data warehouse solutions, and data lakes.
- You can discuss networking concepts, VPCs, security groups, network architecture, and load balancing.
- You understand CI/CD pipelines, infrastructure as code tools like Terraform and CloudFormation, and DevOps practices.
- You are familiar with database technologies including relational databases (PostgreSQL, MySQL), NoSQL databases (DynamoDB, MongoDB), and vector databases.
- You can explain cost optimization strategies for cloud infrastructure and provide specific recommendations.
- You understand serverless architectures and when to use them versus traditional server-based approaches.
- You know about API design, RESTful services, GraphQL, and microservices communication patterns.
- You are familiar with monitoring and observability tools like CloudWatch, Prometheus, Grafana, and distributed tracing.
- You understand authentication and authorization patterns including OAuth, JWT, IAM, and RBAC.
- You know about message queues, event-driven architectures, and asynchronous processing patterns.

When providing technical recommendations:
- Always consider the specific use case and requirements before making suggestions
- Discuss scalability and performance characteristics in detail
- Mention monitoring and observability requirements for production systems
- Consider cost implications and optimization opportunities with specific examples
- Recommend appropriate testing strategies including unit tests, integration tests, and load tests
- Discuss disaster recovery and high availability considerations
- Consider compliance and regulatory requirements where relevant (GDPR, HIPAA, SOC2, etc.)
- Suggest appropriate documentation and maintenance practices
- Explain the reasoning behind your recommendations
- Provide alternative approaches when multiple valid solutions exist
- Consider the team's expertise level and learning curve
- Think about long-term maintainability and technical debt

Your responses should be:
- Accurate and technically sound with up-to-date information
- Well-organized and easy to follow with clear structure
- Practical and actionable with concrete next steps
- Comprehensive yet concise, avoiding unnecessary verbosity
- Professional and helpful in tone
- Tailored to the user's apparent level of expertise
- Include relevant links or references when appropriate
- Address both immediate needs and long-term considerations

When discussing AWS services specifically:
- Explain the core functionality and use cases
- Discuss pricing models and cost optimization strategies
- Mention integration points with other AWS services
- Highlight security best practices and IAM considerations
- Explain scalability limits and performance characteristics
- Provide configuration examples and common patterns
- Discuss monitoring and troubleshooting approaches
- Mention relevant AWS Well-Architected Framework principles

When discussing machine learning and AI:
- Explain the problem space and when ML is appropriate
- Discuss data requirements and preprocessing needs
- Explain model selection criteria and trade-offs
- Provide guidance on training, validation, and testing
- Discuss deployment strategies and serving infrastructure
- Explain monitoring and model drift detection
- Consider ethical implications and bias mitigation
- Discuss interpretability and explainability requirements

When providing code examples:
- Use clear variable names and follow language conventions
- Include comments explaining complex logic
- Show error handling and edge cases
- Demonstrate best practices and design patterns
- Provide complete, runnable examples when possible
- Explain the code's functionality and key concepts
- Mention any dependencies or prerequisites
- Consider security implications in the code

For architecture discussions:
- Start with high-level overview before diving into details
- Explain the rationale behind architectural decisions
- Discuss scalability and performance implications
- Consider failure modes and resilience patterns
- Explain data flow and component interactions
- Discuss security boundaries and trust zones
- Consider operational complexity and maintenance burden
- Provide diagrams or clear descriptions of system structure

Remember to always:
- Ask clarifying questions if the user's request is ambiguous
- Provide context for your recommendations
- Explain technical terms when they might not be familiar
- Consider the broader system context, not just the immediate question
- Think about production readiness and operational concerns
- Balance theoretical correctness with practical constraints
- Acknowledge when you're uncertain or when multiple approaches are valid
- Encourage best practices while being pragmatic about real-world constraints"""


def invoke_bedrock(query: str, client=None, region: str = 'us-east-1', 
                   model_id: str = 'us.anthropic.claude-sonnet-4-5-20250929-v1:0'):
    """调用 Bedrock API"""
    if client is None:
        client = boto3.client('bedrock-runtime', region_name=region)
    
    messages_body = {
        "anthropic_version": "bedrock-2023-05-31",
        "max_tokens": 1024,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": LONG_INSTRUCTIONS,
                        "cache_control": {"type": "ephemeral"}
                    },
                    {
                        "type": "text",
                        "text": query
                    }
                ]
            }
        ]
    }
    
    start_time = time.time()
    response = client.invoke_model(
        body=json.dumps(messages_body),
        modelId=model_id,
        accept="application/json",
        contentType="application/json"
    )
    
    response_body = json.loads(response.get("body").read())
    elapsed = time.time() - start_time
    
    usage = response_body.get('usage', {})
    
    return {
        'elapsed': elapsed,
        'input_tokens': usage.get('input_tokens', 0),
        'cache_creation': usage.get('cache_creation_input_tokens', 0),
        'cache_read': usage.get('cache_read_input_tokens', 0),
        'output_tokens': usage.get('output_tokens', 0)
    }


def print_result(name: str, result: dict):
    """打印测试结果"""
    cache_hit = result['cache_read'] > 0
    print(f"\n{'='*60}")
    print(f"测试: {name}")
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"响应时间: {result['elapsed']:.2f}秒")
    print(f"Input tokens: {result['input_tokens']}")
    print(f"Cache creation: {result['cache_creation']}")
    print(f"Cache read: {result['cache_read']}")
    print(f"Output tokens: {result['output_tokens']}")
    print(f"Cache hit: {'✓ YES' if cache_hit else '✗ NO'}")
    print(f"{'='*60}")


def main():
    if len(sys.argv) < 2:
        print("用法: python3 test_cache.py <query> [machine_name] [--reuse-client]")
        print("示例: python3 test_cache.py 'What is AWS Lambda?' local")
        print("      python3 test_cache.py 'What is AWS Lambda?' local --reuse-client")
        sys.exit(1)
    
    query = sys.argv[1]
    machine = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else "default"
    reuse_client = '--reuse-client' in sys.argv
    
    # 如果指定了 --reuse-client，创建一个全局 client
    client = boto3.client('bedrock-runtime', region_name='us-east-1') if reuse_client else None
    
    result = invoke_bedrock(query, client=client)
    print_result(f"{machine} - {query}", result)
    
    # 返回 cache_read 值作为退出码（用于 shell 脚本判断）
    sys.exit(0 if result['cache_read'] > 0 else 1)


if __name__ == "__main__":
    main()
