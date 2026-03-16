# 土木工程测量数据验证工具 - 部署说明

## 一、系统要求

### 1.1 硬件要求

| 配置项 | 最低要求 | 推荐配置 |
|--------|---------|---------|
| CPU | 双核 2.0GHz | 四核 2.5GHz |
| 内存 | 4GB | 8GB |
| 硬盘 | 500MB 可用空间 | 2GB 可用空间 |
| 网络 | 局域网 | 互联网（可选） |

### 1.2 软件要求

- **操作系统**：
  - Windows 7/10/11 (64位)
  - Ubuntu 18.04/20.04/22.04
  - CentOS 7/8
  - macOS 10.15+

- **Python环境**：
  - Python 3.9+
  - pip 21.0+

---

## 二、Windows部署

### 2.1 安装Python

1. 访问 https://www.python.org/downloads/
2. 下载 Python 3.11.x
3. 运行安装程序，**勾选"Add Python to PATH"**
4. 选择"Customize installation"
5. 勾选所有可选组件
6. 安装路径建议：`C:\Python311`

验证安装：
```cmd
python --version
pip --version
```

### 2.2 安装工具

#### 方法一：使用批处理脚本

创建 `install.bat`：

```batch
@echo off
echo 正在安装土木工程测量数据验证工具...

:: 创建虚拟环境
python -m venv venv

:: 激活虚拟环境
call venv\Scripts\activate.bat

:: 升级pip
python -m pip install --upgrade pip

:: 安装依赖
pip install -r requirements.txt

echo 安装完成！
pause
```

运行安装脚本：
```cmd
install.bat
```

#### 方法二：手动安装

```cmd
:: 创建虚拟环境
python -m venv venv

:: 激活虚拟环境
venv\Scripts\activate.bat

:: 安装依赖
pip install -r requirements.txt
```

### 2.3 运行工具

#### 命令行模式

```cmd
:: 激活虚拟环境
venv\Scripts\activate.bat

:: 运行验证
python main.py data.txt

:: 启动Web界面
python main.py --web
```

#### 创建桌面快捷方式

创建 `run_web.bat`：

```batch
@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
streamlit run survey_validator\web\app.py
pause
```

### 2.4 打包为可执行文件（可选）

使用PyInstaller打包：

```cmd
:: 安装PyInstaller
pip install pyinstaller

:: 打包命令行版本
pyinstaller --onefile --name SurveyValidator main.py

:: 打包Web版本
pyinstaller --onefile --name SurveyValidatorWeb --hidden-import streamlit run_web.py
```

---

## 三、Linux部署

### 3.1 Ubuntu/Debian

```bash
# 更新系统
sudo apt update
sudo apt upgrade -y

# 安装Python和依赖
sudo apt install -y python3.11 python3.11-venv python3-pip

# 安装系统依赖
sudo apt install -y build-essential libffi-dev

# 创建项目目录
mkdir -p /opt/survey-validator
cd /opt/survey-validator

# 复制项目文件
# (将项目文件复制到此目录)

# 创建虚拟环境
python3.11 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.2 CentOS/RHEL

```bash
# 安装EPEL仓库
sudo yum install -y epel-release

# 安装Python 3.11
sudo yum install -y python3.11 python3.11-pip

# 安装开发工具
sudo yum groupinstall -y "Development Tools"

# 后续步骤与Ubuntu相同
```

### 3.3 创建系统服务（Systemd）

创建服务文件 `/etc/systemd/system/survey-validator.service`：

```ini
[Unit]
Description=Survey Data Validator Web Service
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/survey-validator
Environment="PATH=/opt/survey-validator/venv/bin"
ExecStart=/opt/survey-validator/venv/bin/streamlit run survey_validator/web/app.py --server.port 8501 --server.address 0.0.0.0
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable survey-validator
sudo systemctl start survey-validator
sudo systemctl status survey-validator
```

### 3.4 Nginx反向代理配置

```nginx
server {
    listen 80;
    server_name survey.example.com;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
```

---

## 四、Docker部署

### 4.1 创建Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# 复制项目文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# 暴露端口
EXPOSE 8501

# 启动命令
CMD ["streamlit", "run", "survey_validator/web/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

### 4.2 构建和运行

```bash
# 构建镜像
docker build -t survey-validator:1.0.0 .

# 运行容器
docker run -d \
  --name survey-validator \
  -p 8501:8501 \
  -v /host/data:/app/data \
  survey-validator:1.0.0

# 查看日志
docker logs -f survey-validator
```

### 4.3 Docker Compose部署

创建 `docker-compose.yml`：

```yaml
version: '3.8'

services:
  survey-validator:
    build: .
    image: survey-validator:1.0.0
    container_name: survey-validator
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data
      - ./output:/app/output
    environment:
      - LOG_LEVEL=INFO
    restart: unless-stopped
```

运行：

```bash
docker-compose up -d
```

---

## 五、配置说明

### 5.1 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `LOG_LEVEL` | 日志级别 | INFO |
| `LOG_FILE` | 日志文件路径 | - |
| `DEFAULT_ENCODING` | 默认文件编码 | utf-8 |
| `MAX_BATCH_FILES` | 最大批量文件数 | 100 |

### 5.2 配置文件

创建 `config.yaml`：

```yaml
app:
  name: "土木工程测量数据验证工具"
  version: "1.0.0"

validation:
  min_point_distance: 0.1
  max_point_distance: 100.0
  closure_tolerance_level1: 5.0  # mm
  closure_tolerance_level2: 10.0  # mm
  elevation_tolerance: 0.05

output:
  report_formats: ["pdf", "excel", "txt"]
  dxf_version: "AC1027"
```

---

## 六、安全建议

1. **文件上传限制**
   - 限制上传文件大小（建议最大50MB）
   - 仅允许特定格式（.txt, .dat, .csv）

2. **访问控制**
   - 生产环境配置防火墙
   - 使用HTTPS加密传输
   - 配置用户认证（如需）

3. **数据保护**
   - 定期备份验证结果
   - 敏感数据加密存储
   - 设置日志保留策略

---

## 七、故障排查

### 7.1 常见问题

#### 问题1：ImportError: No module named 'xxx'

解决：
```bash
pip install -r requirements.txt
```

#### 问题2：编码错误

解决：
```python
# 在代码中设置默认编码
import sys
sys.setdefaultencoding('utf-8')
```

#### 问题3：端口被占用

解决：
```bash
# 查找占用端口的进程
netstat -ano | findstr :8501

# 或修改Streamlit端口
streamlit run app.py --server.port 8502
```

### 7.2 日志分析

日志位置：
- Windows: `./logs/survey-validator.log`
- Linux: `/var/log/survey-validator/`

查看日志：
```bash
tail -f /var/log/survey-validator/app.log
```

---

## 八、升级维护

### 8.1 备份数据

```bash
# 备份输出目录
tar -czvf backup-$(date +%Y%m%d).tar.gz ./output

# 备份配置文件
cp config/settings.py config/settings.py.backup
```

### 8.2 升级步骤

```bash
# 1. 停止服务
sudo systemctl stop survey-validator

# 2. 备份数据
# (执行备份命令)

# 3. 拉取新版本
git pull origin main

# 4. 更新依赖
source venv/bin/activate
pip install -r requirements.txt --upgrade

# 5. 重启服务
sudo systemctl start survey-validator
```

---

## 九、性能优化

### 9.1 大文件处理

对于超过10000点的数据文件：

1. 增加内存分配
2. 使用批量处理模式
3. 调整超时设置

### 9.2 并发优化

```python
# 在配置中启用多线程
MAX_WORKERS = 4
```

---

## 十、联系方式

如有部署问题，请联系技术支持。

- 版本：1.0.0
- 更新日期：2024年
