"""
通用RSS收集器
搜索和收集非微信公众号的RSS源信息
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


class GeneralRSSCollector:
    """通用RSS收集器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.data_config = config.get('data_collection', {})
        self.general_rss_config = self.data_config.get('general_rss', {})
        self.logger = logging.getLogger(__name__)
        
        # 加载RSS源配置
        self.rss_sources = self._load_rss_sources()
        
        # 设置请求参数
        self.timeout = self.data_config.get('timeout', 30)
        self.retry_attempts = self.data_config.get('retry_attempts', 3)
        self.max_items = self.general_rss_config.get('max_items_per_source', 50)
        
    def _load_rss_sources(self) -> Dict[str, Any]:
        """加载RSS源配置"""
        rss_file = self.general_rss_config.get('rss_sources_file', './config/general_rss_sources.json')
        
        try:
            with open(rss_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                # 直接返回配置文件内容，因为新的配置文件格式已经是正确的结构
                return config
        except FileNotFoundError:
            self.logger.error(f"RSS源配置文件未找到: {rss_file}")
            return self._get_default_sources()
        except json.JSONDecodeError as e:
            self.logger.error(f"RSS源配置文件格式错误: {e}")
            return self._get_default_sources()
    
    def _get_default_sources(self) -> Dict[str, Any]:
        """获取默认RSS源"""
        return {
            "general_rss_sources": [
                {
                    "name": "OpenAI Blog",
                    "description": "OpenAI官方博客，ChatGPT和GPT系列模型最新动态",
                    "rss_url": "https://openai.com/blog/rss.xml",
                    "enabled": True,
                    "category": "AI公司动态",
                    "update_frequency": "weekly"
                },
                {
                    "name": "Google AI Blog",
                    "description": "Google AI官方博客，Gemini、Bard等模型更新",
                    "rss_url": "https://ai.googleblog.com/feeds/posts/default",
                    "enabled": True,
                    "category": "AI公司动态",
                    "update_frequency": "weekly"
                }
            ],
            "tech_news_sources": [
                {
                    "name": "TechCrunch AI",
                    "description": "TechCrunch AI相关新闻",
                    "rss_url": "https://techcrunch.com/category/artificial-intelligence/feed/",
                    "enabled": True,
                    "category": "科技新闻",
                    "update_frequency": "daily"
                },
                {
                    "name": "The Verge AI",
                    "description": "The Verge AI科技新闻",
                    "rss_url": "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
                    "enabled": True,
                    "category": "科技新闻",
                    "update_frequency": "daily"
                }
            ],
            "chinese_ai_sources": [
                {
                    "name": "百度AI",
                    "description": "百度AI开放平台动态",
                    "rss_url": "https://ai.baidu.com/forum/feed",
                    "enabled": False,
                    "category": "国内AI",
                    "update_frequency": "weekly",
                    "note": "需要验证RSS URL有效性"
                }
            ],
            "industry_analysis": [
                {
                    "name": "AI Business",
                    "description": "AI商业应用和行业分析",
                    "rss_url": "https://aibusiness.com/rss.xml",
                    "enabled": True,
                    "category": "行业分析",
                    "update_frequency": "weekly"
                }
            ],
            "configuration": {
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
                "request_timeout": 30,
                "retry_attempts": 3,
                "encoding": "utf-8",
                "rate_limit_delay": 2,
                "max_concurrent_requests": 5
            }
        }
    
    def collect_data(self) -> List[Dict[str, Any]]:
        """收集所有非微信RSS数据"""
        all_articles = []
        
        if not self.general_rss_config.get('enabled', True):
            self.logger.info("通用RSS收集功能已禁用")
            return all_articles
        
        # 收集各类RSS源
        source_types = [
            'general_rss_sources', 
            'tech_news_sources',
            'chinese_ai_sources',
            'industry_analysis'
        ]
        
        for source_type in source_types:
            sources = self.rss_sources.get(source_type, [])
            for source in sources:
                if source.get('enabled', True):
                    self.logger.info(f"开始收集{source_type}: {source['name']}")
                    articles = self._fetch_rss_feed(source, source_type)
                    all_articles.extend(articles)
                    # 使用配置文件中的延迟设置
                    delay = self.rss_sources.get('configuration', {}).get('rate_limit_delay', 1)
                    time.sleep(delay)  # 避免请求过于频繁
        
        self.logger.info(f"总共收集到 {len(all_articles)} 篇文章")
        return all_articles
    
    def collect_by_category(self, category: str) -> List[Dict[str, Any]]:
        """按类别收集RSS数据"""
        all_articles = []
        
        for source_type, sources in self.rss_sources.items():
            if source_type == 'configuration':
                continue
                
            for source in sources:
                if (source.get('enabled', True) and 
                    source.get('category', '').lower() == category.lower()):
                    self.logger.info(f"收集{category}类别: {source['name']}")
                    articles = self._fetch_rss_feed(source, source_type)
                    all_articles.extend(articles)
                    # 使用配置文件中的延迟设置
                    delay = self.rss_sources.get('configuration', {}).get('rate_limit_delay', 1)
                    time.sleep(delay)
        
        return all_articles
    
    def _fetch_rss_feed(self, source: Dict[str, Any], source_type: str) -> List[Dict[str, Any]]:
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
                    ),
                    'Accept': 'application/rss+xml, application/xml, text/xml',
                    'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8'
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
                    article = self._parse_rss_entry(entry, source, source_type)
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
                    
            except (KeyboardInterrupt, SystemExit):
                self.logger.info("用户中断程序执行")
                raise
                    
            except Exception as e:
                self.logger.error(f"解析 {source_name} RSS时出错: {e}")
                break
        
        return articles
    
    def _parse_rss_entry(self, entry: Any, source: Dict[str, Any], source_type: str) -> Optional[Dict[str, Any]]:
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
            
            # 获取作者
            author = self._extract_author(entry)
            
            # 获取标签
            tags = self._extract_tags(entry)
            
            article = {
                'title': title,
                'date': published_time,
                'content': content,
                'link': link,
                'source': source['name'],
                'source_category': source.get('category', ''),
                'source_type': source_type,
                'author': author,
                'tags': ', '.join(tags) if tags else '',
                'collected_at': datetime.now(timezone.utc).isoformat()
            }
            
            return article
            
        except Exception as e:
            self.logger.error(f"解析RSS条目时出错: {e}")
            return None
    
    def _parse_publish_time(self, entry: Any) -> str:
        """解析发布时间"""
        # 尝试多个时间字段
        time_fields = ['published_parsed', 'updated_parsed']
        
        for field in time_fields:
            if hasattr(entry, field):
                time_struct = getattr(entry, field)
                if time_struct:
                    try:
                        dt = datetime(*time_struct[:6], tzinfo=timezone.utc)
                        return dt.isoformat()
                    except (ValueError, TypeError):
                        continue
        
        # 尝试解析字符串时间
        time_str_fields = ['published', 'updated']
        for field in time_str_fields:
            if hasattr(entry, field):
                time_str = getattr(entry, field)
                if time_str:
                    parsed_time = self._parse_time_string(time_str)
                    if parsed_time:
                        return parsed_time
        
        # 如果无法解析时间，返回当前时间
        return datetime.now(timezone.utc).isoformat()
    
    def _parse_time_string(self, time_str: str) -> Optional[str]:
        """解析时间字符串"""
        if not time_str:
            return None
        
        # 常见的时间格式
        time_formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%d",
            "%a, %d %b %Y %H:%M:%S %z",
            "%a, %d %b %Y %H:%M:%S GMT",
            "%d %b %Y %H:%M:%S %z",
        ]
        
        for fmt in time_formats:
            try:
                dt = datetime.strptime(time_str.strip(), fmt)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.isoformat()
            except ValueError:
                continue
        
        return None
    
    def _extract_content(self, entry: Any) -> str:
        """提取文章内容"""
        content = ''
        
        # 优先获取完整内容
        if hasattr(entry, 'content') and entry.content:
            if isinstance(entry.content, list):
                content = entry.content[0].value if entry.content else ''
            else:
                content = str(entry.content)
        elif hasattr(entry, 'description'):
            content = entry.description
        elif hasattr(entry, 'summary'):
            content = entry.summary
        
        # 清理HTML标签
        content = re.sub(r'<[^>]+>', '', content)
        # 清理多余的空白字符
        content = re.sub(r'\s+', ' ', content)
        content = content.strip()
        
        return content
    
    def _extract_author(self, entry: Any) -> str:
        """提取作者信息"""
        if hasattr(entry, 'author'):
            return entry.author
        elif hasattr(entry, 'author_detail') and entry.author_detail:
            return entry.author_detail.get('name', '')
        elif hasattr(entry, 'authors') and entry.authors:
            return ', '.join([author.name for author in entry.authors if hasattr(author, 'name')])
        return ''
    
    def _extract_tags(self, entry: Any) -> List[str]:
        """提取标签"""
        tags = []
        if hasattr(entry, 'tags') and entry.tags:
            tags = [tag.term for tag in entry.tags if hasattr(tag, 'term')]
        elif hasattr(entry, 'categories') and entry.categories:
            tags = [cat.term for cat in entry.categories if hasattr(cat, 'term')]
        return tags
    
    def save_to_csv(self, articles: List[Dict[str, Any]], filename: str = None) -> str:
        """保存数据到CSV文件"""
        if not filename:
            filename = "general_rss_collector.csv"
        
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
        
        # 定义CSV字段
        fieldnames = [
            'title', 'date', 'content', 'link', 'source', 
            'source_category', 'source_type', 'author', 'tags', 'collected_at'
        ]
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(articles)
            
            self.logger.info(f"数据已保存到CSV文件: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"保存CSV文件时出错: {e}")
            raise
    
    def get_available_categories(self) -> List[str]:
        """获取可用的分类列表"""
        categories = set()
        for source_type, sources in self.rss_sources.items():
            if source_type == 'configuration':
                continue
            for source in sources:
                if source.get('category'):
                    categories.add(source['category'])
        return sorted(list(categories))
    
    def get_sources_status(self) -> Dict[str, Any]:
        """获取RSS源状态信息"""
        status = {
            'total_sources': 0,
            'enabled_sources': 0,
            'sources_by_type': {},
            'categories': self.get_available_categories()
        }
        
        for source_type, sources in self.rss_sources.items():
            if source_type == 'configuration':
                continue
                
            type_status = {
                'total': len(sources),
                'enabled': len([s for s in sources if s.get('enabled', True)]),
                'sources': [
                    {
                        'name': s['name'],
                        'enabled': s.get('enabled', True),
                        'category': s.get('category', ''),
                        'url': s['rss_url']
                    } for s in sources
                ]
            }
            status['sources_by_type'][source_type] = type_status
            status['total_sources'] += type_status['total']
            status['enabled_sources'] += type_status['enabled']
        
        return status


if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 加载配置
    try:
        config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config.json')
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except FileNotFoundError:
        print("配置文件未找到，使用默认配置")
        config = {
            "data_collection": {
                "general_rss": {
                    "enabled": True,
                    "rss_sources_file": "./config/rss_sources.json",
                    "max_items_per_source": 50
                },
                "timeout": 30,
                "retry_attempts": 3
            },
            "paths": {
                "data_dir": "./data"
            }
        }
    
    # 创建收集器
    collector = GeneralRSSCollector(config)
    
    # 获取源状态
    status = collector.get_sources_status()
    print(f"RSS源状态: 总数 {status['total_sources']}, 启用 {status['enabled_sources']}")
    print(f"可用分类: {', '.join(status['categories'])}")
    
    # 收集数据
    print("\n开始收集通用RSS数据...")
    articles = collector.collect_data()
    
    # 保存数据
    if articles:
        filepath = collector.save_to_csv(articles)
        print(f"成功收集 {len(articles)} 篇文章，数据已保存到: {filepath}")
        
        # 统计各源文章数量
        from collections import Counter
        source_counts = Counter([article['source'] for article in articles])
        print("\n各源文章数量:")
        for source, count in source_counts.items():
            print(f"  {source}: {count} 篇")
    else:
        print("没有收集到数据")
