#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Web Scraper测试脚本
用于测试和调试web scraper的配置
"""

import requests
from bs4 import BeautifulSoup
import json
from urllib.parse import urljoin

def test_site_config(site_config):
    """测试单个网站配置"""
    print(f"\n=== 测试 {site_config['name']} ===")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    base_url = site_config['base_url']
    pages = site_config.get('pages', [])
    selectors = site_config.get('selectors', {})
    
    for page in pages:
        page_url = page.get('url', '')
        if not page_url.startswith('http'):
            page_url = urljoin(base_url, page_url)
        
        print(f"测试页面: {page_url}")
        
        try:
            response = requests.get(page_url, headers=headers, timeout=15)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # 测试文章项选择器
            article_selector = selectors.get('article_item', '.article-item')
            article_items = soup.select(article_selector)
            print(f"使用选择器 '{article_selector}' 找到 {len(article_items)} 个文章项")
            
            if article_items:
                # 测试第一个文章项
                first_item = article_items[0]
                print(f"第一个文章项HTML: {str(first_item)[:200]}...")
                
                # 测试标题选择器
                title_selector = selectors.get('title', 'h2 a, h3 a')
                title_elem = first_item.select_one(title_selector)
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    print(f"标题: {title[:80]}...")
                else:
                    print(f"未找到标题 (选择器: {title_selector})")
                    # 尝试查找所有可能的标题元素
                    all_titles = first_item.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
                    if all_titles:
                        print(f"找到的标题元素: {[t.name + ': ' + t.get_text(strip=True)[:30] for t in all_titles[:3]]}")
                
                # 测试链接选择器
                link_selector = selectors.get('link', 'a')
                link_elem = first_item.select_one(link_selector)
                if link_elem and link_elem.get('href'):
                    link = urljoin(page_url, link_elem.get('href'))
                    print(f"链接: {link}")
                else:
                    print(f"未找到链接 (选择器: {link_selector})")
                    # 查找所有链接
                    all_links = first_item.find_all('a', href=True)
                    if all_links:
                        print(f"找到的链接: {[a.get('href') for a in all_links[:2]]}")
                
                # 测试摘要选择器
                summary_selector = selectors.get('summary', '.summary')
                summary_elem = first_item.select_one(summary_selector)
                if summary_elem:
                    summary = summary_elem.get_text(strip=True)
                    print(f"摘要: {summary[:80]}...")
                else:
                    print(f"未找到摘要 (选择器: {summary_selector})")
                
                print("-" * 50)
            
        except Exception as e:
            print(f"测试失败: {e}")

def main():
    """主测试函数"""
    # 加载配置
    with open('config.json', 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    target_sites = config.get('data_collection', {}).get('web_scraper', {}).get('target_sites', [])
    
    # 只测试启用的网站
    enabled_sites = [site for site in target_sites if site.get('enabled', True)]
    
    print(f"将测试 {len(enabled_sites)} 个启用的网站")
    
    for site_config in enabled_sites:
        test_site_config(site_config)

if __name__ == "__main__":
    main()
