"""
RSS数据收集器
从rss_sources.json中的RSS源下载信息
"""

import os
import json
import csv
import logging
import requests
import feedparser
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional
import time
import re


class RSSCollector:
    """RSS数据收集器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.data_config = config.get('data_collection', {})
        self.wechat_config = self.data_config.get('wechat_rss', {})
        self.logger = logging.getLogger(__name__)
        
        # 加载RSS源配置
        self.rss_sources = self._load_rss_sources()
        
        # 设置请求参数
        self.timeout = self.data_config.get('timeout', 30)
        self.retry_attempts = self.data_config.get('retry_attempts', 3)
        self.max_items = self.wechat_config.get('max_items_per_source', 50)
        
    def _load_rss_sources(self) -> Dict[str, Any]:
        """加载RSS源配置"""
        rss_file = self.wechat_config.get('rss_sources_file', './config/rss_sources.json')
        
        # 如果是相对路径，需要相对于项目根目录
        if not os.path.isabs(rss_file):
            current_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.join(current_dir, '..', '..')
            rss_file = os.path.join(project_root, rss_file)
        
        try:
            with open(rss_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            self.logger.error(f"RSS源配置文件未找到: {rss_file}")
            return {"wechat_rss_sources": [], "configuration": {}}
        except json.JSONDecodeError as e:
            self.logger.error(f"RSS源配置文件格式错误: {e}")
            return {"wechat_rss_sources": [], "configuration": {}}
    
    def collect_data(self) -> List[Dict[str, Any]]:
        """收集RSS数据"""
        all_articles = []
        
        if not self.wechat_config.get('enabled', True):
            self.logger.info("RSS收集功能已禁用")
            return all_articles
        
        # 收集微信RSS源
        wechat_sources = self.rss_sources.get('wechat_rss_sources', [])
        for source in wechat_sources:
            if source.get('enabled', True):
                articles = self._fetch_rss_feed(source)
                all_articles.extend(articles)
                time.sleep(1)  # 避免请求过于频繁
        
        # 收集其他RSS源
        other_sources = self.rss_sources.get('other_rss_sources', [])
        for source in other_sources:
            if source.get('enabled', True):
                articles = self._fetch_rss_feed(source)
                all_articles.extend(articles)
                time.sleep(1)
        
        self.logger.info(f"总共收集到 {len(all_articles)} 篇文章")
        return all_articles
    
    def _fetch_rss_feed(self, source: Dict[str, Any]) -> List[Dict[str, Any]]:
        """获取单个RSS源的数据"""
        articles = []
        rss_url = source['rss_url']
        source_name = source['name']
        
        for attempt in range(self.retry_attempts):
            try:
                self.logger.info(f"正在获取 {source_name} 的RSS数据 (尝试 {attempt + 1}/{self.retry_attempts})")
                
                # 设置请求头
                headers = {
                    'User-Agent': self.rss_sources.get('configuration', {}).get(
                        'user_agent', 
                        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                    )
                }
                
                # 获取RSS内容
                response = requests.get(rss_url, headers=headers, timeout=self.timeout)
                response.raise_for_status()
                
                # 解析RSS
                feed = feedparser.parse(response.content)
                
                if feed.bozo:
                    self.logger.warning(f"RSS解析警告 {source_name}: {feed.bozo_exception}")
                
                # 处理RSS条目
                for entry in feed.entries[:self.max_items]:
                    article = self._parse_rss_entry(entry, source)
                    if article:
                        articles.append(article)
                
                self.logger.info(f"成功从 {source_name} 获取 {len(articles)} 篇文章")
                break
                
            except requests.RequestException as e:
                self.logger.warning(f"获取 {source_name} RSS失败 (尝试 {attempt + 1}): {e}")
                if attempt == self.retry_attempts - 1:
                    self.logger.error(f"多次尝试后仍无法获取 {source_name} 的RSS数据")
                else:
                    time.sleep(2 ** attempt)  # 指数退避
                    
            except Exception as e:
                self.logger.error(f"解析 {source_name} RSS时出错: {e}")
                break
        
        return articles
    
    def _parse_rss_entry(self, entry: Any, source: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """解析RSS条目"""
        try:
            # 获取标题
            title = getattr(entry, 'title', '').strip()
            if not title:
                return None
            
            # 获取发布时间
            published_time = self._parse_publish_time(entry)
            
            # 获取内容
            content = self._extract_content(entry)
            
            # 获取链接
            link = getattr(entry, 'link', '')
            
            article = {
                'title': title,
                'date': published_time,
                'content': content,
                'link': link,
                'source': source['name'],
                'source_category': source.get('category', ''),
                'collected_at': datetime.now(timezone.utc).isoformat()
            }
            
            return article
            
        except Exception as e:
            self.logger.error(f"解析RSS条目时出错: {e}")
            return None
    
    def _parse_publish_time(self, entry: Any) -> str:
        """解析发布时间 - 优先使用pubDate（发布日期），按发布者当地时间解析"""
        # 按优先级尝试多个时间字段
        # published_parsed 对应 RSS 的 pubDate 字段
        # updated_parsed 对应更新时间
        # created_parsed 对应创建时间
        time_fields = ['published_parsed', 'updated_parsed', 'created_parsed']
        
        for field in time_fields:
            if hasattr(entry, field):
                time_struct = getattr(entry, field)
                if time_struct:
                    try:
                        dt = datetime(*time_struct[:6], tzinfo=timezone.utc)
                        return dt.isoformat()
                    except (ValueError, TypeError):
                        continue
        
        # 尝试原始字符串字段
        string_time_fields = ['published', 'updated', 'created']
        for field in string_time_fields:
            if hasattr(entry, field):
                time_str = getattr(entry, field)
                if time_str:
                    try:
                        # 解析RSS日期格式，但不进行时区转换
                        # 假设RSS中的时间是发布者当地时间（通常是北京时间）
                        import email.utils
                        time_tuple = email.utils.parsedate(time_str.strip())
                        if time_tuple:
                            # 直接使用解析的时间，不假设任何时区
                            dt = datetime(*time_tuple[:6])
                            # 为了保持一致性，将其标记为UTC，但实际上这是当地时间
                            dt_with_tz = dt.replace(tzinfo=timezone.utc)
                            return dt_with_tz.isoformat()
                    except (ValueError, TypeError) as e:
                        self.logger.debug(f"解析时间字段 {field} 失败: {e}")
                        continue
        
        # 如果无法解析时间，返回当前时间
        self.logger.warning(f"无法解析条目发布时间，使用当前时间: {entry.title if hasattr(entry, 'title') else 'Unknown'}")
        return datetime.now(timezone.utc).isoformat()
    
    def _extract_content(self, entry: Any) -> str:
        """提取文章内容"""
        content = ''
        
        # 优先获取完整内容
        if hasattr(entry, 'content') and entry.content:
            content = entry.content[0].value if isinstance(entry.content, list) else entry.content
        elif hasattr(entry, 'description'):
            content = entry.description
        elif hasattr(entry, 'summary'):
            content = entry.summary
        
        # 清理HTML标签
        content = re.sub(r'<[^>]+>', '', content)
        content = content.strip()
        
        return content
    
    def _clean_csv_content(self, text: str) -> str:
        """清理CSV内容，确保不会破坏CSV格式"""
        if not text:
            return ""
        
        text = str(text)
        
        # 移除或替换可能破坏CSV格式的字符
        # 1. 替换换行符为空格
        text = text.replace('\n', ' ').replace('\r', ' ')
        
        # 2. 替换制表符为空格
        text = text.replace('\t', ' ')
        
        # 3. 处理多个连续空格
        text = re.sub(r'\s+', ' ', text)
        
        # 4. 移除首尾空格
        text = text.strip()
        
        # 5. 处理引号（双引号在CSV中有特殊意义）
        text = text.replace('"', "'")
        
        # 6. 限制长度以避免过长的字段
        if len(text) > 5000:  # 限制单个字段最大长度
            text = text[:5000] + "..."
        
        return text

    def save_to_csv(self, articles: List[Dict[str, Any]], filename: str = None) -> str:
        """保存数据到CSV文件，确保每个新闻条目占一行"""
        if not filename:
            filename = "wechat_rss_collector.csv"
        
        # 获取昨天的日期
        yesterday = datetime.now().date() - timedelta(days=1)
        yesterday_str = yesterday.strftime("%Y%m%d")
        
        data_dir = self.config.get('paths', {}).get('data_dir', './data')
        # 在data目录下创建昨天日期的子目录
        daily_data_dir = os.path.join(data_dir, yesterday_str)
        os.makedirs(daily_data_dir, exist_ok=True)
        filepath = os.path.join(daily_data_dir, filename)
        
        if not articles:
            self.logger.warning("没有数据可保存")
            return filepath
        
        # 清理文章数据，确保CSV格式正确
        cleaned_articles = []
        for article in articles:
            cleaned_article = {}
            for key, value in article.items():
                cleaned_article[key] = self._clean_csv_content(value)
            cleaned_articles.append(cleaned_article)
        
        # 定义CSV字段
        fieldnames = ['title', 'date', 'content', 'link', 'source', 'source_category', 'collected_at']
        
        try:
            # 使用更严格的CSV写入参数
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(
                    csvfile, 
                    fieldnames=fieldnames,
                    quoting=csv.QUOTE_ALL,  # 对所有字段加引号
                    escapechar='\\'  # 设置转义字符
                )
                writer.writeheader()
                writer.writerows(cleaned_articles)
            
            self.logger.info(f"数据已保存到CSV文件: {filepath}，共 {len(cleaned_articles)} 条记录")
            
            # 验证保存的文件
            self._verify_csv_file(filepath, len(cleaned_articles))
            
            return filepath
            
        except Exception as e:
            self.logger.error(f"保存CSV文件时出错: {e}")
            raise

    def _verify_csv_file(self, filepath: str, expected_rows: int) -> None:
        """验证CSV文件格式是否正确"""
        try:
            import pandas as pd
            df = pd.read_csv(filepath)
            actual_rows = len(df)
            
            if actual_rows == expected_rows:
                self.logger.info(f"CSV文件验证成功：期望 {expected_rows} 行，实际 {actual_rows} 行")
            else:
                self.logger.warning(f"CSV文件可能有格式问题：期望 {expected_rows} 行，实际 {actual_rows} 行")
                
        except Exception as e:
            self.logger.error(f"验证CSV文件时出错: {e}")


if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 加载配置
    try:
        # 获取项目根目录路径
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.join(current_dir, '..', '..')
        config_path = os.path.join(project_root, 'config.json')
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except FileNotFoundError:
        print(f"配置文件未找到，请确保config.json存在于项目根目录")
        print(f"尝试查找路径: {config_path}")
        exit(1)
    
    # 创建收集器
    collector = RSSCollector(config)
    
    # 收集数据
    articles = collector.collect_data()
    
    # 保存数据
    if articles:
        filepath = collector.save_to_csv(articles)
        print(f"成功收集 {len(articles)} 篇文章，数据已保存到: {filepath}")
    else:
        print("没有收集到数据")
