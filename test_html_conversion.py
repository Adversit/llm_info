#!/usr/bin/env python3
"""
HTML格式转换测试脚本
只进行格式转换，不调用AI模型分析
"""

import os
import sys
import json
from datetime import datetime

# 添加项目路径
sys.path.append(os.path.dirname(__file__))

from src.ai_report.html_report_generator import HTMLReportGenerator


def load_existing_report(date_str: str) -> dict:
    """
    加载现有的AI报告JSON文件
    
    Args:
        date_str: 日期字符串 (YYYYMMDD)
        
    Returns:
        dict: AI报告数据
    """
    data_dir = os.path.join(os.path.dirname(__file__), 'data', date_str)
    json_file = os.path.join(data_dir, f'ai_report_{date_str}.json')
    
    if not os.path.exists(json_file):
        raise FileNotFoundError(f"未找到AI报告文件: {json_file}")
    
    with open(json_file, 'r', encoding='utf-8') as f:
        return json.load(f)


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
    print("🔄 HTML格式转换测试")
    print("=" * 50)
    
    # 使用2025年9月3日的数据（因为有现成的JSON文件）
    target_date = "20250903"
    result_date = datetime.now().strftime('%Y%m%d')

    try:
        # 加载现有的AI报告数据
        print(f"📂 加载 {target_date} 的AI报告数据...")
        report_data = load_existing_report(target_date)
        print(f"✓ 成功加载报告数据，包含 {report_data.get('total_news_count', 0)} 条新闻")
        
        # 创建HTML生成器
        config = get_default_config()
        html_generator = HTMLReportGenerator(config)
        
        # 生成HTML报告
        print("🔄 正在生成HTML格式报告...")
        html_path = html_generator.generate_html_report(report_data, result_date)
        
        print("✅ HTML转换完成！")
        print(f"📁 输出文件: {html_path}")
        
        # 检查文件是否存在
        if os.path.exists(html_path):
            file_size = os.path.getsize(html_path) / 1024  # KB
            print(f"📊 文件大小: {file_size:.2f} KB")
        else:
            print("❌ 文件生成失败")
        
    except FileNotFoundError as e:
        print(f"❌ 错误: {e}")
        print("💡 请确保存在对应日期的AI报告JSON文件")
    except Exception as e:
        print(f"❌ 转换失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
