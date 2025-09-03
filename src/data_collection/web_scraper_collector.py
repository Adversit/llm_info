#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
网站爬虫收集器
用于爬取大模型相关热点信息的网站内容
"""

import requests
from bs4 import BeautifulSoup
import json
import os
import csv
import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Any, Optional
from urllib.parse import urljoin, urlparse
import random
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class WebScraperCollector:
    """网站爬虫收集器"""
    
    def __init__(self, config_path: str = 'config.json'):
        """初始化爬虫收集器"""
        self.config = self._load_config(config_path)
        self.logger = self._setup_logger()
        
        # 爬虫配置
        self.scraper_config = self.config.get('data_collection', {}).get('web_scraper', {})
        self.target_sites = self.scraper_config.get('target_sites', [])
        self.headers = self.scraper_config.get('headers', {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        self.timeout = self.scraper_config.get('timeout', 15)
        self.delay_range = self.scraper_config.get('delay_range', [1, 3])
        self.max_retries = self.scraper_config.get('max_retries', 3)
        
        # 设置会话和重试策略
        self.session = self._setup_session()
        
        # 是否抓取完整文章内容
        self.fetch_full_content = self.scraper_config.get('fetch_full_content', True)
        self.max_content_length = self.scraper_config.get('max_content_length', 2000)
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """加载配置文件"""
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            return {}
    
    def _setup_logger(self) -> logging.Logger:
        """设置日志记录器"""
        logger = logging.getLogger('WebScraperCollector')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # 创建日志目录
            log_dir = 'log'
            os.makedirs(log_dir, exist_ok=True)
            
            # 文件处理器
            file_handler = logging.FileHandler(
                os.path.join(log_dir, 'web_scraper.log'),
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
    
    def _setup_session(self) -> requests.Session:
        """设置请求会话和重试策略"""
        session = requests.Session()
        
        # 重试策略
        retry_strategy = Retry(
            total=self.max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["HEAD", "GET", "OPTIONS"],  # 新版本使用 allowed_methods
            backoff_factor=1
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # 设置默认headers
        session.headers.update(self.headers)
        
        return session
    
    def collect_web_data(self) -> List[Dict[str, Any]]:
        """收集所有配置网站的数据"""
        all_data = []
        
        self.logger.info("开始爬取网站数据...")
        self.logger.info(f"目标网站数量: {len(self.target_sites)}")
        
        for site_config in self.target_sites:
            if not site_config.get('enabled', True):
                self.logger.info(f"跳过已禁用的网站: {site_config.get('name', 'Unknown')}")
                continue
                
            try:
                self.logger.info(f"开始爬取: {site_config.get('name', 'Unknown')}")
                site_data = self._scrape_site(site_config)
                all_data.extend(site_data)
                
                # 随机延迟避免被封
                delay = random.uniform(*self.delay_range)
                self.logger.info(f"延迟 {delay:.1f} 秒...")
                time.sleep(delay)
                
            except Exception as e:
                self.logger.error(f"爬取网站 {site_config.get('name', 'Unknown')} 失败: {e}")
                continue
        
        self.logger.info(f"网站爬取完成，共获得 {len(all_data)} 条数据")
        return all_data
    
    def _scrape_site(self, site_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """爬取单个网站"""
        site_data = []
        site_name = site_config.get('name', 'Unknown')
        base_url = site_config.get('base_url', '')
        
        # 获取页面列表
        pages = site_config.get('pages', [])
        if not pages:
            # 如果没有指定页面，尝试爬取首页
            pages = [{'url': base_url, 'type': 'article_list'}]
        
        for page in pages:
            try:
                page_url = page.get('url', '')
                if not page_url.startswith('http'):
                    page_url = urljoin(base_url, page_url)
                
                self.logger.info(f"爬取页面: {page_url}")
                
                # 根据页面类型选择爬取方法
                page_type = page.get('type', 'article_list')
                if page_type == 'article_list':
                    data = self._scrape_article_list(page_url, site_config)
                elif page_type == 'single_article':
                    data = self._scrape_single_article(page_url, site_config)
                else:
                    self.logger.warning(f"未知页面类型: {page_type}")
                    data = []
                
                site_data.extend(data)
                
            except Exception as e:
                self.logger.error(f"爬取页面 {page.get('url', '')} 失败: {e}")
                continue
        
        return site_data
    
    def _scrape_article_list(self, url: str, site_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """爬取文章列表页面"""
        articles = []
        
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 获取选择器配置
            selectors = site_config.get('selectors', {})
            article_selector = selectors.get('article_item', '.article-item')
            title_selector = selectors.get('title', 'h2 a, h3 a, .title a')
            link_selector = selectors.get('link', 'a')
            summary_selector = selectors.get('summary', '.summary, .excerpt, .description')
            date_selector = selectors.get('date', '.date, .time, .publish-time')
            
            # 查找文章项
            article_items = soup.select(article_selector)
            
            for item in article_items:
                try:
                    # 提取标题
                    title_elem = item.select_one(title_selector)
                    if not title_elem:
                        continue
                    title = title_elem.get_text(strip=True)
                    
                    # 提取链接
                    link_elem = item.select_one(link_selector) or title_elem
                    if link_elem and link_elem.get('href'):
                        link = urljoin(url, link_elem.get('href'))
                    else:
                        continue
                    
                    # 提取摘要
                    summary_elem = item.select_one(summary_selector)
                    summary = summary_elem.get_text(strip=True) if summary_elem else ''
                    
                    # 提取日期
                    date_elem = item.select_one(date_selector)
                    date_str = date_elem.get_text(strip=True) if date_elem else ''
                    
                    # 检查是否包含AI相关关键词
                    if self._is_ai_related(title + ' ' + summary):
                        # 如果开启了完整内容抓取，访问文章详情页
                        if self.fetch_full_content:
                            full_content = self._get_article_full_content(link, site_config)
                            content = full_content if full_content else summary
                        else:
                            content = summary
                        
                        article_data = {
                            'title': title,
                            'content': content,
                            'date': date_str,
                            'link': link,
                            'source': site_config.get('name', 'Unknown'),
                            'source_category': 'Web Scraping',
                            'source_type': 'web_scraper',
                            'collected_at': datetime.now(timezone.utc).isoformat()
                        }
                        articles.append(article_data)
                        
                        # 添加延迟以避免被封
                        time.sleep(random.uniform(0.5, 1.5))
                        
                except Exception as e:
                    self.logger.warning(f"处理文章项失败: {e}")
                    continue
            
            self.logger.info(f"从 {url} 提取到 {len(articles)} 篇相关文章")
            
        except Exception as e:
            self.logger.error(f"爬取文章列表失败 {url}: {e}")
        
        return articles
    
    def _scrape_single_article(self, url: str, site_config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """爬取单篇文章"""
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 获取选择器配置
            selectors = site_config.get('selectors', {})
            title_selector = selectors.get('title', 'h1, .title, .article-title')
            content_selector = selectors.get('content', '.content, .article-content, .post-content')
            date_selector = selectors.get('date', '.date, .time, .publish-time')
            
            # 提取标题
            title_elem = soup.select_one(title_selector)
            if not title_elem:
                return []
            title = title_elem.get_text(strip=True)
            
            # 提取完整内容
            content = self._extract_full_content(soup, content_selector, site_config)
            
            # 提取日期
            date_elem = soup.select_one(date_selector)
            date_str = date_elem.get_text(strip=True) if date_elem else ''
            
            # 检查是否包含AI相关关键词
            if self._is_ai_related(title + ' ' + content):
                article_data = {
                    'title': title,
                    'content': content,
                    'date': date_str,
                    'link': url,
                    'source': site_config.get('name', 'Unknown'),
                    'source_category': 'Web Scraping',
                    'source_type': 'web_scraper',
                    'collected_at': datetime.now(timezone.utc).isoformat()
                }
                return [article_data]
        
        except Exception as e:
            self.logger.error(f"爬取单篇文章失败 {url}: {e}")
        
        return []
    
    def _get_article_full_content(self, article_url: str, site_config: Dict[str, Any]) -> str:
        """获取单篇文章的完整内容"""
        try:
            self.logger.info(f"正在获取完整内容: {article_url}")
            
            response = self.session.get(article_url, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 使用配置的内容选择器
            selectors = site_config.get('selectors', {})
            content_selector = selectors.get('content', '.content, .article-content, .post-content')
            
            content = self._extract_full_content(soup, content_selector, site_config)
            
            if content:
                self.logger.info(f"成功获取完整内容，长度: {len(content)} 字符")
            else:
                self.logger.warning(f"无法获取完整内容: {article_url}")
            
            return content
            
        except Exception as e:
            self.logger.error(f"获取文章完整内容失败 {article_url}: {str(e)}")
            return ""
    
    def _extract_full_content(self, soup, content_selector: str, site_config: Dict[str, Any]) -> str:
        """提取文章的完整内容"""
        content_text = ""
        
        try:
            # 首先尝试使用配置的选择器
            content_elements = soup.select(content_selector)
            
            if content_elements:
                for element in content_elements:
                    # 移除不需要的元素
                    for unwanted in element(["script", "style", "nav", "footer", "aside", 
                                           "header", ".ad", ".advertisement", ".related", 
                                           ".comments", ".social", ".share"]):
                        unwanted.decompose()
                    
                    element_text = element.get_text(separator=' ', strip=True)
                    if element_text and len(element_text) > 50:
                        content_text += element_text + " "
            
            # 如果没有找到内容，尝试通用选择器
            if not content_text.strip():
                fallback_selectors = [
                    'article', '.post-content', '.entry-content', '.article-content',
                    '.detail-content', '.post-body', '.content-wrapper',
                    'main .content', '.text', '.article-text', '[class*="content"]',
                    'p'  # 最后尝试所有段落
                ]
                
                for selector in fallback_selectors:
                    elements = soup.select(selector)
                    if elements:
                        temp_content = ""
                        for element in elements:
                            # 移除不需要的元素
                            for unwanted in element(["script", "style", "nav", "footer", "aside"]):
                                unwanted.decompose()
                            
                            element_text = element.get_text(separator=' ', strip=True)
                            if element_text and len(element_text) > 20:
                                temp_content += element_text + " "
                        
                        if len(temp_content.strip()) > len(content_text.strip()):
                            content_text = temp_content
                            if len(content_text.strip()) > 200:  # 找到足够的内容就停止
                                break
            
            # 针对特定网站的特殊处理
            site_name = site_config.get('name', '').lower()
            if 'csdn' in site_name and not content_text.strip():
                # CSDN特殊处理
                csdn_content = soup.select_one('#content_views, .htmledit_views, .markdown_views')
                if csdn_content:
                    for unwanted in csdn_content(["script", "style", ".hljs-button"]):
                        unwanted.decompose()
                    content_text = csdn_content.get_text(separator=' ', strip=True)
            
            elif 'qbitai' in site_name or '量子位' in site_name:
                # 量子位特殊处理
                qbit_content = soup.select('.article-content p, .content p, [class*="article"] p')
                if qbit_content:
                    content_text = " ".join([p.get_text(strip=True) for p in qbit_content if p.get_text(strip=True)])
            
            elif 'zhidx' in site_name or '智东西' in site_name:
                # 智东西特殊处理
                zhidx_content = soup.select('.post_content p, .entry-content p, article p')
                if zhidx_content:
                    content_text = " ".join([p.get_text(strip=True) for p in zhidx_content if p.get_text(strip=True)])
            
            elif 'techcrunch' in site_name:
                # TechCrunch特殊处理
                tc_content = soup.select('.entry-content p, .article-content p, [class*="post-content"] p')
                if tc_content:
                    content_text = " ".join([p.get_text(strip=True) for p in tc_content if p.get_text(strip=True)])
            
            elif 'theverge' in site_name:
                # The Verge特殊处理
                verge_content = soup.select('.duet--article--article-body-component p, .c-entry-content p')
                if verge_content:
                    content_text = " ".join([p.get_text(strip=True) for p in verge_content if p.get_text(strip=True)])
            
            # 清理和格式化内容
            content_text = content_text.strip()
            content_text = ' '.join(content_text.split())  # 标准化空白字符
            
            # 限制内容长度
            max_length = self.max_content_length
            if len(content_text) > max_length:
                content_text = content_text[:max_length].rsplit(' ', 1)[0] + "..."
            
            self.logger.info(f"提取内容成功，长度: {len(content_text)} 字符")
            return content_text
            
        except Exception as e:
            self.logger.error(f"提取内容时发生错误: {str(e)}")
            return ""
    
    def _is_ai_related(self, text: str) -> bool:
        """检查文本是否与AI热点新闻相关"""
        # AI基础关键词（中英文）
        ai_keywords = [
            # 中文关键词
            'AI', '人工智能', 'ChatGPT', 'GPT', 'LLM', '大模型', '语言模型',
            '生成式AI', 'AGI', '智能助手', '百度AI', '阿里云AI', '腾讯AI', '字节跳动', '华为AI', '科大讯飞',
            # 英文关键词
            'artificial intelligence', 'machine learning', 'deep learning',
            'OpenAI', 'Claude', 'Gemini', 'Google AI', 'Microsoft AI',
            'neural network', 'transformer', 'generative AI', 'AI model',
            'large language model', 'AI assistant', 'AI chatbot'
        ]
        
        # 热点新闻关键词（中英文）
        news_keywords = [
            # 中文
            '发布', '推出', '上线', '宣布', '融资', '投资', '估值', '独角兽',
            '突破', '创新', '首个', '最新', '重磅', '震撼', '颠覆', '革命',
            '合作', '收购', '并购', '战略', '布局', '入局', '竞争', '对决',
            '市场', '行业', '产业', '趋势', '风口', '爆发', '增长',
            # 英文
            'launch', 'announce', 'release', 'unveil', 'funding', 'investment',
            'breakthrough', 'innovation', 'partnership', 'acquisition', 'merger',
            'competition', 'market', 'industry', 'trend', 'growth', 'startup'
        ]
        
        # 排除技术教程关键词（中英文）
        exclude_keywords = [
            # 中文
            '教程', '入门', '学习', '代码', '编程', '实现', '算法详解',
            '深入理解', '原理分析', '源码', '框架', '库', '安装', '配置',
            'Python', 'Java', 'C++', 'JavaScript', '数据结构',
            '调试', '错误', '解决方案', '踩坑', '经验分享',
            # 英文
            'tutorial', 'guide', 'how to', 'implementation', 'code',
            'programming', 'development', 'installation', 'configuration',
            'debugging', 'troubleshooting', 'step by step'
        ]
        
        text_lower = text.lower()
        
        # 如果包含排除关键词，则不认为是热点新闻
        if any(keyword.lower() in text_lower for keyword in exclude_keywords):
            return False
        
        # 必须包含AI关键词
        has_ai = any(keyword.lower() in text_lower for keyword in ai_keywords)
        
        # 如果包含AI关键词，再检查是否有新闻热点特征
        if has_ai:
            # 如果包含新闻关键词，优先级更高
            has_news = any(keyword.lower() in text_lower for keyword in news_keywords)
            if has_news:
                return True
            
            # 或者标题较短且不像技术教程（通常新闻标题更简洁）
            if len(text) < 120 and '：' not in text and '——' not in text and 'how to' not in text_lower:
                return True
        
        return False
    
    def save_to_csv(self, data: List[Dict[str, Any]], filename: Optional[str] = None) -> str:
        """保存数据到CSV文件"""
        if not data:
            self.logger.warning("没有数据需要保存")
            return ""
        
        # 创建昨天日期的目录
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y%m%d')
        data_dir = f'data/{yesterday}'
        os.makedirs(data_dir, exist_ok=True)
        
        # 生成文件名
        if filename is None:
            filename = 'web_scraper_data.csv'
        
        filepath = os.path.join(data_dir, filename)
        
        # 写入CSV文件
        try:
            fieldnames = [
                'title', 'content', 'date', 'link', 'source',
                'source_category', 'source_type', 'collected_at'
            ]
            
            with open(filepath, 'w', newline='', encoding='utf-8-sig') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(data)
            
            self.logger.info(f"数据已保存到: {filepath}")
            return filepath
            
        except Exception as e:
            self.logger.error(f"保存CSV文件失败: {e}")
            return ""


def main():
    """主函数 - 用于测试"""
    collector = WebScraperCollector()
    
    # 收集数据
    data = collector.collect_web_data()
    
    # 保存数据
    if data:
        collector.save_to_csv(data)
        print(f"成功收集并保存了 {len(data)} 条网站数据")
    else:
        print("没有收集到任何数据")


if __name__ == "__main__":
    main()
