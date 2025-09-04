#!/usr/bin/env python3
"""
AI报告生成命令行工具
重构版 - 简化配置管理，优先使用.env文件
"""

import os
import sys
import json
import argparse
from datetime import datetime, timedelta
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.ai_report.ai_report_generator import AIReportGenerator
from src.ai_report.html_report_generator import HTMLReportGenerator


def load_config():
    """加载基础配置文件（不包含API密钥）"""
    config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config.json')
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print("警告: 未找到config.json，使用默认配置")
        return get_default_config()
    except json.JSONDecodeError as e:
        print(f"错误: config.json格式错误 - {e}")
        return get_default_config()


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


def check_environment():
    """检查环境变量配置"""
    api_key = os.getenv('DEEPSEEK_API_KEY')
    api_base = os.getenv('DEEPSEEK_API_BASE')
    
    print("📋 环境配置检查:")
    
    if api_key:
        print(f"✓ DeepSeek API Key: {api_key[:10]}...{api_key[-4:]}")
    else:
        print("✗ DeepSeek API Key 未配置")
        print("  请在.env文件中添加: DEEPSEEK_API_KEY=sk-your-api-key-here")
        return False
    
    if api_base:
        print(f"✓ DeepSeek API Base: {api_base}")
    else:
        print("✓ DeepSeek API Base: 使用默认值")
    
    # 检查数据目录
    config = load_config()
    data_dir = config.get('paths', {}).get('data_dir', './data')
    print(f"✓ 数据目录: {data_dir}")
    
    return True


def print_report_summary(report: dict):
    """打印报告摘要"""
    print("\n" + "="*60)
    print("📊 AI报告生成完成！")
    print("="*60)
    
    print(f"📅 分析日期: {report.get('analysis_date', 'N/A')}")
    print(f"📰 总新闻数量: {report.get('total_news_count', 0)}")
    
    categories = report.get('categories', {})
    if categories:
        print("\n📋 分类统计:")
        for category, data in categories.items():
            count = data.get('count', 0) if isinstance(data, dict) else 0
            print(f"  {category}: {count} 条新闻")
            
            if isinstance(data, dict) and data.get('key_points'):
                high_impact = sum(1 for kp in data['key_points'] if kp.get('impact_level') == 'high')
                if high_impact > 0:
                    print(f"    └─ 高影响级别: {high_impact} 条")
    
    # 显示整体趋势（如果有的话）
    trends = report.get('overall_trends', [])
    if trends:
        print(f"\n🔍 发现趋势: {len(trends)} 个")
        for i, trend in enumerate(trends[:3], 1):
            print(f"  {i}. {trend}")
    
    print("\n" + "="*60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='AI报告生成器（重构版）')
    parser.add_argument(
        '--date', 
        type=str, 
        help='目标日期 (YYYYMMDD)，默认为昨天'
    )
    parser.add_argument(
        '--output-only', 
        action='store_true',
        help='仅显示输出路径，不显示详细摘要'
    )
    parser.add_argument(
        '--check-config', 
        action='store_true',
        help='检查环境配置'
    )
    parser.add_argument(
        '--format',
        choices=['json', 'html', 'both'],
        default='both',
        help='输出格式: json(仅JSON), html(仅HTML), both(两种格式都生成，默认)'
    )
    
    args = parser.parse_args()
    
    # 检查环境配置
    if args.check_config:
        check_environment()
        return
    
    # 验证环境变量
    if not os.getenv('DEEPSEEK_API_KEY'):
        print("❌ 错误: DeepSeek API密钥未配置")
        print("请在.env文件中添加:")
        print("DEEPSEEK_API_KEY=sk-your-api-key-here")
        print("DEEPSEEK_API_BASE=https://api.deepseek.com/v1  # 可选")
        return
    
    # 加载配置
    config = load_config()
    
    # 创建生成器
    try:
        generator = AIReportGenerator(config)
        html_generator = HTMLReportGenerator(config)
    except Exception as e:
        print(f"❌ 创建生成器失败: {e}")
        return
    
    # 生成报告
    try:
        print("🚀 开始生成AI报告...")
        report = generator.generate_report(args.date)
        
        target_date = args.date or (datetime.now().date() - timedelta(days=1)).strftime("%Y%m%d")
        output_files = []
        
        # 根据format参数生成相应格式的报告
        if args.format in ['json', 'both']:
            # JSON格式已经在AIReportGenerator中生成
            data_dir = config.get('paths', {}).get('data_dir', './data')
            json_path = os.path.join(data_dir, target_date, f'ai_report_{target_date}.json')
            if os.path.exists(json_path):
                output_files.append(('JSON', json_path))
        
        if args.format in ['html', 'both']:
            # 生成HTML格式报告
            print("📄 正在生成HTML格式报告...")
            html_path = html_generator.generate_html_report(report, target_date)
            output_files.append(('HTML', html_path))
        
        # 输出结果
        if args.output_only:
            # 仅显示输出路径
            for format_type, path in output_files:
                print(f"{format_type}: {path}")
        else:
            print_report_summary(report)
            print("\n📁 生成的报告文件:")
            for format_type, path in output_files:
                print(f"  {format_type}: {path}")
        
    except Exception as e:
        print(f"❌ 生成报告时出错: {e}")
        import traceback
        print("\n详细错误信息:")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
