"""
大模型信息获取系统 V3 主程序
集成数据收集、数据处理、AI报告生成、邮件发送四个阶段
"""

import os
import json
import logging
import argparse
from datetime import datetime, timedelta
from dotenv import load_dotenv

def check_dependencies():
    """检查依赖模块"""
    missing_modules = []
    
    try:
        import feedparser
    except ImportError:
        missing_modules.append('feedparser')
    
    try:
        import pandas
    except ImportError:
        missing_modules.append('pandas')
    
    try:
        import requests
    except ImportError:
        missing_modules.append('requests')
    
    if missing_modules:
        print("❌ 缺少必要的依赖模块:")
        for module in missing_modules:
            print(f"  - {module}")
        print("\n请安装缺少的模块:")
        print(f"pip install {' '.join(missing_modules)}")
        return False
    
    return True

def import_modules():
    """动态导入模块"""
    modules = {}
    
    try:
        # 导入数据收集模块
        from src.data_collection.data_processing import DataProcessor
        modules['DataProcessor'] = DataProcessor
        print("✓ 数据收集模块导入成功")
    except Exception as e:
        print(f"⚠️  数据收集模块导入失败: {e}")
        modules['DataProcessor'] = None
    
    try:
        # 导入数据处理模块
        from src.data_processing.data_processing import DataProcessingManager
        modules['DataProcessingManager'] = DataProcessingManager
        print("✓ 数据处理模块导入成功")
    except Exception as e:
        print(f"⚠️  数据处理模块导入失败: {e}")
        modules['DataProcessingManager'] = None
    
    try:
        # 导入AI报告生成模块
        from src.ai_report.ai_report_generator import AIReportGenerator
        from src.ai_report.html_report_generator import HTMLReportGenerator
        modules['AIReportGenerator'] = AIReportGenerator
        modules['HTMLReportGenerator'] = HTMLReportGenerator
        print("✓ AI报告生成模块导入成功")
    except Exception as e:
        print(f"⚠️  AI报告生成模块导入失败: {e}")
        modules['AIReportGenerator'] = None
        modules['HTMLReportGenerator'] = None
    
    try:
        # 导入邮件发送模块
        from src.email_sender.email_sender import EmailSender
        modules['EmailSender'] = EmailSender
        print("✓ 邮件发送模块导入成功")
    except Exception as e:
        print(f"⚠️  邮件发送模块导入失败: {e}")
        modules['EmailSender'] = None
    
    return modules

def setup_logging(config):
    """设置日志配置"""
    log_config = config.get('logging', {})
    log_dir = config.get('paths', {}).get('log_dir', './log')
    os.makedirs(log_dir, exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, log_config.get('level', 'INFO')),
        format=log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s'),
        handlers=[
            logging.FileHandler(os.path.join(log_dir, 'app.log'), encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

def load_config():
    """加载配置文件"""
    with open('config.json', 'r', encoding='utf-8') as f:
        return json.load(f)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='大模型信息获取系统 V3')
    parser.add_argument('--date', type=str, help='目标日期 (YYYYMMDD)，默认为昨天')
    parser.add_argument('--stage', choices=['collect', 'process', 'report', 'email', 'all'], 
                       default='all', help='要运行的阶段')
    parser.add_argument('--format', choices=['json', 'html', 'both'], 
                       default='both', help='报告输出格式')
    parser.add_argument('--no-email', action='store_true', help='不发送邮件')
    parser.add_argument('--test-email', action='store_true', help='仅测试邮件连接')
    parser.add_argument('--check-deps', action='store_true', help='仅检查依赖')
    
    args = parser.parse_args()
    
    # 检查依赖
    if args.check_deps or not check_dependencies():
        return
    
    # 动态导入模块
    print("📦 正在导入模块...")
    modules = import_modules()
    
    try:
        # 加载环境变量
        load_dotenv()
        
        # 加载配置
        config = load_config()
        
        # 设置日志
        setup_logging(config)
        logger = logging.getLogger(__name__)
        
        # 确定目标日期
        if args.date:
            target_date = args.date
        else:
            # 默认使用昨天的日期
            target_date = (datetime.now().date() - timedelta(days=1)).strftime("%Y%m%d")
        
        logger.info("=== 大模型信息获取系统 V3 启动 ===")
        logger.info(f"目标日期: {target_date}")
        logger.info(f"运行阶段: {args.stage}")
        
        # 仅测试邮件连接
        if args.test_email:
            logger.info("测试邮件服务器连接...")
            if modules['EmailSender']:
                email_sender = modules['EmailSender']()
                if email_sender.test_connection():
                    logger.info("✅ 邮件服务器连接测试成功!")
                else:
                    logger.error("❌ 邮件服务器连接测试失败!")
            else:
                logger.error("❌ 邮件发送模块未可用")
            return
        
        # 阶段1: 数据收集
        if args.stage in ['collect', 'all']:
            logger.info("=== 阶段1: 数据收集 ===")
            if modules['DataProcessor']:
                try:
                    data_collector = modules['DataProcessor']()
                    collected_data = data_collector.run_all_collectors(save_data=True)
                    
                    total_collected = sum(len(data) for data in collected_data.values())
                    logger.info(f"数据收集完成，总计收集 {total_collected} 条数据")
                    
                    # 显示各个收集器的结果
                    for collector_name, data in collected_data.items():
                        logger.info(f"  {collector_name}: {len(data)} 条数据")
                        
                except Exception as e:
                    logger.error(f"数据收集阶段失败: {e}")
                    if args.stage == 'collect':
                        return
            else:
                logger.warning("数据收集模块未可用，跳过此阶段")
        
        # 阶段2: 数据处理
        if args.stage in ['process', 'all']:
            logger.info("=== 阶段2: 数据处理 ===")
            if modules['DataProcessingManager']:
                try:
                    data_processor = modules['DataProcessingManager']()
                    processed_results = data_processor.run_all_processors(target_date=target_date, save=True)
                    
                    total_processed = sum(len(df) for df in processed_results.values())
                    logger.info(f"数据处理完成，总计处理 {total_processed} 条数据")
                    
                    # 显示各个处理器的结果
                    for processor_name, df in processed_results.items():
                        logger.info(f"  {processor_name}: {len(df)} 条数据")
                    
                    # 合并处理后的数据
                    if processed_results:
                        combined_data = data_processor.combine_processed_data(processed_results, target_date)
                        if not combined_data.empty:
                            combined_file = data_processor.save_combined_data(combined_data, target_date)
                            logger.info(f"合并数据已保存: {combined_file}")
                        
                except Exception as e:
                    logger.error(f"数据处理阶段失败: {e}")
                    if args.stage == 'process':
                        return
            else:
                logger.warning("数据处理模块未可用，跳过此阶段")
        
        # 阶段3: AI报告生成
        if args.stage in ['report', 'all']:
            logger.info("=== 阶段3: AI报告生成 ===")
            if modules['AIReportGenerator'] and modules['HTMLReportGenerator']:
                try:
                    # 检查API密钥
                    if not os.getenv('DEEPSEEK_API_KEY'):
                        logger.error("❌ DeepSeek API密钥未配置，无法生成AI报告")
                        logger.info("请在.env文件中添加: DEEPSEEK_API_KEY=sk-your-api-key-here")
                        if args.stage == 'report':
                            return
                    else:
                        # 生成AI分析报告
                        ai_generator = modules['AIReportGenerator'](config)
                        report = ai_generator.generate_report(target_date)
                        
                        logger.info(f"AI报告生成完成，分析了 {report.get('total_news_count', 0)} 条新闻")
                        
                        # 显示分类统计
                        categories = report.get('categories', {})
                        for category, data in categories.items():
                            count = data.get('count', 0) if isinstance(data, dict) else 0
                            if count > 0:
                                logger.info(f"  {category}: {count} 条新闻")
                        
                        # 生成HTML格式报告
                        if args.format in ['html', 'both']:
                            html_generator = modules['HTMLReportGenerator'](config)
                            html_path = html_generator.generate_html_report(report, target_date)
                            logger.info(f"HTML报告已生成: {html_path}")
                        
                except Exception as e:
                    logger.error(f"AI报告生成阶段失败: {e}")
                    if args.stage == 'report':
                        return
            else:
                logger.warning("AI报告生成模块未可用，跳过此阶段")
        
        # 阶段4: 邮件发送
        if args.stage in ['email', 'all'] and not args.no_email:
            logger.info("=== 阶段4: 邮件发送 ===")
            if modules['EmailSender']:
                try:
                    # 检查HTML报告是否存在
                    reports_dir = config.get('ai_report', {}).get('output_dir', './reports')
                    html_file = os.path.join(reports_dir, f'ai_report_{target_date}.html')
                    
                    if os.path.exists(html_file):
                        email_sender = modules['EmailSender']()
                        
                        # 测试邮件连接
                        if email_sender.test_connection():
                            # 发送报告
                            success = email_sender.send_html_report(html_file, target_date)
                            if success:
                                logger.info("✅ 邮件发送成功!")
                            else:
                                logger.error("❌ 邮件发送失败!")
                        else:
                            logger.error("❌ 邮件服务器连接失败，无法发送邮件")
                    else:
                        logger.warning(f"HTML报告文件不存在，无法发送邮件: {html_file}")
                        
                except Exception as e:
                    logger.error(f"邮件发送阶段失败: {e}")
                    if args.stage == 'email':
                        return
            else:
                logger.warning("邮件发送模块未可用，跳过此阶段")
        
        logger.info("=== 系统运行完成 ===")
        
        # 显示最终结果摘要
        print_final_summary(target_date, config)
        
    except Exception as e:
        print(f"系统运行出错: {str(e)}")
        import traceback
        traceback.print_exc()
        raise


def print_final_summary(target_date: str, config: dict):
    """打印最终结果摘要"""
    print("\n" + "="*60)
    print("🎉 大模型信息获取系统运行完成!")
    print("="*60)
    
    # 检查各个输出文件
    data_dir = config.get('paths', {}).get('data_dir', './data')
    reports_dir = config.get('ai_report', {}).get('output_dir', './reports')
    
    # 数据文件
    daily_data_dir = os.path.join(data_dir, target_date)
    if os.path.exists(daily_data_dir):
        print(f"📁 数据目录: {daily_data_dir}")
        data_files = [f for f in os.listdir(daily_data_dir) if f.endswith('.csv')]
        for file in data_files:
            filepath = os.path.join(daily_data_dir, file)
            if os.path.exists(filepath):
                import pandas as pd
                try:
                    df = pd.read_csv(filepath)
                    print(f"  📄 {file}: {len(df)} 条记录")
                except:
                    print(f"  📄 {file}: 文件存在")
    
    # AI报告文件
    json_report = os.path.join(daily_data_dir, f'ai_report_{target_date}.json')
    html_report = os.path.join(reports_dir, f'ai_report_{target_date}.html')
    
    if os.path.exists(json_report):
        print(f"📊 JSON报告: {json_report}")
    if os.path.exists(html_report):
        print(f"📄 HTML报告: {html_report}")
    
    print(f"\n📅 处理日期: {target_date}")
    print("✅ 所有阶段已完成")
    print("="*60)

if __name__ == "__main__":
    main()
