# Focus Mailer

## 项目简介

Focus Mailer 是一个专注时间管理的自动化邮件提醒工具。该项目通过监控日历事件（.ics 文件），在专注时间开始和结束时自动发送邮件提醒，帮助用户更好地管理专注时间。

### 主要功能

1. **日历事件监控**：读取并解析 .ics 日历文件，获取所有事件信息
2. **实时监控**：每分钟检查一次当前时间，精确匹配事件开始和结束时间
3. **自动邮件提醒**：
   - 当专注时间开始时，发送 "Focus Starts" 邮件
   - 当专注时间结束时，发送 "Focus Ends" 邮件
4. **重复通知防护**：避免同一事件重复发送通知
5. **内存清理机制**：每24小时自动清理过期的通知记录
6. **后台运行**：通过 macOS LaunchAgent 实现开机自启和后台持续运行

### 使用场景

- **番茄工作法实践者**：自动提醒专注时间的开始和结束
- **时间管理爱好者**：通过邮件提醒确保不错过重要的专注时段
- **学习计划执行**：配合日历安排，自动化学习时间提醒
- **工作效率提升**：减少手动设置提醒的麻烦，专注于工作本身

### 技术特点

- 支持时区转换（默认使用 Asia/Shanghai 时区）
- 使用 iCloud SMTP 服务发送邮件
- 兼容标准 .ics 日历格式
- 内存高效的事件去重机制
- 异常处理和错误恢复能力

## 系统要求

- macOS 系统
- Python 3.6+
- 依赖包：`icalendar`, `pytz`

## 安装说明

### 1. 下载项目

```bash
git clone https://github.com/your-username/focus-mailer.git
cd focus-mailer
```

### 2. 安装依赖

```bash
pip install icalendar pytz
```

### 3. 配置邮件设置

复制配置模板并修改：

```bash
cp config.py.template config.py
```

在 `config.py` 中修改以下设置：

```python
ICLOUD_EMAIL = "your-email@icloud.com"        # 您的 iCloud 邮箱
ICLOUD_APP_PASSWORD = "xxxx-xxxx-xxxx-xxxx"   # iCloud 应用专用密码
ICS_FILENAME = "your-calendar.ics"            # 您的日历文件名
LOCAL_TIMEZONE = "Asia/Shanghai"              # 您的时区
```

### 4. 准备日历文件

将您的 .ics 日历文件放在项目目录中，或者参考 `example-calendar.ics` 文件格式创建自己的日历。

### 5. 设置 LaunchAgent（可选）

如果希望程序开机自启并后台运行：

```bash
# 复制 plist 模板
cp com.focusmailer.plist.template com.focusmailer.plist

# 编辑 plist 文件，修改路径
vim com.focusmailer.plist

# 复制到 LaunchAgents 目录
cp com.focusmailer.plist ~/Library/LaunchAgents/

# 加载服务
launchctl load ~/Library/LaunchAgents/com.focusmailer.plist
```

### plist 配置说明

在 `com.focusmailer.plist` 中需要修改以下路径：

1. **Python 路径**：
   ```xml
   <string>/usr/bin/python3</string>
   ```
   替换为您的 Python 路径（使用 `which python3` 查看）

2. **脚本路径**：
   ```xml
   <string>/path/to/your/focus_mailer.py</string>
   ```
   替换为 `focus_mailer.py` 的完整路径

3. **工作目录**：
   ```xml
   <string>/path/to/your/focus-mailer-directory</string>
   ```
   替换为项目目录路径

4. **日志路径**（可选）：
   - `StandardOutPath`：标准输出日志
   - `StandardErrorPath`：错误日志

## 使用方法

### 手动运行

```bash
python3 focus_mailer.py
```

### 后台服务管理

```bash
# 启动服务
launchctl load ~/Library/LaunchAgents/com.focusmailer.plist

# 停止服务
launchctl unload ~/Library/LaunchAgents/com.focusmailer.plist

# 检查服务状态
launchctl list | grep focusmailer
```

## 配置文件说明

### 必需文件

1. **focus_mailer.py**：主程序脚本
2. **your-calendar.ics**：日历文件，包含需要监控的专注时间事件
3. **config.py**：配置文件（从模板复制）
4. **com.focusmailer.plist**：macOS LaunchAgent 配置文件（可选）

### 日历文件格式

程序支持标准的 .ics 日历格式。您可以：
- 从日历应用导出 .ics 文件
- 使用在线日历服务生成的 .ics 文件
- 参考 `example-calendar.ics` 手动创建

### iCloud 应用专用密码

1. 访问 [Apple ID 管理页面](https://appleid.apple.com/)
2. 登录您的 Apple ID
3. 在"安全"部分找到"应用专用密码"
4. 点击"生成密码"并为 Focus Mailer 创建一个新密码
5. 将生成的密码填入 `config.py` 中的 `ICLOUD_APP_PASSWORD`

## 注意事项

1. **网络连接**：确保网络畅通，程序需要连接到 iCloud SMTP 服务器
2. **文件权限**：确保 Python 有读取日历文件的权限
3. **时区设置**：确保时区设置与您的日历事件时区一致
4. **邮件配置**：必须使用 iCloud 应用专用密码，不能使用普通登录密码

## 故障排除

### 邮件发送失败

- 检查网络连接
- 确认 iCloud 应用专用密码正确
- 验证邮箱地址无误

### 事件未触发

- 检查日历文件格式是否正确
- 确认时区设置
- 验证事件时间是否准确

### 服务无法启动

- 检查 plist 文件中的路径是否正确
- 确认 Python 路径有效
- 查看日志文件获取错误信息

## 贡献

欢迎提交 Issue 和 Pull Request 来改进这个项目。

## 许可证

MIT License