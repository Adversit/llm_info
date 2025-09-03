"""
邮件发送模块
负责发送生成的报告
"""

import os
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import Dict, List, Any

class EmailSender:
    """邮件发送器"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.email_config = config.get('email_sender', {})
        self.logger = logging.getLogger(__name__)
        
    def send_report(self, report_content: str, recipients: List[str], subject: str = "AI模型信息报告"):
        """发送报告邮件"""
        try:
            # 创建邮件
            msg = self.create_email(report_content, recipients, subject)
            
            # 发送邮件
            self.send_email(msg, recipients)
            
            self.logger.info(f"报告已发送给: {', '.join(recipients)}")
            
        except Exception as e:
            self.logger.error(f"发送邮件时出错: {str(e)}")
            raise
    
    def create_email(self, content: str, recipients: List[str], subject: str) -> MIMEMultipart:
        """创建邮件对象"""
        msg = MIMEMultipart()
        msg['From'] = os.getenv('EMAIL_FROM')
        msg['To'] = ', '.join(recipients)
        msg['Subject'] = subject
        
        # 添加邮件正文
        body = MIMEText(content, 'plain', 'utf-8')
        msg.attach(body)
        
        return msg
    
    def send_email(self, msg: MIMEMultipart, recipients: List[str]):
        """发送邮件"""
        smtp_host = os.getenv('SMTP_HOST')
        smtp_port = self.email_config.get('smtp_port', 587)
        smtp_user = os.getenv('SMTP_USER')
        smtp_password = os.getenv('SMTP_PASSWORD')
        
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            if self.email_config.get('use_tls', True):
                server.starttls()
            
            server.login(smtp_user, smtp_password)
            server.send_message(msg, to_addrs=recipients)
    
    def send_with_attachment(self, report_content: str, attachment_path: str, 
                           recipients: List[str], subject: str = "AI模型信息报告"):
        """发送带附件的邮件"""
        try:
            msg = self.create_email(report_content, recipients, subject)
            
            # 添加附件
            if os.path.exists(attachment_path):
                with open(attachment_path, 'rb') as attachment:
                    part = MIMEBase('application', 'octet-stream')
                    part.set_payload(attachment.read())
                
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename= {os.path.basename(attachment_path)}'
                )
                msg.attach(part)
            
            self.send_email(msg, recipients)
            self.logger.info(f"带附件的报告已发送给: {', '.join(recipients)}")
            
        except Exception as e:
            self.logger.error(f"发送带附件邮件时出错: {str(e)}")
            raise
