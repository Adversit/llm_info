#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据处理统一管理器
用于统一启动和管理所有数据处理模块
"""

import os
import sys
import argparse
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
import pandas as pd

# 添加项目根目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.join(current_dir, '..', '..')
sys.path.insert(0, project_root)

# 导入各个处理器
from src.data_processing.web_scraper_processor import WebScraperProcessor
from src.data_processing.wechat_rss_processor import WechatRSSProcessor
from src.data_processing.general_rss_processor import GeneralRSSProcessor


class DataProcessingManager:
    """数据处理统一管理器"""
    
    def __init__(self, data_dir: str = None):
        """初始化管理器
        
        Args:
            data_dir: 数据目录路径，默认为项目根目录下的data文件夹
        """
        if data_dir is None:
            data_dir = os.path.join(project_root, 'data')
        
        self.data_dir = data_dir
        self.logger = self._setup_logger()
        
        # 初始化各个处理器
        self.processors = {
            'web_scraper': {
                'class': WebScraperProcessor,
                'instance': None,
                'description': '网站爬虫数据处理器',
                'source_file': 'web_scraper_data.csv',
                'processed_file': 'processed_web_scraper_data.csv',
                'enabled': True
            },
            'wechat_rss': {
                'class': WechatRSSProcessor,
                'instance': None,
                'description': '微信RSS数据处理器',
                'source_file': 'wechat_rss_collector.csv',
                'processed_file': 'processed_wechat_rss_data.csv',
                'enabled': True
            },
            'general_rss': {
                'class': GeneralRSSProcessor,
                'instance': None,
                'description': '通用RSS数据处理器',
                'source_file': 'general_rss_collector.csv',
                'processed_file': 'processed_general_rss_data.csv',
                'enabled': True
            }
        }
        
        # 创建处理器实例
        self._initialize_processors()
        
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger('DataProcessingManager')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # 创建日志目录
            log_dir = os.path.join(project_root, 'log')
            os.makedirs(log_dir, exist_ok=True)
            
            # 文件处理器
            file_handler = logging.FileHandler(
                os.path.join(log_dir, 'data_processing_manager.log'),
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
    
    def _initialize_processors(self):
        """初始化所有处理器实例"""
        for name, config in self.processors.items():
            try:
                config['instance'] = config['class'](self.data_dir)
                self.logger.info(f"初始化处理器成功: {name}")
            except Exception as e:
                self.logger.error(f"初始化处理器失败 {name}: {e}")
                config['enabled'] = False
    
    def get_available_processors(self) -> List[str]:
        """获取所有可用的处理器名称"""
        return [name for name, config in self.processors.items() if config['enabled']]
    
    def get_processor_status(self) -> Dict[str, Any]:
        """获取所有处理器的状态信息"""
        status = {
            'total_processors': len(self.processors),
            'enabled_processors': len(self.get_available_processors()),
            'processors': {}
        }
        
        for name, config in self.processors.items():
            status['processors'][name] = {
                'description': config['description'],
                'enabled': config['enabled'],
                'source_file': config['source_file'],
                'processed_file': config['processed_file']
            }
        
        return status
    
    def check_source_files(self, target_date: str = None) -> Dict[str, Dict[str, Any]]:
        """检查源文件是否存在
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            各处理器的源文件状态
        """
        if target_date is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            target_date = yesterday.strftime("%Y%m%d")
        
        file_status = {}
        
        for name, config in self.processors.items():
            if not config['enabled']:
                continue
                
            processor = config['instance']
            source_path = processor.get_source_file_path(target_date)
            
            file_info = {
                'path': source_path,
                'exists': os.path.exists(source_path),
                'size': 0,
                'records': 0
            }
            
            if file_info['exists']:
                try:
                    file_info['size'] = os.path.getsize(source_path)
                    # 尝试读取文件获取记录数
                    df = pd.read_csv(source_path)
                    file_info['records'] = len(df)
                except Exception as e:
                    self.logger.warning(f"读取文件 {source_path} 失败: {e}")
            
            file_status[name] = file_info
        
        return file_status
    
    def run_processor(self, processor_name: str, target_date: str = None, 
                     save: bool = True, **kwargs) -> pd.DataFrame:
        """运行单个处理器
        
        Args:
            processor_name: 处理器名称
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            save: 是否保存处理后的数据
            **kwargs: 传递给处理器的额外参数
            
        Returns:
            处理后的数据
        """
        if processor_name not in self.processors:
            raise ValueError(f"未知的处理器: {processor_name}")
        
        config = self.processors[processor_name]
        if not config['enabled']:
            self.logger.warning(f"处理器 {processor_name} 已禁用")
            return pd.DataFrame()
        
        processor = config['instance']
        
        self.logger.info(f"开始运行处理器: {processor_name}")
        self.logger.info(f"描述: {config['description']}")
        
        try:
            # 特殊处理general_rss的filter_languages参数
            if processor_name == 'general_rss' and 'filter_languages' in kwargs:
                result = processor.run(target_date, save, kwargs['filter_languages'])
            else:
                result = processor.run(target_date, save)
            
            self.logger.info(f"处理器 {processor_name} 完成，处理了 {len(result)} 条数据")
            return result
            
        except Exception as e:
            self.logger.error(f"运行处理器 {processor_name} 时出错: {e}")
            raise
    
    def run_all_processors(self, target_date: str = None, save: bool = True, 
                          **kwargs) -> Dict[str, pd.DataFrame]:
        """运行所有启用的处理器
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            save: 是否保存处理后的数据
            **kwargs: 传递给处理器的额外参数
            
        Returns:
            各个处理器的处理结果
        """
        self.logger.info("开始运行所有启用的数据处理器")
        
        results = {}
        available_processors = self.get_available_processors()
        
        # 检查源文件状态
        file_status = self.check_source_files(target_date)
        
        for processor_name in available_processors:
            # 检查源文件是否存在
            if not file_status.get(processor_name, {}).get('exists', False):
                self.logger.warning(f"跳过处理器 {processor_name}：源文件不存在")
                results[processor_name] = pd.DataFrame()
                continue
            
            try:
                result = self.run_processor(processor_name, target_date, save, **kwargs)
                results[processor_name] = result
            except Exception as e:
                self.logger.error(f"处理器 {processor_name} 运行失败: {e}")
                results[processor_name] = pd.DataFrame()
        
        # 统计总处理数据量
        total_count = sum(len(df) for df in results.values())
        self.logger.info(f"所有处理器完成，总共处理了 {total_count} 条数据")
        
        return results
    
    def run_processors_by_type(self, processor_types: List[str], target_date: str = None,
                              save: bool = True, **kwargs) -> Dict[str, pd.DataFrame]:
        """按类型运行处理器
        
        Args:
            processor_types: 要运行的处理器类型列表
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            save: 是否保存处理后的数据
            **kwargs: 传递给处理器的额外参数
            
        Returns:
            指定处理器的处理结果
        """
        results = {}
        
        for processor_name in processor_types:
            if processor_name in self.processors:
                try:
                    result = self.run_processor(processor_name, target_date, save, **kwargs)
                    results[processor_name] = result
                except Exception as e:
                    self.logger.error(f"处理器 {processor_name} 运行失败: {e}")
                    results[processor_name] = pd.DataFrame()
            else:
                self.logger.warning(f"未知的处理器类型: {processor_name}")
        
        return results
    
    def combine_processed_data(self, results: Dict[str, pd.DataFrame], 
                             target_date: str = None) -> pd.DataFrame:
        """合并所有处理后的数据
        
        Args:
            results: 各处理器的处理结果
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            合并后的数据
        """
        if not results:
            return pd.DataFrame()
        
        # 过滤空结果
        valid_results = {name: df for name, df in results.items() if not df.empty}
        
        if not valid_results:
            self.logger.warning("没有有效的处理结果可合并")
            return pd.DataFrame()
        
        # 添加来源标识
        combined_data = []
        for source_name, df in valid_results.items():
            df_copy = df.copy()
            df_copy['data_source'] = source_name
            combined_data.append(df_copy)
        
        # 合并数据
        combined_df = pd.concat(combined_data, ignore_index=True)
        
        # 去除重复（基于title和link）
        original_count = len(combined_df)
        combined_df = combined_df.drop_duplicates(subset=['title', 'link'], keep='first')
        removed_count = original_count - len(combined_df)
        
        self.logger.info(f"数据合并完成，合并前 {original_count} 条，去重后 {len(combined_df)} 条，移除 {removed_count} 条重复")
        
        return combined_df
    
    def save_combined_data(self, combined_df: pd.DataFrame, target_date: str = None) -> str:
        """保存合并后的数据
        
        Args:
            combined_df: 合并后的数据
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            保存文件的路径
        """
        if combined_df.empty:
            self.logger.warning("没有数据需要保存")
            return ""
        
        if target_date is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            target_date = yesterday.strftime("%Y%m%d")
        
        # 构建保存路径
        filename = f'combined_processed_data_{target_date}.csv'
        file_path = os.path.join(self.data_dir, target_date, filename)
        
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        try:
            combined_df.to_csv(file_path, index=False, encoding='utf-8-sig')
            self.logger.info(f"合并后的数据已保存到: {file_path}")
            return file_path
        except Exception as e:
            self.logger.error(f"保存合并数据失败: {e}")
            return ""
    
    def get_processing_summary(self, target_date: str = None) -> Dict[str, Any]:
        """获取处理结果汇总
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            处理结果汇总信息
        """
        if target_date is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            target_date = yesterday.strftime("%Y%m%d")
        
        summary = {
            'date': target_date,
            'data_directory': os.path.join(self.data_dir, target_date),
            'source_files': {},
            'processed_files': {},
            'total_source_records': 0,
            'total_processed_records': 0
        }
        
        # 检查源文件和处理后文件
        for name, config in self.processors.items():
            if not config['enabled']:
                continue
            
            processor = config['instance']
            
            # 源文件信息
            source_path = processor.get_source_file_path(target_date)
            source_info = {
                'path': source_path,
                'exists': os.path.exists(source_path),
                'records': 0
            }
            
            if source_info['exists']:
                try:
                    df = pd.read_csv(source_path)
                    source_info['records'] = len(df)
                    summary['total_source_records'] += source_info['records']
                except:
                    pass
            
            summary['source_files'][name] = source_info
            
            # 处理后文件信息
            processed_path = processor.get_processed_file_path(target_date)
            processed_info = {
                'path': processed_path,
                'exists': os.path.exists(processed_path),
                'records': 0
            }
            
            if processed_info['exists']:
                try:
                    df = pd.read_csv(processed_path)
                    processed_info['records'] = len(df)
                    summary['total_processed_records'] += processed_info['records']
                except:
                    pass
            
            summary['processed_files'][name] = processed_info
        
        return summary
    
    def add_processor(self, name: str, processor_class, description: str, 
                     source_file: str, processed_file: str, enabled: bool = True) -> bool:
        """添加新的处理器
        
        Args:
            name: 处理器名称
            processor_class: 处理器类
            description: 描述信息
            source_file: 源文件名
            processed_file: 处理后文件名
            enabled: 是否启用
            
        Returns:
            是否添加成功
        """
        if name in self.processors:
            self.logger.warning(f"处理器 {name} 已存在")
            return False
        
        try:
            self.processors[name] = {
                'class': processor_class,
                'instance': processor_class(self.data_dir),
                'description': description,
                'source_file': source_file,
                'processed_file': processed_file,
                'enabled': enabled
            }
            
            self.logger.info(f"已添加新处理器: {name}")
            return True
        except Exception as e:
            self.logger.error(f"添加处理器 {name} 失败: {e}")
            return False
    
    def enable_processor(self, processor_name: str) -> bool:
        """启用指定的处理器"""
        if processor_name in self.processors:
            self.processors[processor_name]['enabled'] = True
            self.logger.info(f"已启用处理器: {processor_name}")
            return True
        return False
    
    def disable_processor(self, processor_name: str) -> bool:
        """禁用指定的处理器"""
        if processor_name in self.processors:
            self.processors[processor_name]['enabled'] = False
            self.logger.info(f"已禁用处理器: {processor_name}")
            return True
        return False


def main():
    """主函数 - 命令行接口"""
    parser = argparse.ArgumentParser(description='数据处理统一管理器')
    parser.add_argument('--date', '-d', type=str, 
                       help='目标日期 (YYYYMMDD)，默认为昨天')
    parser.add_argument('--processor', '-p', type=str,
                       choices=['web_scraper', 'wechat_rss', 'general_rss', 'all'],
                       default='all', help='要运行的处理器')
    parser.add_argument('--types', '-t', type=str, nargs='+',
                       choices=['web_scraper', 'wechat_rss', 'general_rss'],
                       help='按类型运行多个处理器')
    parser.add_argument('--no-save', action='store_true', help='不保存处理后的数据')
    parser.add_argument('--combine', action='store_true', help='合并所有处理后的数据')
    parser.add_argument('--status', action='store_true', help='显示处理器状态')
    parser.add_argument('--summary', action='store_true', help='显示处理结果汇总')
    parser.add_argument('--check-files', action='store_true', help='检查源文件状态')
    parser.add_argument('--filter-languages', type=str, nargs='+',
                       choices=['zh', 'en'], help='过滤语言（仅适用于general_rss）')
    parser.add_argument('--data-dir', type=str, help='数据目录路径')
    
    args = parser.parse_args()
    
    # 创建管理器
    manager = DataProcessingManager(args.data_dir)
    
    try:
        # 显示状态
        if args.status:
            status = manager.get_processor_status()
            print(f"总处理器数: {status['total_processors']}")
            print(f"启用处理器数: {status['enabled_processors']}")
            print("\n处理器详情:")
            for name, info in status['processors'].items():
                status_text = "启用" if info['enabled'] else "禁用"
                print(f"  {name}: {info['description']} [{status_text}]")
                print(f"    源文件: {info['source_file']}")
                print(f"    处理后文件: {info['processed_file']}")
            return
        
        # 检查文件状态
        if args.check_files:
            file_status = manager.check_source_files(args.date)
            print(f"源文件状态检查 (日期: {args.date or '昨天'}):")
            for name, info in file_status.items():
                exists_text = "存在" if info['exists'] else "不存在"
                print(f"  {name}: {info['path']} [{exists_text}]")
                if info['exists']:
                    print(f"    大小: {info['size']} 字节, 记录数: {info['records']}")
            return
        
        # 显示处理结果汇总
        if args.summary:
            summary = manager.get_processing_summary(args.date)
            print(f"处理结果汇总 (日期: {summary['date']}):")
            print(f"数据目录: {summary['data_directory']}")
            print(f"总源记录数: {summary['total_source_records']}")
            print(f"总处理记录数: {summary['total_processed_records']}")
            
            print("\n源文件:")
            for name, info in summary['source_files'].items():
                exists_text = "存在" if info['exists'] else "不存在"
                print(f"  {name}: {info['records']} 条记录 [{exists_text}]")
            
            print("\n处理后文件:")
            for name, info in summary['processed_files'].items():
                exists_text = "存在" if info['exists'] else "不存在"
                print(f"  {name}: {info['records']} 条记录 [{exists_text}]")
            return
        
        # 运行处理器
        save_data = not args.no_save
        kwargs = {}
        
        if args.filter_languages:
            kwargs['filter_languages'] = args.filter_languages
        
        if args.types:
            # 按类型运行
            print(f"按类型运行处理器: {', '.join(args.types)}")
            results = manager.run_processors_by_type(args.types, args.date, save_data, **kwargs)
        elif args.processor == 'all':
            # 运行所有处理器
            print("运行所有启用的处理器")
            results = manager.run_all_processors(args.date, save_data, **kwargs)
        else:
            # 运行单个处理器
            print(f"运行处理器: {args.processor}")
            result = manager.run_processor(args.processor, args.date, save_data, **kwargs)
            results = {args.processor: result}
        
        # 显示结果
        print("\n处理结果:")
        total_count = 0
        for processor_name, df in results.items():
            count = len(df)
            total_count += count
            print(f"  {processor_name}: {count} 条数据")
        
        print(f"\n总计: {total_count} 条数据")
        
        # 合并数据（如果请求）
        if args.combine and results:
            print("\n合并所有处理后的数据...")
            combined_df = manager.combine_processed_data(results, args.date)
            if not combined_df.empty and save_data:
                combined_path = manager.save_combined_data(combined_df, args.date)
                print(f"合并后的数据已保存到: {combined_path}")
                print(f"合并后总计: {len(combined_df)} 条数据")
        
    except Exception as e:
        print(f"运行出错: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
