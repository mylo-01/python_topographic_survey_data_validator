# 土木工程测量数据验证工具

依据 **GB 50026-2020《工程测量规范》** 开发的专业测量数据验证工具，支持全站仪TXT/DAT格式、GPS导出的CSV格式数据验证。

## ✨ 核心功能

### 1. 数据兼容
- ✅ 支持读取全站仪导出的 **TXT/DAT** 格式
- ✅ 支持读取GPS导出的 **CSV** 格式
- ✅ **自动识别**不同设备的字段格式，无需手动调整列顺序
- ✅ 支持多种编码（UTF-8/GBK/GB2312）自动检测

### 2. 专业验证规则（严格按GB 50026-2020）
| 验证类型 | 规范要求 | 规范条文 |
|---------|---------|---------|
| 数据完整性验证 | 检查必填字段（点号、坐标、高程）是否缺失 | 4.1.1 |
| 重复点号检测 | 确保每个点具有唯一标识 | 4.1.3 |
| 坐标范围验证 | 可自定义项目测区的X/Y坐标边界，超出则预警 | 5.1.2 |
| 相邻点距离验证 | 两点间距离＜0.1m或＞100m则标记异常 | 5.3.3 |
| 闭合差精度验证 | 一级≤±5mm，二级≤±10mm | 6.3.2 |

### 3. 输出与交互
- ✅ 生成符合工程归档要求的**HTML验证报告**（含规范条文引用、错误原因、整改建议）
- ✅ **Streamlit简易Web界面**，支持文件上传、参数设置、结果下载
- ✅ 验证结果可导出为**DXF格式**，直接导入CAD
- ✅ 支持CSV/Excel格式导出有效数据

### 4. 工程化特性
- ✅ 完整**异常处理**（文件读取失败、数据格式错误等）
- ✅ 支持**批量处理**多个测量文件
- ✅ 日志记录功能
- ✅ 命令行接口支持

---

## 📦 安装与部署

### Windows系统

#### 方法1：快速安装（推荐）
1. 确保已安装 Python 3.8+
2. 打开命令提示符（CMD）或 PowerShell
3. 进入项目目录并安装依赖：
```bash
cd python_topographic_survey_data_validator
pip install -r requirements.txt
```

#### 方法2：虚拟环境安装（推荐）
```bash
cd python_topographic_survey_data_validator
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### Linux系统

```bash
cd python_topographic_survey_data_validator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 🚀 使用方法

### 方式1：Web界面（推荐）

```bash
streamlit run app.py
```

浏览器将自动打开界面，您可以：
- 📤 上传测量数据文件（支持多文件同时上传）
- ⚙️ 设置项目参数（测区边界、测量等级等）
- 📊 实时查看验证结果
- 📥 下载验证报告、DXF文件、有效数据

### 方式2：命令行接口

#### 验证单个文件
```bash
python cli.py validate 测量数据.csv -l 二级 -o 输出目录
```

参数说明：
- `-l, --level`: 测量等级（一级/二级，默认二级）
- `-o, --output`: 输出目录（默认output）
- `--xmin, --xmax, --ymin, --ymax`: 坐标范围

#### 批量验证多个文件
```bash
python cli.py batch *.csv *.dat *.txt -l 一级
```

#### 启动Web界面
```bash
python cli.py web
```

### 方式3：Python API

```python
from data_reader import SurveyDataReader
from validator import SurveyValidator
from exporter import ReportGenerator, DXFExporter

# 读取数据
reader = SurveyDataReader()
df = reader.read_file('测量数据.csv')

# 执行验证
validator = SurveyValidator()
project_bounds = {'x': (0, 1000), 'y': (0, 1000)}
result = validator.validate_all(df, project_bounds, survey_level='二级')

# 生成报告
report_gen = ReportGenerator()
report_gen.save_html_report(result, '验证报告.html')

# 导出DXF
dxf_exp = DXFExporter()
dxf_exp.export_to_dxf(df, '测量数据.dxf')
```

---

## 📝 输入文件格式说明

工具支持**自动识别字段**，常见字段别名：

| 标准字段 | 支持的别名 |
|---------|-----------|
| point_id | 点号、点名、point、pt、id、name、编号 |
| x | X、x坐标、northing、北坐标、横坐标 |
| y | Y、y坐标、easting、东坐标、纵坐标 |
| z | Z、z坐标、高程、h、height、elevation |

### 示例文件格式

**CSV格式：**
```csv
点号,X坐标,Y坐标,高程
P001,100.000,200.000,50.000
P002,150.000,220.000,50.500
```

**全站仪DAT/TXT格式：**
```
P001,100.000,200.000,50.000
P002,150.000,220.000,50.500
```

---

## 📋 输出说明

### 验证报告（HTML）
包含：
- 📊 数据概览与总体结论
- ❌ 错误详情（含规范条文引用、整改建议）
- ⚠️ 警告信息
- 📈 有效数据预览
- 🔗 关联点号列表

### DXF文件
- 包含所有测量点的位置
- 包含点号标注
- 可直接导入AutoCAD等软件

---

## ⚠️ 常见问题

1. **文件读取失败怎么办？**
   - 检查文件是否存在且有权限访问
   - 确认文件格式是否为CSV/TXT/DAT
   - 尝试另存为UTF-8编码

2. **字段识别不准确怎么办？**
   - 确保文件包含表头行
   - 使用标准字段名称（点号、X、Y、Z）

3. **如何设置测区边界？**
   - Web界面：在左侧边栏设置
   - 命令行：使用 --xmin --xmax --ymin --ymax 参数
   - API：通过 project_bounds 字典设置

---

## 📄 版本信息

- 版本: 1.0.0
- 依据规范: GB 50026-2020《工程测量规范》
- 开发日期: 2026-03-16

---

## 🤝 技术支持

如遇问题，请检查：
1. Python版本是否为3.8+
2. 依赖是否完整安装
3. 文件格式是否符合要求
