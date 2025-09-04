#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
通用RSS数据处理器
处理general_rss_collector.py收集的数据
"""

import os
import csv
import pandas as pd
import logging
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional
import re


class GeneralRSSProcessor:
    """通用RSS数据处理器"""
    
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
        self.source_filename = 'general_rss_collector.csv'
        self.processed_filename = 'processed_general_rss_data.csv'
        
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger('GeneralRSSProcessor')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # 创建日志目录
            log_dir = os.path.join(os.path.dirname(self.data_dir), 'log')
            os.makedirs(log_dir, exist_ok=True)
            
            # 文件处理器
            file_handler = logging.FileHandler(
                os.path.join(log_dir, 'general_rss_processor.log'),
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
            encodings = ['utf-8', 'utf-8-sig', 'gbk', 'gb2312']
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
        """根据日期过滤数据，只保留昨天一整天的数据
        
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
        
        # 处理日期字段
        filtered_rows = []
        
        for index, row in df.iterrows():
            try:
                # 尝试解析日期字段
                date_str = str(row.get('date', ''))
                
                if not date_str or date_str.lower() in ['nan', 'none', '']:
                    # 如果没有日期信息，使用collected_at字段
                    collected_at = str(row.get('collected_at', ''))
                    if collected_at and collected_at.lower() not in ['nan', 'none', '']:
                        # 解析ISO格式的时间戳
                        parsed_date = datetime.fromisoformat(collected_at.replace('Z', '+00:00')).date()
                    else:
                        # 如果都没有，跳过这条记录
                        continue
                else:
                    # 尝试解析日期字符串
                    parsed_date = self._parse_date_string(date_str)
                    if parsed_date is None:
                        continue
                
                # 检查是否是目标日期
                if parsed_date == target_datetime:
                    filtered_rows.append(row)
                    
            except Exception as e:
                self.logger.warning(f"解析日期失败，跳过记录: {e}")
                continue
        
        if filtered_rows:
            result_df = pd.DataFrame(filtered_rows)
            self.logger.info(f"日期过滤完成，保留 {len(result_df)} 条记录")
            return result_df
        else:
            self.logger.warning(f"没有找到 {target_date} 的数据")
            return pd.DataFrame()
    
    def _parse_date_string(self, date_str: str) -> Optional[datetime]:
        """解析日期字符串，支持各种RSS格式
        
        Args:
            date_str: 日期字符串
            
        Returns:
            解析后的日期对象，失败返回None
        """
        if not date_str:
            return None
        
        # 通用RSS日期格式
        date_formats = [
            "%Y-%m-%dT%H:%M:%S.%fZ",          # ISO格式带毫秒
            "%Y-%m-%dT%H:%M:%SZ",             # ISO格式
            "%Y-%m-%dT%H:%M:%S%z",            # ISO格式带时区
            "%Y-%m-%dT%H:%M:%S.%f%z",         # ISO格式带毫秒和时区
            "%Y-%m-%d %H:%M:%S",              # 标准格式
            "%Y-%m-%d",                       # 日期格式
            "%Y/%m/%d",                       # 斜杠分隔
            "%a, %d %b %Y %H:%M:%S %Z",       # RFC 2822格式 (GMT, UTC等)
            "%a, %d %b %Y %H:%M:%S %z",       # RFC 2822格式带数字时区
            "%a, %d %b %Y %H:%M:%S GMT",      # RFC 2822格式明确GMT
            "%a, %d %b %Y %H:%M:%S UTC",      # RFC 2822格式明确UTC
            "%d %b %Y %H:%M:%S %Z",           # 简化RFC格式
            "%d %b %Y %H:%M:%S",              # 简化RFC格式无时区
            "%d %b %Y",                       # 仅日期
            "%b %d, %Y",                      # 美式日期格式
            "%B %d, %Y",                      # 美式日期格式（完整月份名）
            "%Y年%m月%d日",                   # 中文格式
        ]
        
        for fmt in date_formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).date()
            except ValueError:
                continue
        
        # 特殊处理一些常见的时区标识
        # 替换常见时区缩写为数字偏移
        timezone_replacements = {
            ' PST': ' -0800',
            ' PDT': ' -0700',
            ' EST': ' -0500',
            ' EDT': ' -0400',
            ' CST': ' -0600',
            ' CDT': ' -0500',
            ' MST': ' -0700',
            ' MDT': ' -0600',
        }
        
        modified_date_str = date_str
        for tz_name, tz_offset in timezone_replacements.items():
            if tz_name in modified_date_str:
                modified_date_str = modified_date_str.replace(tz_name, tz_offset)
                break
        
        # 如果修改了时区，再次尝试解析
        if modified_date_str != date_str:
            for fmt in date_formats:
                try:
                    return datetime.strptime(modified_date_str.strip(), fmt).date()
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
        """清理文本内容，处理各种RSS源的特殊格式
        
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
        
        # 去除常见的RSS/网站推广文字
        promotion_patterns = [
            r'Read more.*?$',
            r'Continue reading.*?$',
            r'View original.*?$',
            r'Source:.*?$',
            r'Filed under.*?$',
            r'Tags:.*?$',
            r'Categories:.*?$',
            r'Posted in.*?$',
            r'更多内容.*?$',
            r'原文链接.*?$',
            r'来源：.*?$',
            r'标签：.*?$',
            r'分类：.*?$',
        ]
        
        for pattern in promotion_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.MULTILINE)
        
        # 去除常见的版权声明
        copyright_patterns = [
            r'©\s*\d{4}.*?$',
            r'Copyright.*?$',
            r'All rights reserved.*?$',
            r'版权所有.*?$',
            r'保留所有权利.*?$',
        ]
        
        for pattern in copyright_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.MULTILINE)
        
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
            '&hellip;': '...',
            '&mdash;': '—',
            '&ndash;': '–',
        }
        for entity, replacement in html_entities.items():
            text = text.replace(entity, replacement)
        
        # 去除HTML标签残留
        text = re.sub(r'<[^>]*>', '', text)
        
        # 去除多余的标点符号
        text = re.sub(r'\.{3,}', '...', text)
        text = re.sub(r'-{3,}', '—', text)
        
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
        
        # 首先基于link去重（主要标识）
        df_dedup = df.drop_duplicates(subset=['link'], keep='first')
        
        # 进一步基于title去重（避免同样的文章有不同的link）
        df_dedup = df_dedup.drop_duplicates(subset=['title'], keep='first')
        
        removed_count = original_count - len(df_dedup)
        self.logger.info(f"去重完成，移除 {removed_count} 条重复记录，剩余 {len(df_dedup)} 条")
        
        return df_dedup
    
    def filter_by_language(self, df: pd.DataFrame, languages: List[str] = None) -> pd.DataFrame:
        """根据语言过滤内容（可选功能）
        
        Args:
            df: 输入数据
            languages: 要保留的语言列表，如['zh', 'en']
            
        Returns:
            过滤后的数据
        """
        if df.empty or not languages:
            return df
        
        # 简单的语言检测逻辑
        filtered_rows = []
        
        for index, row in df.iterrows():
            title = str(row.get('title', ''))
            content = str(row.get('content', ''))
            text = title + ' ' + content
            
            # 检测中文
            if 'zh' in languages and re.search(r'[\u4e00-\u9fff]', text):
                filtered_rows.append(row)
                continue
            
            # 检测英文（简单判断：包含英文字母且没有大量中文）
            if 'en' in languages:
                chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
                english_chars = len(re.findall(r'[a-zA-Z]', text))
                
                if english_chars > 10 and chinese_chars / max(english_chars, 1) < 0.5:
                    filtered_rows.append(row)
                    continue
        
        if filtered_rows:
            result_df = pd.DataFrame(filtered_rows)
            self.logger.info(f"语言过滤完成，保留 {len(result_df)} 条记录")
            return result_df
        else:
            return df  # 如果过滤后没有数据，返回原数据
    
    def process_data(self, target_date: str = None, filter_languages: List[str] = None) -> pd.DataFrame:
        """处理数据的主函数
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            filter_languages: 要保留的语言列表，如['zh', 'en']
            
        Returns:
            处理后的数据
        """
        self.logger.info("开始处理通用RSS数据...")
        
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
        
        # 5. 语言过滤（可选）
        if filter_languages:
            df = self.filter_by_language(df, filter_languages)
        
        self.logger.info("通用RSS数据处理完成")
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
    
    def run(self, target_date: str = None, save: bool = True, filter_languages: List[str] = None) -> pd.DataFrame:
        """运行完整的数据处理流程
        
        Args:
            target_date: 目标日期 (YYYYMMDD)，默认为昨天
            save: 是否保存处理后的数据
            filter_languages: 要保留的语言列表，如['zh', 'en']
            
        Returns:
            处理后的数据
        """
        processed_df = self.process_data(target_date, filter_languages)
        
        if save and not processed_df.empty:
            self.save_processed_data(processed_df, target_date)
        
        return processed_df


def main():
    """主函数 - 用于测试"""
    processor = GeneralRSSProcessor()
    
    # 处理昨天的数据，同时过滤中英文内容
    result = processor.run(filter_languages=['zh', 'en'])
    
    if not result.empty:
        print(f"成功处理 {len(result)} 条通用RSS数据")
        print("\n前5条数据预览:")
        print(result.head())
    else:
        print("没有处理到任何数据")


if __name__ == "__main__":
    main()
