# 配置说明文档

## DeepSeek API 配置

### 1. 获取 DeepSeek API 密钥
1. 访问 [DeepSeek 官网](https://platform.deepseek.com/)
2. 注册并登录账户
3. 在控制台中创建 API 密钥
4. 将密钥填入 `.env` 文件中的 `DEEPSEEK_API_KEY`

### 2. DeepSeek API 配置参数
```env
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_API_BASE=https://api.deepseek.com/v1
```

## 网易邮箱配置

### 1. 开启网易邮箱 SMTP 服务
1. 登录网易邮箱
2. 进入设置 → POP3/SMTP/IMAP
3. 开启 SMTP 服务
4. 获取授权码（不是邮箱密码）

### 2. 网易邮箱配置参数
```env
SMTP_HOST=smtp.163.com
SMTP_USER=your_email@163.com
SMTP_PASSWORD=your_authorization_code  # 这里是授权码，不是密码
EMAIL_FROM=your_email@163.com
EMAIL_TO=recipient@example.com
```

### 3. 网易邮箱 SMTP 服务器信息
- **SMTP 服务器**: smtp.163.com
- **端口**: 587 (TLS) 或 994 (SSL)
- **加密方式**: TLS/SSL
- **身份验证**: 是

## 配置文件说明

### config.json 主要配置
- `ai_report.model`: 使用的AI模型 (deepseek-chat)
- `ai_report.api_base`: DeepSeek API 基础URL
- `email_sender.smtp_port`: SMTP端口 (587)
- `email_sender.use_tls`: 是否使用TLS加密 (true)

### .env 环境变量
包含所有敏感信息，如API密钥、邮箱密码等。
**重要**: 请不要将 .env 文件提交到版本控制系统中。

## 测试配置

### 测试 DeepSeek API
```python
import requests

headers = {
    'Authorization': f'Bearer {your_api_key}',
    'Content-Type': 'application/json'
}

data = {
    "model": "deepseek-chat",
    "messages": [{"role": "user", "content": "Hello"}],
    "max_tokens": 100
}

response = requests.post(
    "https://api.deepseek.com/v1/chat/completions",
    headers=headers,
    json=data
)

print(response.json())
```

### 测试网易邮箱 SMTP
```python
import smtplib
from email.mime.text import MIMEText

msg = MIMEText("测试邮件")
msg['Subject'] = "测试"
msg['From'] = "your_email@163.com"
msg['To'] = "recipient@example.com"

with smtplib.SMTP('smtp.163.com', 587) as server:
    server.starttls()
    server.login('your_email@163.com', 'your_authorization_code')
    server.send_message(msg)
```

## 注意事项

1. **API 费用**: DeepSeek API 可能产生费用，请注意使用量
2. **授权码**: 网易邮箱需要使用授权码，不是登录密码
3. **防火墙**: 确保服务器可以访问外部API和SMTP服务
4. **日志监控**: 定期检查日志文件以监控系统运行状态
