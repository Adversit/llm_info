"""
数据收集模块
负责从各种数据源收集AI模型相关信息
"""

import os
import json
import logging
from typing import Dict, List, Any
from .wechat_rss_collector import RSSCollector as WechatRSSCollector
from .general_rss_collector import GeneralRSSCollector
from .x_api_collector import XAPICollector
from .web_scraper_collector import WebScraperCollector

class DataCollector:
    """数据收集器基类"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # 初始化各种收集器
        self.wechat_rss_collector = WechatRSSCollector(config)
        self.general_rss_collector = GeneralRSSCollector(config)
        self.x_api_collector = XAPICollector()
        self.web_scraper_collector = WebScraperCollector()
        
    def collect_all_data(self) -> Dict[str, List[Dict[str, Any]]]:
        """收集所有数据源的数据"""
        all_data = {}
        
        # 收集微信RSS数据
        self.logger.info("开始收集微信RSS数据...")
        wechat_data = self.wechat_rss_collector.collect_data()
        all_data['wechat_rss'] = wechat_data
        
        # 收集通用RSS数据
        self.logger.info("开始收集通用RSS数据...")
        general_data = self.general_rss_collector.collect_data()
        all_data['general_rss'] = general_data
        
        # 收集X平台数据
        if self.config.get('data_collection', {}).get('x_api', {}).get('enabled', False):
            self.logger.info("开始收集X平台数据...")
            x_data = self.x_api_collector.collect_x_data()
            all_data['x_api'] = x_data
        
        # 收集网站爬虫数据
        if self.config.get('data_collection', {}).get('web_scraper', {}).get('enabled', False):
            self.logger.info("开始收集网站爬虫数据...")
            web_data = self.web_scraper_collector.collect_web_data()
            all_data['web_scraper'] = web_data
        
        return all_data
    
    def collect_data(self) -> List[Dict[str, Any]]:
        """收集数据的主方法（向后兼容）"""
        all_data = self.collect_all_data()
        
        # 合并所有数据源的数据
        combined_data = []
        for source_type, data_list in all_data.items():
            combined_data.extend(data_list)
        
        return combined_data
    
    def collect_wechat_rss_data(self) -> List[Dict[str, Any]]:
        """专门收集微信RSS数据"""
        return self.wechat_rss_collector.collect_data()
    
    def collect_general_rss_data(self) -> List[Dict[str, Any]]:
        """专门收集通用RSS数据"""
        return self.general_rss_collector.collect_data()
    
    def save_data_by_source(self, all_data: Dict[str, List[Dict[str, Any]]], 
                           base_filename: str = None) -> Dict[str, str]:
        """按数据源分别保存数据"""
        if not base_filename:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            base_filename = f"collected_data_{timestamp}"
        
        saved_files = {}
        
        for source_type, data_list in all_data.items():
            if data_list:
                filename = f"{base_filename}_{source_type}.csv"
                if source_type == 'wechat_rss':
                    filepath = self.wechat_rss_collector.save_to_csv(data_list, filename)
                elif source_type == 'general_rss':
                    filepath = self.general_rss_collector.save_to_csv(data_list, filename)
                else:
                    filepath = self.save_data(data_list, filename)
                saved_files[source_type] = filepath
        
        return saved_files
    
    def validate_data(self, data: Dict[str, Any]) -> bool:
        """验证数据格式"""
        required_fields = ['title', 'date', 'content', 'link']
        return all(field in data for field in required_fields)
    
    def save_data(self, data: List[Dict[str, Any]], filename: str):
        """保存数据到文件"""
        data_dir = self.config.get('paths', {}).get('data_dir', './data')
        filepath = os.path.join(data_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"数据已保存到: {filepath}")
        return filepath
