"""命令行入口和批量处理功能"""
import argparse
import logging
import os
import sys
from pathlib import Path
from typing import List, Optional, Tuple
import json

from core.data_reader import DataReader
from core.validators import ValidationEngine
from core.report_generator import ReportGenerator, DXFExporter
from config.settings import get_settings
from utils.exceptions import SurveyValidationError


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """设置日志"""
    handlers = [logging.StreamHandler(sys.stdout)]
    
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding='utf-8'))
    
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=handlers
    )
    
    return logging.getLogger(__name__)


def validate_single_file(file_path: str, 
                         survey_level: str = "一级",
                         coord_bounds: Optional[Tuple] = None,
                         output_dir: str = "./output"):
    """
    验证单个文件
    
    Args:
        file_path: 数据文件路径
        survey_level: 测量等级
        coord_bounds: 坐标边界 (x_min, x_max, y_min, y_max)
        output_dir: 输出目录
        
    Returns:
        验证结果
    """
    logger = logging.getLogger(__name__)
    logger.info(f"开始验证文件: {file_path}")
    
    try:
        # 读取数据
        reader = DataReader()
        survey_data = reader.read_file(file_path)
        logger.info(f"成功读取 {len(survey_data.points)} 个点")
        
        # 执行验证
        engine = ValidationEngine()
        engine.add_default_validators(survey_level=survey_level, coord_bounds=coord_bounds)
        result = engine.validate(survey_data, file_path)
        
        # 生成报告
        os.makedirs(output_dir, exist_ok=True)
        report_generator = ReportGenerator()
        dxf_exporter = DXFExporter()
        
        base_name = Path(file_path).stem
        
        # PDF报告
        pdf_path = os.path.join(output_dir, f"{base_name}_验证报告.pdf")
        report_generator.generate_pdf_report(result, pdf_path)
        logger.info(f"PDF报告已生成: {pdf_path}")
        
        # Excel报告
        excel_path = os.path.join(output_dir, f"{base_name}_验证报告.xlsx")
        report_generator.generate_excel_report(result, excel_path)
        logger.info(f"Excel报告已生成: {excel_path}")
        
        # 文本报告
        txt_path = os.path.join(output_dir, f"{base_name}_验证报告.txt")
        report_generator.generate_text_report(result, txt_path)
        logger.info(f"文本报告已生成: {txt_path}")
        
        # DXF导出
        dxf_path = os.path.join(output_dir, f"{base_name}_验证结果.dxf")
        dxf_exporter.export_points(result, dxf_path)
        logger.info(f"DXF文件已生成: {dxf_path}")
        
        # 输出验证结果摘要
        print("\n" + "="*60)
        print("验证结果摘要")
        print("="*60)
        print(f"文件: {result.file_name}")
        print(f"总点数: {result.total_points}")
        print(f"有效点数: {result.valid_points}")
        print(f"错误数: {result.error_count}")
        print(f"警告数: {result.warning_count}")
        print(f"验证结论: {'通过' if result.is_valid() else '未通过'}")
        
        if result.errors:
            print("\n问题列表:")
            for error in result.errors:
                print(f"  [{error.level.value}] {error.error_type}: {error.message}")
        
        print("="*60)
        
        return result
        
    except SurveyValidationError as e:
        logger.error(f"验证失败: {e}")
        raise
    except Exception as e:
        logger.error(f"未知错误: {e}")
        raise


def validate_batch_files(file_paths: List[str],
                         survey_level: str = "一级",
                         coord_bounds: Optional[Tuple] = None,
                         output_dir: str = "./output"):
    """
    批量验证多个文件
    
    Args:
        file_paths: 数据文件路径列表
        survey_level: 测量等级
        coord_bounds: 坐标边界
        output_dir: 输出目录
        
    Returns:
        验证结果列表
    """
    logger = logging.getLogger(__name__)
    logger.info(f"开始批量验证，共 {len(file_paths)} 个文件")
    
    results = []
    success_count = 0
    fail_count = 0
    
    for i, file_path in enumerate(file_paths, 1):
        logger.info(f"[{i}/{len(file_paths)}] 处理: {file_path}")
        
        try:
            result = validate_single_file(file_path, survey_level, coord_bounds, output_dir)
            results.append(result)
            success_count += 1
        except Exception as e:
            logger.error(f"文件验证失败 {file_path}: {e}")
            fail_count += 1
            continue
    
    # 生成批量验证汇总报告
    if results:
        generate_batch_summary(results, output_dir)
    
    print("\n" + "="*60)
    print("批量验证完成")
    print("="*60)
    print(f"成功: {success_count} 个文件")
    print(f"失败: {fail_count} 个文件")
    print(f"输出目录: {output_dir}")
    print("="*60)
    
    return results


def generate_batch_summary(results, output_dir: str):
    """生成批量验证汇总报告"""
    logger = logging.getLogger(__name__)
    
    summary_data = []
    for result in results:
        summary_data.append({
            "文件名": result.file_name,
            "总点数": result.total_points,
            "有效点数": result.valid_points,
            "错误数": result.error_count,
            "警告数": result.warning_count,
            "验证结果": "通过" if result.is_valid() else "未通过",
            "严重错误": "有" if result.has_critical_errors() else "无"
        })
    
    # 保存为JSON
    summary_path = os.path.join(output_dir, "批量验证汇总.json")
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)
    
    logger.info(f"批量验证汇总已保存: {summary_path}")
    
    # 生成对比DXF
    try:
        dxf_exporter = DXFExporter()
        comparison_path = os.path.join(output_dir, "批量验证对比.dxf")
        dxf_exporter.export_comparison(results, comparison_path)
        logger.info(f"对比DXF已生成: {comparison_path}")
    except Exception as e:
        logger.warning(f"对比DXF生成失败: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="土木工程测量数据验证工具 - 符合GB 50026-2020规范",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 验证单个文件
  python main.py data.txt
  
  # 批量验证
  python main.py data1.txt data2.csv data3.dat
  
  # 指定测量等级和坐标范围
  python main.py data.txt --level 二级 --x-min 1000 --x-max 2000 --y-min 1000 --y-max 2000
  
  # 指定输出目录
  python main.py data.txt --output ./reports
        """
    )
    
    parser.add_argument(
        "files",
        nargs="+",
        help="测量数据文件路径（支持多个文件）"
    )
    
    parser.add_argument(
        "--level",
        choices=["一级", "二级"],
        default="一级",
        help="测量等级（默认: 一级）"
    )
    
    parser.add_argument(
        "--x-min",
        type=float,
        default=None,
        help="X坐标最小值"
    )
    
    parser.add_argument(
        "--x-max",
        type=float,
        default=None,
        help="X坐标最大值"
    )
    
    parser.add_argument(
        "--y-min",
        type=float,
        default=None,
        help="Y坐标最小值"
    )
    
    parser.add_argument(
        "--y-max",
        type=float,
        default=None,
        help="Y坐标最大值"
    )
    
    parser.add_argument(
        "--output",
        "-o",
        default="./output",
        help="输出目录（默认: ./output）"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别（默认: INFO）"
    )
    
    parser.add_argument(
        "--log-file",
        default=None,
        help="日志文件路径"
    )
    
    parser.add_argument(
        "--web",
        action="store_true",
        help="启动Web界面"
    )
    
    args = parser.parse_args()
    
    # 设置日志
    logger = setup_logging(args.log_level, args.log_file)
    
    # 启动Web界面
    if args.web:
        logger.info("启动Web界面...")
        import subprocess
        import sys
        web_app_path = Path(__file__).parent / "web" / "app.py"
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(web_app_path)])
        return
    
    # 处理坐标边界
    coord_bounds = None
    if args.x_min is not None and args.x_max is not None and \
       args.y_min is not None and args.y_max is not None:
        coord_bounds = (args.x_min, args.x_max, args.y_min, args.y_max)
    
    # 验证文件
    if len(args.files) == 1:
        # 单个文件
        validate_single_file(
            args.files[0],
            survey_level=args.level,
            coord_bounds=coord_bounds,
            output_dir=args.output
        )
    else:
        # 批量验证
        validate_batch_files(
            args.files,
            survey_level=args.level,
            coord_bounds=coord_bounds,
            output_dir=args.output
        )


if __name__ == "__main__":
    main()
