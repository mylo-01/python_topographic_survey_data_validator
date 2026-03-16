"""Streamlit Web界面"""
import os
import sys
import tempfile
from pathlib import Path
from typing import List, Optional
import zipfile
import io

import streamlit as st
import pandas as pd

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.data_reader import DataReader, FormatDetector
from core.validators import ValidationEngine
from core.report_generator import ReportGenerator, DXFExporter
from models.survey_data import ValidationLevel
from config.settings import get_settings

# 页面配置
st.set_page_config(
    page_title="土木工程测量数据验证工具",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义CSS样式
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #2c3e50;
        margin-top: 2rem;
        margin-bottom: 1rem;
    }
    .info-box {
        background-color: #f0f8ff;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .success-box {
        background-color: #d4edda;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #28a745;
    }
    .warning-box {
        background-color: #fff3cd;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #ffc107;
    }
    .error-box {
        background-color: #f8d7da;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #dc3545;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        text-align: center;
        border: 1px solid #dee2e6;
    }
    .metric-value {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .metric-label {
        font-size: 0.9rem;
        color: #6c757d;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """初始化会话状态"""
    if 'validation_results' not in st.session_state:
        st.session_state.validation_results = []
    if 'current_file' not in st.session_state:
        st.session_state.current_file = None
    if 'survey_data' not in st.session_state:
        st.session_state.survey_data = None


def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.markdown("## ⚙️ 验证参数设置")
        
        # 测量等级选择
        survey_level = st.selectbox(
            "测量等级",
            options=["一级", "二级"],
            index=0,
            help="选择导线测量等级，影响闭合差限值"
        )
        
        st.markdown("---")
        
        # 坐标范围设置
        st.markdown("### 📍 坐标范围设置")
        use_custom_bounds = st.checkbox("自定义坐标边界", value=False)
        
        if use_custom_bounds:
            col1, col2 = st.columns(2)
            with col1:
                x_min = st.number_input("X最小值", value=0.0, format="%.3f")
                y_min = st.number_input("Y最小值", value=0.0, format="%.3f")
            with col2:
                x_max = st.number_input("X最大值", value=1000000.0, format="%.3f")
                y_max = st.number_input("Y最大值", value=1000000.0, format="%.3f")
            coord_bounds = (x_min, x_max, y_min, y_max)
        else:
            coord_bounds = None
        
        st.markdown("---")
        
        # 距离限制设置
        st.markdown("### 📏 距离限制")
        min_dist = st.number_input(
            "最小点距 (m)",
            value=0.1,
            min_value=0.0,
            max_value=10.0,
            step=0.1,
            help="相邻点最小距离，小于此值将产生警告"
        )
        max_dist = st.number_input(
            "最大点距 (m)",
            value=100.0,
            min_value=10.0,
            max_value=1000.0,
            step=10.0,
            help="相邻点最大距离，大于此值将产生警告"
        )
        
        st.markdown("---")
        
        # 报告格式选择
        st.markdown("### 📄 报告格式")
        report_formats = st.multiselect(
            "导出格式",
            options=["PDF", "Excel", "文本", "DXF"],
            default=["PDF", "Excel"],
            help="选择需要生成的报告格式"
        )
        
        return {
            "survey_level": survey_level,
            "coord_bounds": coord_bounds,
            "min_distance": min_dist,
            "max_distance": max_dist,
            "report_formats": report_formats
        }


def render_file_upload():
    """渲染文件上传区域"""
    st.markdown('<div class="sub-header">📁 数据文件上传</div>', unsafe_allow_html=True)
    
    uploaded_files = st.file_uploader(
        "选择测量数据文件（支持 TXT/DAT/CSV 格式）",
        type=['txt', 'dat', 'csv'],
        accept_multiple_files=True,
        help="可同时上传多个文件进行批量验证"
    )
    
    if uploaded_files:
        st.info(f"已选择 {len(uploaded_files)} 个文件")
        for file in uploaded_files:
            st.write(f"- {file.name} ({file.size / 1024:.1f} KB)")
    
    return uploaded_files


def render_data_preview(survey_data):
    """渲染数据预览"""
    st.markdown('<div class="sub-header">👁️ 数据预览</div>', unsafe_allow_html=True)
    
    if survey_data and survey_data.points:
        # 转换为DataFrame
        df = survey_data.to_dataframe()
        
        # 显示基本信息
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{len(survey_data.points)}</div>
                <div class="metric-label">总点数</div>
            </div>
            """, unsafe_allow_html=True)
        with col2:
            bounds = survey_data.get_bounds()
            if bounds:
                area = (bounds['x_max'] - bounds['x_min']) * (bounds['y_max'] - bounds['y_min'])
                st.markdown(f"""
                <div class="metric-card">
                    <div class="metric-value">{area/10000:.2f}</div>
                    <div class="metric-label">覆盖面积(公顷)</div>
                </div>
                """, unsafe_allow_html=True)
        with col3:
            codes = set(p.code for p in survey_data.points if p.code)
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{len(codes)}</div>
                <div class="metric-label">特征码种类</div>
            </div>
            """, unsafe_allow_html=True)
        with col4:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{survey_data.encoding or 'UTF-8'}</div>
                <div class="metric-label">文件编码</div>
            </div>
            """, unsafe_allow_html=True)
        
        # 显示数据表格
        st.dataframe(df, use_container_width=True, height=300)
        
        # 显示坐标范围
        if bounds:
            st.markdown("**坐标范围：**")
            st.write(f"X: {bounds['x_min']:.3f} ~ {bounds['x_max']:.3f}")
            st.write(f"Y: {bounds['y_min']:.3f} ~ {bounds['y_max']:.3f}")


def render_validation_results(result):
    """渲染验证结果"""
    st.markdown('<div class="sub-header">✅ 验证结果</div>', unsafe_allow_html=True)
    
    # 验证结论
    if result.is_valid():
        st.markdown("""
        <div class="success-box">
            <h4>✓ 验证通过</h4>
            <p>数据符合规范要求，可以正常使用。</p>
        </div>
        """, unsafe_allow_html=True)
    elif result.has_critical_errors():
        st.markdown("""
        <div class="error-box">
            <h4>✗ 验证未通过</h4>
            <p>数据存在严重错误，需要整改后重新验证。</p>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="warning-box">
            <h4>⚠ 验证警告</h4>
            <p>数据存在警告，建议检查确认后再使用。</p>
        </div>
        """, unsafe_allow_html=True)
    
    # 统计信息
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("总点数", result.total_points)
    with col2:
        st.metric("有效点数", result.valid_points)
    with col3:
        st.metric("错误数", result.error_count, delta=None, delta_color="inverse")
    with col4:
        st.metric("警告数", result.warning_count, delta=None, delta_color="off")
    
    # 详细错误列表
    if result.errors:
        st.markdown("### 详细问题列表")
        
        # 按级别筛选
        level_filter = st.multiselect(
            "筛选级别",
            options=[level.value for level in ValidationLevel],
            default=[ValidationLevel.ERROR.value, ValidationLevel.CRITICAL.value]
        )
        
        filtered_errors = [e for e in result.errors if e.level.value in level_filter]
        
        if filtered_errors:
            error_data = []
            for error in filtered_errors:
                error_data.append({
                    "级别": error.level.value,
                    "类型": error.error_type,
                    "描述": error.message,
                    "点号": error.point_id or "-",
                    "行号": error.line_number or "-",
                    "规范": error.spec_reference or "-",
                    "建议": error.suggestion or "-"
                })
            
            df_errors = pd.DataFrame(error_data)
            st.dataframe(df_errors, use_container_width=True, height=400)
        else:
            st.info("没有符合筛选条件的问题")


def generate_reports(result, formats: List[str], temp_dir: str) -> List[str]:
    """生成报告文件"""
    report_generator = ReportGenerator()
    dxf_exporter = DXFExporter()
    generated_files = []
    
    for fmt in formats:
        try:
            if fmt == "PDF":
                path = report_generator.generate_pdf_report(result, temp_dir)
                generated_files.append((path, "application/pdf"))
            elif fmt == "Excel":
                path = report_generator.generate_excel_report(result, temp_dir)
                generated_files.append((path, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"))
            elif fmt == "文本":
                path = report_generator.generate_text_report(result, temp_dir)
                generated_files.append((path, "text/plain"))
            elif fmt == "DXF":
                path = dxf_exporter.export_points(result, temp_dir)
                generated_files.append((path, "application/dxf"))
        except Exception as e:
            st.error(f"生成 {fmt} 报告失败: {e}")
    
    return generated_files


def create_download_zip(files: List[tuple], zip_name: str) -> bytes:
    """创建ZIP下载包"""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for file_path, _ in files:
            if os.path.exists(file_path):
                zip_file.write(file_path, os.path.basename(file_path))
    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def main():
    """主函数"""
    init_session_state()
    
    # 页面标题
    st.markdown('<div class="main-header">📐 土木工程测量数据验证工具</div>', 
                unsafe_allow_html=True)
    
    st.markdown("""
    <div class="info-box">
        <p><strong>工具说明：</strong>本工具用于验证土木工程测量数据，符合 <em>GB 50026-2020《工程测量标准》</em> 规范要求。</p>
        <p>支持全站仪TXT/DAT格式、GPS CSV格式数据，自动识别字段格式，生成符合工程归档要求的验证报告。</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 侧边栏参数
    params = render_sidebar()
    
    # 文件上传
    uploaded_files = render_file_upload()
    
    if not uploaded_files:
        st.info("👆 请先上传测量数据文件")
        return
    
    # 验证按钮
    if st.button("🚀 开始验证", type="primary", use_container_width=True):
        with st.spinner("正在进行数据验证..."):
            # 创建临时目录
            with tempfile.TemporaryDirectory() as temp_dir:
                all_results = []
                
                progress_bar = st.progress(0)
                
                for i, uploaded_file in enumerate(uploaded_files):
                    progress_bar.progress((i) / len(uploaded_files))
                    
                    # 保存上传的文件
                    temp_file_path = os.path.join(temp_dir, uploaded_file.name)
                    with open(temp_file_path, 'wb') as f:
                        f.write(uploaded_file.getvalue())
                    
                    try:
                        # 读取数据
                        reader = DataReader()
                        survey_data = reader.read_file(temp_file_path)
                        
                        # 执行验证
                        engine = ValidationEngine()
                        engine.add_default_validators(
                            survey_level=params["survey_level"],
                            coord_bounds=params["coord_bounds"]
                        )
                        result = engine.validate(survey_data, uploaded_file.name)
                        
                        all_results.append(result)
                        
                    except Exception as e:
                        st.error(f"处理文件 {uploaded_file.name} 时出错: {e}")
                        continue
                
                progress_bar.progress(1.0)
                
                # 保存结果到会话状态
                st.session_state.validation_results = all_results
                
                st.success(f"✅ 完成验证，共处理 {len(all_results)} 个文件")
    
    # 显示验证结果
    if st.session_state.validation_results:
        # 如果有多个结果，使用标签页显示
        if len(st.session_state.validation_results) > 1:
            tabs = st.tabs([f"📄 {r.file_name}" for r in st.session_state.validation_results])
            for tab, result in zip(tabs, st.session_state.validation_results):
                with tab:
                    render_validation_results(result)
        else:
            render_validation_results(st.session_state.validation_results[0])
        
        # 下载报告
        st.markdown('<div class="sub-header">📥 下载验证报告</div>', unsafe_allow_html=True)
        
        if params["report_formats"]:
            with tempfile.TemporaryDirectory() as temp_dir:
                all_files = []
                
                for result in st.session_state.validation_results:
                    files = generate_reports(result, params["report_formats"], temp_dir)
                    all_files.extend(files)
                
                if all_files:
                    # 创建ZIP包
                    zip_data = create_download_zip(all_files, "验证报告")
                    
                    col1, col2 = st.columns([1, 3])
                    with col1:
                        st.download_button(
                            label="📦 下载全部报告 (ZIP)",
                            data=zip_data,
                            file_name="测量数据验证报告.zip",
                            mime="application/zip",
                            use_container_width=True
                        )
                    
                    with col2:
                        st.info(f"共生成 {len(all_files)} 个文件")
                        for file_path, mime_type in all_files:
                            st.write(f"- {os.path.basename(file_path)}")


if __name__ == "__main__":
    main()
