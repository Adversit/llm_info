#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网站爬虫数据处理器
处理web_scraper_collector.py收集的数据
"""

import os
import csv
import pandas as pd
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional
import re


class WebScraperProcessor:
    """网站爬虫数据处理器"""
    
    def __init__(self, data_dir: str = None):
        """初始化处理器
        
        Args:
            data_dir: 数据目录路径，默认为项目根目录下的data文件夹
        """
        if data_dir is None:
            # 获取项目根目录
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.join(current_dir, '..', '..')
            data_dir = os.path.join(project_root, 'data')
        
        self.data_dir = data_dir
        self.logger = self._setup_logger()
        
        # 文件名配置
        self.source_filename = 'web_scraper_data.csv'
        self.processed_filename = 'processed_web_scraper_data.csv'
        
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger('WebScraperProcessor')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # 创建日志目录
            log_dir = os.path.join(os.path.dirname(self.data_dir), 'log')
            os.makedirs(log_dir, exist_ok=True)
            
            # 文件处理器
            file_handler = logging.FileHandler(
                os.path.join(log_dir, 'web_scraper_processor.log'),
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
    
    def get_source_file_path(self, target_date: str = None) -> str:
        """获取源文件路径
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            源文件的完整路径
        """
        if target_date is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            target_date = yesterday.strftime("%Y%m%d")
        
        file_path = os.path.join(self.data_dir, target_date, self.source_filename)
        return file_path
    
    def get_processed_file_path(self, target_date: str = None) -> str:
        """获取处理后文件路径
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            处理后文件的完整路径
        """
        if target_date is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            target_date = yesterday.strftime("%Y%m%d")
        
        file_path = os.path.join(self.data_dir, target_date, self.processed_filename)
        return file_path
    
    def load_data(self, target_date: str = None) -> pd.DataFrame:
        """加载原始数据
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            原始数据DataFrame
        """
        file_path = self.get_source_file_path(target_date)
        
        if not os.path.exists(file_path):
            self.logger.error(f"源文件不存在: {file_path}")
            return pd.DataFrame()
        
        try:
            # 尝试不同的编码
            encodings = ['utf-8-sig', 'utf-8', 'gbk', 'gb2312']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=encoding)
                    self.logger.info(f"成功读取文件 {file_path}，使用编码: {encoding}")
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise ValueError("无法使用任何编码读取文件")
            
            self.logger.info(f"加载数据成功，共 {len(df)} 条记录")
            return df
            
        except Exception as e:
            self.logger.error(f"加载数据失败: {e}")
            return pd.DataFrame()
    
    def filter_by_date(self, df: pd.DataFrame, target_date: str = None) -> pd.DataFrame:
        """根据日期过滤数据，对于Web Scraper数据使用收集时间范围判断
        
        Web Scraper的数据通常是实时的，date字段可能是相对时间（如"1小时前"）
        因此使用collected_at字段，判断数据是否在目标日期00:00到程序运行时刻之间收集
        
        Args:
            df: 输入数据
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            过滤后的数据
        """
        if df.empty:
            return df
        
        if target_date is None:
            yesterday = datetime.now().date() - timedelta(days=1)
            target_date = yesterday.strftime("%Y%m%d")
        
        # 转换目标日期
        target_datetime = datetime.strptime(target_date, "%Y%m%d").date()
        
        # 计算目标日期的时间范围（北京时间，都使用无时区的datetime）
        # 从目标日期00:00开始，到当前时间结束
        target_start = datetime.combine(target_datetime, datetime.min.time())  # 目标日期00:00
        current_time = datetime.now()  # 当前时间
        
        self.logger.info(f"Web Scraper数据过滤范围：{target_start} 到 {current_time}（北京时间）")
        
        # 处理日期字段 - 基于收集时间判断
        filtered_rows = []
        
        for index, row in df.iterrows():
            try:
                # 优先使用 collected_at 字段（数据收集时间）
                collected_at = str(row.get('collected_at', ''))
                if collected_at and collected_at.lower() not in ['nan', 'none', '']:
                    # 解析ISO格式的时间戳，转换为北京时间
                    parsed_datetime_utc = datetime.fromisoformat(collected_at.replace('Z', '+00:00'))
                    # 转换为北京时间 (UTC+8)，并移除时区信息以便比较
                    beijing_datetime = (parsed_datetime_utc + timedelta(hours=8)).replace(tzinfo=None)
                    
                    # 检查是否在目标时间范围内
                    if target_start <= beijing_datetime <= current_time:
                        filtered_rows.append(row)
                        continue
                
                # 如果没有collected_at，尝试解析date字段
                date_str = str(row.get('date', ''))
                if date_str and date_str.lower() not in ['nan', 'none', '']:
                    parsed_date = self._parse_date_string(date_str)
                    if parsed_date and parsed_date == target_datetime:
                        filtered_rows.append(row)
                        
            except Exception as e:
                self.logger.warning(f"解析日期失败，跳过记录: {e}")
                continue
        
        if filtered_rows:
            result_df = pd.DataFrame(filtered_rows)
            self.logger.info(f"Web Scraper日期过滤完成，保留 {len(result_df)} 条记录")
            return result_df
        else:
            self.logger.warning(f"没有找到 {target_date} 时间范围内的Web Scraper数据")
            return pd.DataFrame()
    
    def _parse_date_string(self, date_str: str) -> Optional[datetime]:
        """解析日期字符串
        
        Args:
            date_str: 日期字符串
            
        Returns:
            解析后的日期对象，失败返回None
        """
        if not date_str:
            return None
        
        # 常见的日期格式
        date_formats = [
            "%Y-%m-%d",
            "%Y/%m/%d", 
            "%Y年%m月%d日",
            "%m/%d/%Y",
            "%d/%m/%Y",
            "%Y-%m-%d %H:%M:%S",
            "%Y/%m/%d %H:%M:%S",
        ]
        
        for fmt in date_formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).date()
            except ValueError:
                continue
        
        # 尝试提取年月日数字
        date_match = re.search(r'(\d{4})[^\d](\d{1,2})[^\d](\d{1,2})', date_str)
        if date_match:
            try:
                year, month, day = map(int, date_match.groups())
                return datetime(year, month, day).date()
            except ValueError:
                pass
        
        return None
    
    def clean_text(self, text: str) -> str:
        """清理文本内容
        
        Args:
            text: 原始文本
            
        Returns:
            清理后的文本
        """
        if not text or pd.isna(text):
            return ""
        
        text = str(text)
        
        # 去除段前段后多余的空格
        text = text.strip()
        
        # 去除段内多余的换行符，保留段落间的换行
        text = re.sub(r'\n+', '\n', text)
        text = re.sub(r'\r+', '', text)
        
        # 去除多余的空格（保留单个空格）
        text = re.sub(r'[ \t]+', ' ', text)
        
        # 去除特殊的Unicode空白字符
        text = re.sub(r'[\u200b-\u200d\ufeff]', '', text)
        
        # 去除HTML实体
        html_entities = {
            '&nbsp;': ' ',
            '&lt;': '<',
            '&gt;': '>',
            '&amp;': '&',
            '&quot;': '"',
            '&#39;': "'",
        }
        for entity, replacement in html_entities.items():
            text = text.replace(entity, replacement)
        
        return text.strip()
    
    def extract_required_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """提取需要的字段：title, link, content, date
        
        Args:
            df: 输入数据
            
        Returns:
            只包含必需字段的数据
        """
        if df.empty:
            return df
        
        # 定义必需字段
        required_fields = ['title', 'link', 'content', 'date']
        
        # 创建新的DataFrame
        processed_data = []
        
        for index, row in df.iterrows():
            processed_row = {}
            
            # 提取并清理title
            title = self.clean_text(row.get('title', ''))
            processed_row['title'] = title
            
            # 提取link
            link = str(row.get('link', '')).strip()
            processed_row['link'] = link
            
            # 提取并清理content
            content = self.clean_text(row.get('content', ''))
            processed_row['content'] = content
            
            # 提取date
            date_value = row.get('date', '')
            if not date_value or str(date_value).lower() in ['nan', 'none', '']:
                # 如果没有date，尝试从collected_at提取
                collected_at = row.get('collected_at', '')
                if collected_at:
                    try:
                        parsed_dt = datetime.fromisoformat(str(collected_at).replace('Z', '+00:00'))
                        date_value = parsed_dt.strftime('%Y-%m-%d')
                    except:
                        date_value = ''
            processed_row['date'] = str(date_value).strip()
            
            # 只保留有标题和链接的记录
            if title and link:
                processed_data.append(processed_row)
        
        result_df = pd.DataFrame(processed_data)
        self.logger.info(f"字段提取完成，保留 {len(result_df)} 条有效记录")
        
        return result_df
    
    def remove_duplicates(self, df: pd.DataFrame) -> pd.DataFrame:
        """去除重复数据
        
        Args:
            df: 输入数据
            
        Returns:
            去重后的数据
        """
        if df.empty:
            return df
        
        original_count = len(df)
        
        # 基于link去重（主要标识）
        df_dedup = df.drop_duplicates(subset=['link'], keep='first')
        
        # 如果link为空，基于title去重
        empty_link_mask = df_dedup['link'].str.strip() == ''
        if empty_link_mask.any():
            # 对于没有link的记录，基于title去重
            no_link_df = df_dedup[empty_link_mask].drop_duplicates(subset=['title'], keep='first')
            has_link_df = df_dedup[~empty_link_mask]
            df_dedup = pd.concat([has_link_df, no_link_df], ignore_index=True)
        
        removed_count = original_count - len(df_dedup)
        self.logger.info(f"去重完成，移除 {removed_count} 条重复记录，剩余 {len(df_dedup)} 条")
        
        return df_dedup
    
    def process_data(self, target_date: str = None) -> pd.DataFrame:
        """处理数据的主函数
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            处理后的数据
        """
        self.logger.info("开始处理网站爬虫数据...")
        
        # 1. 加载数据
        df = self.load_data(target_date)
        if df.empty:
            self.logger.warning("没有数据需要处理")
            return df
        
        # 2. 根据日期过滤
        df = self.filter_by_date(df, target_date)
        if df.empty:
            self.logger.warning("日期过滤后没有数据")
            return df
        
        # 3. 提取必需字段并清理
        df = self.extract_required_fields(df)
        if df.empty:
            self.logger.warning("字段提取后没有有效数据")
            return df
        
        # 4. 去除重复
        df = self.remove_duplicates(df)
        
        self.logger.info("网站爬虫数据处理完成")
        return df
    
    def save_processed_data(self, df: pd.DataFrame, target_date: str = None) -> str:
        """保存处理后的数据
        
        Args:
            df: 处理后的数据
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            
        Returns:
            保存文件的路径
        """
        if df.empty:
            self.logger.warning("没有数据需要保存")
            return ""
        
        file_path = self.get_processed_file_path(target_date)
        
        # 确保目录存在
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        try:
            df.to_csv(file_path, index=False, encoding='utf-8-sig')
            self.logger.info(f"处理后的数据已保存到: {file_path}")
            return file_path
        except Exception as e:
            self.logger.error(f"保存数据失败: {e}")
            return ""
    
    def run(self, target_date: str = None, save: bool = True) -> pd.DataFrame:
        """运行完整的数据处理流程
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            save: 是否保存处理后的数据
            
        Returns:
            处理后的数据
        """
        processed_df = self.process_data(target_date)
        
        if save and not processed_df.empty:
            self.save_processed_data(processed_df, target_date)
        
        return processed_df


def main():
    """主函数 - 用于测试"""
    processor = WebScraperProcessor()
    
    # 处理昨天的数据
    result = processor.run()
    
    if not result.empty:
        print(f"成功处理 {len(result)} 条网站爬虫数据")
        print("\n前5条数据预览:")
        print(result.head())
    else:
        print("没有处理到任何数据")


if __name__ == "__main__":
    main()
