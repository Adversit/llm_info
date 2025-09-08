#!/usr/bin/env python3
"""
大模型信息获取系统 V3 快速启动脚本
一键运行完整流程
"""

import os
import sys
from datetime import datetime, timedelta

# 添加项目路径
sys.path.append(os.path.dirname(__file__))

def quick_start():
    """快速启动完整流程"""
    print("🚀 大模型信息获取系统 V3 - 快速启动")
    print("="*50)
    
    # 检查环境变量
    from dotenv import load_dotenv
    load_dotenv()
    
    if not os.getenv('DEEPSEEK_API_KEY'):
        print("❌ 错误: DeepSeek API密钥未配置")
        print("请在.env文件中添加:")
        print("DEEPSEEK_API_KEY=sk-your-api-key-here")
        return False
    
    # 确定目标日期（昨天）
    target_date = (datetime.now().date() - timedelta(days=1)).strftime("%Y%m%d")
    print(f"📅 目标日期: {target_date}")
    
    try:
        # 导入主程序
        from main import main
        
        # 设置命令行参数
        import sys
        original_argv = sys.argv.copy()
        sys.argv = ['main.py', '--stage', 'all', '--date', target_date]
        
        # 运行主程序
        main()
        
        # 恢复原始参数
        sys.argv = original_argv
        
        print("\n🎉 系统运行完成!")
        return True
        
    except Exception as e:
        print(f"\n❌ 运行失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主函数"""
    success = quick_start()
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
