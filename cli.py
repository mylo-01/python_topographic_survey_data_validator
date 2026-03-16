import argparse
import os
import sys

from data_reader import SurveyDataReader, batch_read_files
from validator import SurveyValidator, batch_validate
from exporter import ReportGenerator, DXFExporter, export_validated_data


def main():
    parser = argparse.ArgumentParser(
        description='土木工程测量数据验证工具 - 依据GB 50026-2020',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(dest='command', help='可用命令')
    
    validate_parser = subparsers.add_parser('validate', help='验证单个文件')
    validate_parser.add_argument('file', help='测量数据文件路径')
    validate_parser.add_argument('-o', '--output', default='output', help='输出目录')
    validate_parser.add_argument('-l', '--level', default='二级', choices=['一级', '二级'], help='测量等级')
    validate_parser.add_argument('--xmin', type=float, help='X坐标最小值')
    validate_parser.add_argument('--xmax', type=float, help='X坐标最大值')
    validate_parser.add_argument('--ymin', type=float, help='Y坐标最小值')
    validate_parser.add_argument('--ymax', type=float, help='Y坐标最大值')
    
    batch_parser = subparsers.add_parser('batch', help='批量验证文件')
    batch_parser.add_argument('files', nargs='+', help='多个测量数据文件')
    batch_parser.add_argument('-o', '--output', default='output', help='输出目录')
    batch_parser.add_argument('-l', '--level', default='二级', choices=['一级', '二级'], help='测量等级')
    
    web_parser = subparsers.add_parser('web', help='启动Web界面')
    
    args = parser.parse_args()
    
    if args.command == 'web':
        import subprocess
        subprocess.run([sys.executable, '-m', 'streamlit', 'run', 'app.py'])
        return
    
    if not args.command:
        parser.print_help()
        return
    
    project_bounds = None
    if hasattr(args, 'xmin') and (args.xmin is not None or args.xmax is not None):
        project_bounds = {
            'x': (args.xmin, args.xmax),
            'y': (args.ymin, args.ymax)
        }
    
    os.makedirs(args.output, exist_ok=True)
    
    if args.command == 'validate':
        print(f"正在验证: {args.file}")
        try:
            reader = SurveyDataReader()
            df = reader.read_file(args.file)
            print(f"✅ 成功读取数据，共 {len(df)} 个点")
            
            validator = SurveyValidator()
            result = validator.validate_all(df, project_bounds, args.level)
            
            print(f"\n📊 验证结果: {result['summary']['overall_status']}")
            print(f"   总点数: {result['summary']['total_points']}")
            print(f"   错误数: {result['summary']['error_count']}")
            print(f"   警告数: {result['summary']['warning_count']}")
            
            base_name = os.path.splitext(os.path.basename(args.file))[0]
            
            report_path = os.path.join(args.output, f"{base_name}_验证报告.html")
            report_gen = ReportGenerator()
            report_gen.save_html_report(result, report_path)
            print(f"📄 报告已保存: {report_path}")
            
            try:
                dxf_path = os.path.join(args.output, f"{base_name}.dxf")
                dxf_exp = DXFExporter()
                dxf_exp.export_to_dxf(df, dxf_path)
                print(f"📐 DXF文件已保存: {dxf_path}")
            except Exception as e:
                print(f"⚠️ DXF导出失败: {str(e)}")
            
            csv_path = os.path.join(args.output, f"{base_name}_有效数据.csv")
            export_validated_data(df, csv_path)
            print(f"📊 有效数据已保存: {csv_path}")
            
        except Exception as e:
            print(f"❌ 验证失败: {str(e)}")
    
    elif args.command == 'batch':
        print(f"正在批量验证 {len(args.files)} 个文件...")
        
        results = []
        for file_path in args.files:
            try:
                reader = SurveyDataReader()
                df = reader.read_file(file_path)
                
                validator = SurveyValidator()
                result = validator.validate_all(df, project_bounds, args.level)
                
                results.append({
                    'file': file_path,
                    'success': True,
                    'status': result['summary']['overall_status']
                })
                print(f"✅ {os.path.basename(file_path)}: {result['summary']['overall_status']}")
                
            except Exception as e:
                results.append({
                    'file': file_path,
                    'success': False,
                    'error': str(e)
                })
                print(f"❌ {os.path.basename(file_path)}: 失败 - {str(e)}")
        
        success = sum(1 for r in results if r['success'])
        print(f"\n📊 批量处理完成: {success}/{len(results)} 成功")


if __name__ == '__main__':
    main()
