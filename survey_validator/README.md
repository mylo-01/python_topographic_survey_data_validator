# 土木工程测量数据验证工具

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![GB 50026-2020](https://img.shields.io/badge/规范-GB%2050026--2020-green.svg)](http://www.gb688.cn/)

一款专业的土木工程测量数据验证工具，严格按照《工程测量标准》（GB 50026-2020）规范开发。

## ✨ 核心特性

- 📁 **多格式支持**：自动识别全站仪TXT/DAT格式、GPS导出的CSV格式，无需手动调整列顺序
- ✅ **专业验证规则**：
  - 坐标范围验证（可自定义项目测区边界）
  - 相邻点距离验证（<0.1m或>100m标记异常）
  - 闭合差精度验证（一级≤±5mm，二级≤±10mm）
  - 数据完整性验证（检查必填字段）
- 📊 **多格式报告**：生成PDF、Excel、文本格式验证报告，含规范条文引用、错误原因、整改建议
- 🎨 **DXF导出**：验证结果可导出为DXF格式，直接导入AutoCAD
- 🖥️ **Web界面**：基于Streamlit的友好图形界面
- 📦 **批量处理**：支持同时验证多个测量文件

## 🚀 快速开始

### 安装

```bash
# 克隆仓库
git clone <repository_url>
cd survey-validator

# 创建虚拟环境
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 命令行使用

```bash
# 验证单个文件
python main.py data.txt

# 批量验证
python main.py data1.txt data2.csv data3.dat

# 指定测量等级和坐标范围
python main.py data.txt --level 二级 --x-min 1000 --x-max 2000 --y-min 1000 --y-max 2000

# 启动Web界面
python main.py --web
```

### Web界面

```bash
streamlit run survey_validator/web/app.py
```

访问 http://localhost:8501

## 📋 支持的数据格式

### TXT/DAT格式（全站仪）
```
点号,X坐标,Y坐标,高程,代码
P001,1000.123,2000.456,50.789,1
P002,1001.234,2001.567,51.234,1
```

### CSV格式（GPS）
```
点名,东坐标,北坐标,高程,特征码
G001,1000.123,2000.456,50.789,A
G002,1001.234,2001.567,51.234,A
```

工具会自动检测字段映射，无需手动调整列顺序。

## 📊 验证规则

| 验证项目 | 规范依据 | 说明 |
|---------|---------|------|
| 数据完整性 | GB 50026-2020 第5.1.2条 | 检查点号、X/Y坐标、高程是否缺失 |
| 坐标范围 | GB 50026-2020 第3.0.5条 | 可自定义X/Y坐标边界 |
| 相邻点距离 | GB 50026-2020 第4.2.1条 | 两点间距离<0.1m或>100m标记异常 |
| 闭合差精度 | GB 50026-2020 第4.2.4条 | 一级≤±5mm，二级≤±10mm |
| 重复点号 | GB 50026-2020 第5.1.3条 | 检查是否存在重复点号 |

## 📁 项目结构

```
survey_validator/
├── core/                    # 核心验证逻辑
│   ├── data_reader.py       # 数据读取模块
│   ├── validators.py        # 验证规则模块
│   └── report_generator.py  # 报告生成模块
├── models/                  # 数据模型
│   └── survey_data.py       # 测量数据模型
├── utils/                   # 工具函数
│   ├── exceptions.py        # 自定义异常
│   └── helpers.py           # 辅助函数
├── web/                     # Web界面
│   └── app.py               # Streamlit应用
├── docs/                    # 文档
│   ├── user_manual.md       # 用户手册
│   └── deployment.md        # 部署说明
├── config/                  # 配置文件
│   └── settings.py          # 全局配置
├── requirements.txt         # 依赖列表
├── setup.py                 # 安装配置
└── main.py                  # 命令行入口
```

## 🛠️ 技术栈

- **Python 3.9+**：核心编程语言
- **Pandas/NumPy**：数据处理
- **Pydantic**：数据验证
- **ezdxf**：DXF文件生成
- **ReportLab**：PDF报告生成
- **Streamlit**：Web界面
- **OpenPyXL**：Excel处理

## 📖 文档

- [用户手册](docs/user_manual.md) - 详细的使用说明
- [部署说明](docs/deployment.md) - Windows/Linux部署指南

## 📝 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📧 联系

如有问题或建议，请联系：
- 邮箱：survey@example.com
- 项目地址：https://github.com/example/survey-validator

---

**注意**：本工具仅供工程测量数据验证参考，最终数据质量以专业测绘机构审核为准。
