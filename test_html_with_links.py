#!/usr/bin/env python3
"""
测试带链接的HTML报告生成
"""

import os
import sys
import json
from datetime import datetime

# 添加项目路径
sys.path.append(os.path.dirname(__file__))

from src.ai_report.html_report_generator import HTMLReportGenerator


def create_test_report_with_links():
    """创建包含链接的测试报告数据"""
    return {
        "analysis_date": "2025-09-04",
        "data_source": "测试数据",
        "total_news_count": 6,
        "categories": {
            "主流大模型最新消息": {
                "count": 3,
                "summary": "共发现 3 条相关新闻，其中高影响级别 2 条。",
                "key_points": [
                    {
                        "title": "GPT-5正式发布，性能提升50%",
                        "summary": "OpenAI正式发布GPT-5模型，在各项基准测试中性能较GPT-4提升50%，支持更长上下文和多模态交互。",
                        "impact_level": "high",
                        "related_entities": ["OpenAI", "GPT-5", "GPT-4"],
                        "link": "https://openai.com/gpt5-release"
                    },
                    {
                        "title": "Claude 3.5 Sonnet发布新版本",
                        "summary": "Anthropic发布Claude 3.5 Sonnet的升级版本，在编程和推理能力上有显著提升。",
                        "impact_level": "high",
                        "related_entities": ["Anthropic", "Claude", "Sonnet"],
                        "link": "https://anthropic.com/claude35-sonnet"
                    },
                    {
                        "title": "国产大模型在国际评测中获得突破",
                        "summary": "多个国产大模型在国际权威评测中取得优异成绩，显示了中国AI技术的快速发展。",
                        "impact_level": "medium",
                        "related_entities": ["国产大模型", "AI评测"],
                        "link": "https://example.com/china-ai-breakthrough"
                    }
                ]
            },
            "大模型公司最新消息": {
                "count": 2,
                "summary": "共发现 2 条相关新闻，主要涉及融资和合作。",
                "key_points": [
                    {
                        "title": "Anthropic完成20亿美元融资",
                        "summary": "Anthropic完成新一轮20亿美元融资，投后估值达到150亿美元，将用于扩大研发团队。",
                        "impact_level": "high",
                        "related_entities": ["Anthropic", "融资"],
                        "link": "https://anthropic.com/funding-news"
                    },
                    {
                        "title": "微软与OpenAI扩大合作伙伴关系",
                        "summary": "微软宣布与OpenAI扩大合作，将在Azure云平台上提供更多AI服务，合作金额达到100亿美元。",
                        "impact_level": "medium",
                        "related_entities": ["微软", "OpenAI", "Azure"],
                        "link": "https://microsoft.com/openai-partnership"
                    }
                ]
            },
            "大模型领军人物消息": {
                "count": 1,
                "summary": "共发现 1 条相关新闻。",
                "key_points": [
                    {
                        "title": "Sam Altman谈AI安全和监管",
                        "summary": "OpenAI CEO Sam Altman在最新采访中谈到AI安全的重要性，呼吁建立更完善的AI监管框架。",
                        "impact_level": "medium",
                        "related_entities": ["Sam Altman", "OpenAI", "AI安全"],
                        "link": "https://openai.com/sam-altman-interview"
                    }
                ]
            },
            "显卡算力相关消息": {
                "count": 0,
                "summary": "暂无相关新闻",
                "key_points": []
            }
        },
        "overall_trends": [
            "大模型性能持续提升，竞争日趋激烈",
            "AI公司融资活跃，行业投资热情高涨",
            "AI安全和监管成为行业关注焦点"
        ],
        "investment_opportunities": [
            "关注具有技术优势的AI初创公司",
            "云计算平台将受益于AI需求增长"
        ]
    }


def get_default_config():
    """获取默认配置"""
    return {
        "paths": {
            "data_dir": "./data",
            "log_dir": "./log"
        },
        "ai_report": {
            "output_dir": "./reports",
            "deepseek": {
                "model": "deepseek-chat",
                "max_tokens": 4000,
                "temperature": 0.1
            }
        }
    }


def main():
    """主函数"""
    print("🔗 测试带链接的HTML报告生成")
    print("=" * 50)
    
    try:
        # 创建测试数据
        test_report = create_test_report_with_links()
        
        # 创建HTML生成器
        config = get_default_config()
        html_generator = HTMLReportGenerator(config)
        
        # 生成HTML报告
        target_date = "20250904"
        print("🔄 正在生成带链接的HTML格式报告...")
        html_path = html_generator.generate_html_report(test_report, target_date)
        
        print("✅ HTML报告生成完成！")
        print(f"📁 输出文件: {html_path}")
        
        # 检查文件是否存在
        if os.path.exists(html_path):
            file_size = os.path.getsize(html_path) / 1024  # KB
            print(f"📊 文件大小: {file_size:.2f} KB")
            
            # 检查文件中是否包含链接
            with open(html_path, 'r', encoding='utf-8') as f:
                content = f.read()
                link_count = content.count('href="http')
                print(f"🔗 文件中包含 {link_count} 个外部链接")
        else:
            print("❌ 文件生成失败")
        
    except Exception as e:
        print(f"❌ 生成报告失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
