#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据处理器
统一管理和启动不同数据源的信息获取
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path

# 添加项目根目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.join(current_dir, '..', '..')
sys.path.insert(0, project_root)

# 导入各个数据收集器
from src.data_collection.web_scraper_collector import WebScraperCollector
from src.data_collection.wechat_rss_collector import RSSCollector
from src.data_collection.general_rss_collector import GeneralRSSCollector


class DataProcessor:
    """数据处理器 - 统一管理所有数据源"""
    
    def __init__(self, config_path: str = None):
        """初始化数据处理器"""
        if config_path is None:
            config_path = os.path.join(project_root, 'config.json')
        
        self.config_path = config_path
        self.config = self._load_config()
        self.logger = self._setup_logger()
        
        # 可用的数据收集器
        self.collectors = {
            'web_scraper': {
                'class': WebScraperCollector,
                'description': '网站爬虫收集器 - 爬取指定网站的AI相关新闻',
                'enabled': self.config.get('data_collection', {}).get('web_scraper', {}).get('enabled', True)
            },
            'wechat_rss': {
                'class': RSSCollector,
                'description': '微信RSS收集器 - 收集微信公众号RSS源',
                'enabled': self.config.get('data_collection', {}).get('wechat_rss', {}).get('enabled', True)
            },
            'general_rss': {
                'class': GeneralRSSCollector,
                'description': '通用RSS收集器 - 收集非微信RSS源',
                'enabled': self.config.get('data_collection', {}).get('general_rss', {}).get('enabled', True)
            }
        }
        
    def _load_config(self) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.error(f"配置文件未找到: {self.config_path}")
            return {}
        except json.JSONDecodeError as e:
            self.logger.error(f"配置文件格式错误: {e}")
            return {}
    
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger('DataProcessor')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # 创建日志目录
            log_dir = os.path.join(project_root, 'log')
            os.makedirs(log_dir, exist_ok=True)
            
            # 文件处理器
            file_handler = logging.FileHandler(
                os.path.join(log_dir, 'data_processor.log'),
                encoding='utf-8'
            )
            file_handler.setLevel(logging.INFO)
            
            # 控制台处理器
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            
            # 格式化器
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            logger.addHandler(file_handler)
            logger.addHandler(console_handler)
        
        return logger
    
    def run_collector(self, collector_name: str, save_data: bool = True, **kwargs) -> List[Dict[str, Any]]:
        """运行指定的数据收集器
        
        Args:
            collector_name: 收集器名称 ('web_scraper', 'wechat_rss', 'general_rss')
            save_data: 是否保存数据到文件
            **kwargs: 传递给收集器的额外参数
            
        Returns:
            收集到的数据列表
        """
        if collector_name not in self.collectors:
            raise ValueError(f"未知的收集器: {collector_name}")
        
        collector_info = self.collectors[collector_name]
        
        if not collector_info['enabled']:
            self.logger.warning(f"收集器 {collector_name} 已禁用")
            return []
        
        self.logger.info(f"开始运行收集器: {collector_name}")
        self.logger.info(f"描述: {collector_info['description']}")
        
        try:
            # 创建收集器实例
            if collector_name == 'web_scraper':
                collector = collector_info['class'](self.config_path)
                data = collector.collect_web_data()
            elif collector_name in ['wechat_rss', 'general_rss']:
                collector = collector_info['class'](self.config)
                data = collector.collect_data()
            else:
                raise ValueError(f"不支持的收集器类型: {collector_name}")
            
            self.logger.info(f"收集器 {collector_name} 完成，获得 {len(data)} 条数据")
            
            # 保存数据
            if save_data and data:
                filepath = collector.save_to_csv(data)
                self.logger.info(f"数据已保存到: {filepath}")
            
            return data
            
        except Exception as e:
            self.logger.error(f"运行收集器 {collector_name} 时出错: {e}")
            raise
    
    def run_all_collectors(self, save_data: bool = True, **kwargs) -> Dict[str, List[Dict[str, Any]]]:
        """运行所有启用的数据收集器
        
        Args:
            save_data: 是否保存数据到文件
            **kwargs: 传递给收集器的额外参数
            
        Returns:
            各个收集器的数据字典
        """
        all_data = {}
        
        self.logger.info("开始运行所有启用的数据收集器")
        
        for collector_name, collector_info in self.collectors.items():
            if collector_info['enabled']:
                try:
                    data = self.run_collector(collector_name, save_data, **kwargs)
                    all_data[collector_name] = data
                except Exception as e:
                    self.logger.error(f"收集器 {collector_name} 运行失败: {e}")
                    all_data[collector_name] = []
        
        # 统计总数据量
        total_count = sum(len(data) for data in all_data.values())
        self.logger.info(f"所有收集器完成，总共获得 {total_count} 条数据")
        
        return all_data
    
    def run_collectors_by_category(self, categories: List[str], save_data: bool = True, **kwargs) -> Dict[str, List[Dict[str, Any]]]:
        """按类别运行收集器
        
        Args:
            categories: 数据类别列表 (如 ['web', 'rss', 'api'])
            save_data: 是否保存数据到文件
            **kwargs: 传递给收集器的额外参数
            
        Returns:
            各个收集器的数据字典
        """
        category_mapping = {
            'web': ['web_scraper'],
            'rss': ['wechat_rss', 'general_rss'],
            'wechat': ['wechat_rss'],
            'general': ['general_rss'],
            'api': []  # 预留给未来的API收集器
        }
        
        collectors_to_run = []
        for category in categories:
            if category in category_mapping:
                collectors_to_run.extend(category_mapping[category])
            else:
                self.logger.warning(f"未知的数据类别: {category}")
        
        # 去重
        collectors_to_run = list(set(collectors_to_run))
        
        all_data = {}
        for collector_name in collectors_to_run:
            if collector_name in self.collectors and self.collectors[collector_name]['enabled']:
                try:
                    data = self.run_collector(collector_name, save_data, **kwargs)
                    all_data[collector_name] = data
                except Exception as e:
                    self.logger.error(f"收集器 {collector_name} 运行失败: {e}")
                    all_data[collector_name] = []
        
        return all_data
    
    def get_collectors_status(self) -> Dict[str, Any]:
        """获取所有收集器的状态信息"""
        status = {
            'total_collectors': len(self.collectors),
            'enabled_collectors': sum(1 for c in self.collectors.values() if c['enabled']),
            'collectors': {}
        }
        
        for name, info in self.collectors.items():
            status['collectors'][name] = {
                'description': info['description'],
                'enabled': info['enabled'],
                'class_name': info['class'].__name__
            }
        
        return status
    
    def enable_collector(self, collector_name: str) -> bool:
        """启用指定的收集器"""
        if collector_name in self.collectors:
            self.collectors[collector_name]['enabled'] = True
            self.logger.info(f"已启用收集器: {collector_name}")
            return True
        return False
    
    def disable_collector(self, collector_name: str) -> bool:
        """禁用指定的收集器"""
        if collector_name in self.collectors:
            self.collectors[collector_name]['enabled'] = False
            self.logger.info(f"已禁用收集器: {collector_name}")
            return True
        return False
    
    def add_collector(self, name: str, collector_class, description: str, enabled: bool = True) -> bool:
        """添加新的收集器
        
        Args:
            name: 收集器名称
            collector_class: 收集器类
            description: 描述信息
            enabled: 是否启用
            
        Returns:
            是否添加成功
        """
        if name in self.collectors:
            self.logger.warning(f"收集器 {name} 已存在")
            return False
        
        self.collectors[name] = {
            'class': collector_class,
            'description': description,
            'enabled': enabled
        }
        
        self.logger.info(f"已添加新收集器: {name}")
        return True
    
    def get_data_summary(self, date_str: str = None) -> Dict[str, Any]:
        """获取指定日期的数据汇总
        
        Args:
            date_str: 日期字符串，格式YYYYMMDD，默认为昨天
            
        Returns:
            数据汇总信息
        """
        if date_str is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            date_str = yesterday.strftime("%Y%m%d")
        
        data_dir = os.path.join(project_root, 'data', date_str)
        
        summary = {
            'date': date_str,
            'data_directory': data_dir,
            'files': {},
            'total_records': 0
        }
        
        # 检查各个数据文件
        expected_files = {
            'web_scraper_data.csv': 'Web爬虫数据',
            'wechat_rss_collector.csv': '微信RSS数据',
            'general_rss_collector.csv': '通用RSS数据'
        }
        
        for filename, description in expected_files.items():
            filepath = os.path.join(data_dir, filename)
            if os.path.exists(filepath):
                try:
                    import pandas as pd
                    df = pd.read_csv(filepath)
                    record_count = len(df)
                    summary['files'][filename] = {
                        'description': description,
                        'exists': True,
                        'record_count': record_count,
                        'file_size': os.path.getsize(filepath)
                    }
                    summary['total_records'] += record_count
                except Exception as e:
                    summary['files'][filename] = {
                        'description': description,
                        'exists': True,
                        'record_count': 0,
                        'error': str(e)
                    }
            else:
                summary['files'][filename] = {
                    'description': description,
                    'exists': False,
                    'record_count': 0
                }
        
        return summary


def main():
    """主函数 - 命令行接口"""
    parser = argparse.ArgumentParser(description='数据处理器 - 统一管理数据收集')
    parser.add_argument('--config', '-c', type=str, help='配置文件路径')
    parser.add_argument('--collector', '-col', type=str, 
                       choices=['web_scraper', 'wechat_rss', 'general_rss', 'all'],
                       default='all', help='要运行的收集器')
    parser.add_argument('--category', '-cat', type=str, nargs='+',
                       choices=['web', 'rss', 'wechat', 'general', 'api'],
                       help='按类别运行收集器')
    parser.add_argument('--no-save', action='store_true', help='不保存数据到文件')
    parser.add_argument('--status', action='store_true', help='显示收集器状态')
    parser.add_argument('--summary', type=str, help='显示指定日期的数据汇总 (YYYYMMDD)')
    parser.add_argument('--enable', type=str, help='启用指定收集器')
    parser.add_argument('--disable', type=str, help='禁用指定收集器')
    
    args = parser.parse_args()
    
    # 创建数据处理器
    processor = DataProcessor(args.config)
    
    try:
        # 显示状态
        if args.status:
            status = processor.get_collectors_status()
            print(f"总收集器数: {status['total_collectors']}")
            print(f"启用收集器数: {status['enabled_collectors']}")
            print("\n收集器详情:")
            for name, info in status['collectors'].items():
                status_text = "启用" if info['enabled'] else "禁用"
                print(f"  {name}: {info['description']} [{status_text}]")
            return
        
        # 显示数据汇总
        if args.summary:
            summary = processor.get_data_summary(args.summary)
            print(f"日期: {summary['date']}")
            print(f"数据目录: {summary['data_directory']}")
            print(f"总记录数: {summary['total_records']}")
            print("\n文件详情:")
            for filename, info in summary['files'].items():
                if info['exists']:
                    print(f"  {filename}: {info['description']} - {info['record_count']} 条记录")
                else:
                    print(f"  {filename}: {info['description']} - 文件不存在")
            return
        
        # 启用/禁用收集器
        if args.enable:
            if processor.enable_collector(args.enable):
                print(f"已启用收集器: {args.enable}")
            else:
                print(f"收集器不存在: {args.enable}")
            return
        
        if args.disable:
            if processor.disable_collector(args.disable):
                print(f"已禁用收集器: {args.disable}")
            else:
                print(f"收集器不存在: {args.disable}")
            return
        
        # 运行收集器
        save_data = not args.no_save
        
        if args.category:
            # 按类别运行
            print(f"按类别运行收集器: {', '.join(args.category)}")
            data = processor.run_collectors_by_category(args.category, save_data)
        elif args.collector == 'all':
            # 运行所有收集器
            print("运行所有启用的收集器")
            data = processor.run_all_collectors(save_data)
        else:
            # 运行指定收集器
            print(f"运行收集器: {args.collector}")
            collector_data = processor.run_collector(args.collector, save_data)
            data = {args.collector: collector_data}
        
        # 显示结果
        print("\n收集结果:")
        total_count = 0
        for collector_name, collector_data in data.items():
            count = len(collector_data)
            total_count += count
            print(f"  {collector_name}: {count} 条数据")
        
        print(f"\n总计: {total_count} 条数据")
        
    except Exception as e:
        print(f"运行出错: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
