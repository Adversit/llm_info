"""
数据处理模块
负责清洗和预处理收集到的数据
"""

import os
import json
import logging
from typing import Dict, List, Any

class DataProcessor:
    """数据处理器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
    def process_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """处理数据的主方法"""
        processed_data = []
        
        for item in data:
            if self.validate_item(item):
                cleaned_item = self.clean_item(item)
                processed_data.append(cleaned_item)
        
        return processed_data
    
    def validate_item(self, item: Dict[str, Any]) -> bool:
        """验证单个数据项"""
        return isinstance(item, dict) and len(item) > 0
    
    def clean_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """清洗单个数据项"""
        # 移除空值
        cleaned = {k: v for k, v in item.items() if v is not None and v != ""}
        return cleaned
    
    def save_processed_data(self, data: List[Dict[str, Any]], filename: str):
        """保存处理后的数据"""
        data_dir = self.config.get('paths', {}).get('data_dir', './data')
        filepath = os.path.join(data_dir, f"processed_{filename}")
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        self.logger.info(f"处理后的数据已保存到: {filepath}")
