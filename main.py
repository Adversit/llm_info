"""
大模型信息获取系统 V3 主程序
"""

import os
import json
import logging
from dotenv import load_dotenv
from src.data_collection import DataCollector
from src.data_processing import DataProcessor
from src.ai_report import AIReportGenerator
from src.email_sender import EmailSender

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
    try:
        # 加载环境变量
        load_dotenv()
        
        # 加载配置
        config = load_config()
        
        # 设置日志
        setup_logging(config)
        logger = logging.getLogger(__name__)
        
        logger.info("=== 大模型信息获取系统 V3 启动 ===")
        
        # 初始化各模块
        data_collector = DataCollector(config)
        data_processor = DataProcessor(config)
        report_generator = AIReportGenerator(config)
        email_sender = EmailSender(config)
        
        # 执行数据收集
        logger.info("开始数据收集...")
        # raw_data = data_collector.collect_data()
        # data_collector.save_data(raw_data, 'raw_data.json')
        
        # 执行数据处理
        logger.info("开始数据处理...")
        # processed_data = data_processor.process_data(raw_data)
        # data_processor.save_processed_data(processed_data, 'raw_data.json')
        
        # 生成AI报告
        logger.info("开始生成AI报告...")
        # report_content = report_generator.generate_report(processed_data)
        
        # 发送邮件报告
        logger.info("开始发送邮件报告...")
        # recipients = [os.getenv('EMAIL_TO')]
        # email_sender.send_report(report_content, recipients)
        
        logger.info("=== 系统运行完成 ===")
        
    except Exception as e:
        logger.error(f"系统运行出错: {str(e)}")
        raise

if __name__ == "__main__":
    main()
