#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
邮件发送器
用于发送AI报告HTML文件到指定邮箱
"""

import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from typing import List, Optional
import logging
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

logger = logging.getLogger(__name__)

class EmailSender:
    """邮件发送器类"""
    
    def __init__(self):
        """初始化邮件发送器"""
        self.smtp_host = os.getenv('SMTP_HOST', 'smtp.163.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '25'))
        self.smtp_user = os.getenv('SMTP_USER')
        self.smtp_password = os.getenv('SMTP_PASSWORD')
        self.email_from = os.getenv('EMAIL_FROM')
        self.email_to = os.getenv('EMAIL_TO', '').split(',')
        
        # 验证必要的配置
        self._validate_config()
    
    def _validate_config(self):
        """验证邮件配置"""
        required_configs = {
            'SMTP_USER': self.smtp_user,
            'SMTP_PASSWORD': self.smtp_password,
            'EMAIL_FROM': self.email_from,
            'EMAIL_TO': self.email_to
        }
        
        missing_configs = []
        for config_name, config_value in required_configs.items():
            if not config_value or (isinstance(config_value, list) and not config_value[0]):
                missing_configs.append(config_name)
        
        if missing_configs:
            raise ValueError(f"缺少必要的邮件配置: {', '.join(missing_configs)}")
        
        # 清理邮箱地址列表
        self.email_to = [email.strip() for email in self.email_to if email.strip()]
        
        logger.info(f"邮件配置已加载: SMTP={self.smtp_host}:{self.smtp_port}, 发件人={self.email_from}")
        logger.info(f"收件人: {', '.join(self.email_to)}")
    
    def send_html_report(self, html_file_path: str, target_date: str = None) -> bool:
        """
        发送HTML报告邮件
        
        Args:
            html_file_path: HTML文件路径
            target_date: 目标日期 (YYYYMMDD)，用于邮件标题
            
        Returns:
            bool: 发送是否成功
        """
        if not os.path.exists(html_file_path):
            logger.error(f"HTML文件不存在: {html_file_path}")
            return False
        
        try:
            # 确定邮件标题中的日期
            if target_date:
                date_str = self._format_date_for_title(target_date)
            else:
                date_str = datetime.now().strftime('%Y年%m月%d日')
            
            # 创建邮件对象
            msg = self._create_email_message(html_file_path, date_str)
            
            # 发送邮件
            return self._send_email(msg)
            
        except Exception as e:
            logger.error(f"发送邮件时出错: {str(e)}")
            return False
    
    def _create_email_message(self, html_file_path: str, date_str: str) -> MIMEMultipart:
        """
        创建邮件消息对象
        
        Args:
            html_file_path: HTML文件路径
            date_str: 格式化的日期字符串
            
        Returns:
            MIMEMultipart: 邮件消息对象
        """
        # 创建邮件对象
        msg = MIMEMultipart()
        msg['From'] = self.email_from
        msg['To'] = ', '.join(self.email_to)
        msg['Subject'] = f"🤖 AI行业资讯报告 - {date_str}"
        
        # 邮件正文
        body = self._create_email_body(date_str)
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        # 添加HTML附件
        self._attach_html_file(msg, html_file_path)
        
        # 如果HTML文件足够小，也可以直接嵌入到邮件正文中
        self._embed_html_content(msg, html_file_path)
        
        return msg
    
    def _create_email_body(self, date_str: str) -> str:
        """
        创建邮件正文
        
        Args:
            date_str: 格式化的日期字符串
            
        Returns:
            str: 邮件正文
        """
        body = f"""亲爱的用户，

您好！这是 {date_str} 的AI行业资讯报告。

📊 本期报告亮点：
• 收集了当日最新的AI行业资讯
• 包含主流大模型、公司动态、领军人物等多个维度
• 提供了AI智能分析和总结

📎 附件说明：
• HTML格式报告：可在浏览器中打开查看，包含完整的链接和格式化内容
• 报告内容包含原文链接，您可以点击查看详细信息

🔗 如何查看报告：
1. 下载附件中的HTML文件
2. 使用任意浏览器打开即可查看完整报告
3. 报告中的链接可直接点击访问原文

如有任何问题或建议，请随时联系我们。

祝您工作愉快！

---
AI资讯自动化系统
生成时间: {datetime.now().strftime('%Y年%m月%d日 %H:%M:%S')}"""
        
        return body
    
    def _attach_html_file(self, msg: MIMEMultipart, html_file_path: str):
        """
        将HTML文件作为附件添加到邮件中
        
        Args:
            msg: 邮件消息对象
            html_file_path: HTML文件路径
        """
        try:
            with open(html_file_path, 'rb') as attachment:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment.read())
            
            # 编码附件
            encoders.encode_base64(part)
            
            # 添加文件头
            filename = os.path.basename(html_file_path)
            part.add_header(
                'Content-Disposition',
                f'attachment; filename= {filename}',
            )
            
            msg.attach(part)
            logger.info(f"HTML文件已添加为附件: {filename}")
            
        except Exception as e:
            logger.error(f"添加HTML附件失败: {str(e)}")
    
    def _embed_html_content(self, msg: MIMEMultipart, html_file_path: str):
        """
        将HTML内容嵌入到邮件正文中（如果文件不太大）
        
        Args:
            msg: 邮件消息对象
            html_file_path: HTML文件路径
        """
        try:
            # 检查文件大小（如果超过500KB就不嵌入）
            file_size = os.path.getsize(html_file_path)
            if file_size > 500 * 1024:  # 500KB
                logger.info("HTML文件较大，跳过嵌入到邮件正文")
                return
            
            # 读取HTML内容
            with open(html_file_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            # 添加HTML正文
            html_part = MIMEText(html_content, 'html', 'utf-8')
            msg.attach(html_part)
            logger.info("HTML内容已嵌入到邮件正文")
            
        except Exception as e:
            logger.error(f"嵌入HTML内容失败: {str(e)}")
    
    def _send_email(self, msg: MIMEMultipart) -> bool:
        """
        发送邮件
        
        Args:
            msg: 邮件消息对象
            
        Returns:
            bool: 发送是否成功
        """
        try:
            # 创建SMTP连接
            logger.info(f"正在连接SMTP服务器: {self.smtp_host}:{self.smtp_port}")
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            
            # 启用安全传输
            server.starttls()
            
            # 登录
            logger.info(f"正在登录邮箱: {self.smtp_user}")
            server.login(self.smtp_user, self.smtp_password)
            
            # 发送邮件
            logger.info(f"正在发送邮件到: {', '.join(self.email_to)}")
            text = msg.as_string()
            server.sendmail(self.email_from, self.email_to, text)
            
            # 关闭连接
            server.quit()
            
            logger.info("✅ 邮件发送成功!")
            return True
            
        except smtplib.SMTPAuthenticationError:
            logger.error("❌ SMTP认证失败，请检查用户名和密码")
            return False
        except smtplib.SMTPRecipientsRefused:
            logger.error("❌ 收件人地址被拒绝，请检查收件人邮箱地址")
            return False
        except smtplib.SMTPServerDisconnected:
            logger.error("❌ SMTP服务器连接断开")
            return False
        except Exception as e:
            logger.error(f"❌ 发送邮件失败: {str(e)}")
            return False
    
    def _format_date_for_title(self, date_str: str) -> str:
        """
        格式化日期用于邮件标题
        
        Args:
            date_str: 日期字符串 (YYYYMMDD)
            
        Returns:
            str: 格式化的日期
        """
        try:
            if len(date_str) == 8:
                year = date_str[:4]
                month = date_str[4:6]
                day = date_str[6:8]
                return f"{year}年{month}月{day}日"
            else:
                return date_str
        except:
            return date_str
    
    def test_connection(self) -> bool:
        """
        测试邮件服务器连接
        
        Returns:
            bool: 连接是否成功
        """
        try:
            logger.info("正在测试邮件服务器连接...")
            server = smtplib.SMTP(self.smtp_host, self.smtp_port)
            server.starttls()
            server.login(self.smtp_user, self.smtp_password)
            server.quit()
            logger.info("✅ 邮件服务器连接测试成功!")
            return True
        except Exception as e:
            logger.error(f"❌ 邮件服务器连接测试失败: {str(e)}")
            return False


def send_daily_report(target_date: str = None) -> bool:
    """
    发送指定日期的AI报告
    
    Args:
        target_date: 目标日期 (YYYYMMDD)，默认为今天
        
    Returns:
        bool: 发送是否成功
    """
    if target_date is None:
        target_date = datetime.now().strftime('%Y%m%d')
    
    # 构建HTML文件路径
    reports_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'reports')
    html_file = os.path.join(reports_dir, f'ai_report_{target_date}.html')
    
    # 创建邮件发送器
    try:
        sender = EmailSender()
        
        # 测试连接
        if not sender.test_connection():
            return False
        
        # 发送报告
        return sender.send_html_report(html_file, target_date)
        
    except Exception as e:
        logger.error(f"发送日报失败: {str(e)}")
        return False


if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 发送昨天的报告（因为有现成的数据）
    target_date = "20250903"
    
    print("🚀 开始发送AI报告邮件...")
    success = send_daily_report(target_date)
    
    if success:
        print("✅ 邮件发送完成!")
    else:
        print("❌ 邮件发送失败!")
