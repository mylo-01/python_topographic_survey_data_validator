import pandas as pd
import os
from datetime import datetime
import tempfile


class ReportGenerator:
    def __init__(self):
        pass
    
    def generate_html_report(self, validation_result, file_name="测量数据验证报告"):
        """生成HTML格式验证报告"""
        summary = validation_result['summary']
        results = validation_result['results']
        df = validation_result['data']
        
        errors = [r for r in results if r['level'] == 'error']
        warnings = [r for r in results if r['level'] == 'warning']
        infos = [r for r in results if r['level'] == 'info']
        
        status_color = {
            '合格': '#28a745',
            '有警告': '#ffc107',
            '不合格': '#dc3545'
        }.get(summary['overall_status'], '#6c757d')
        
        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>{file_name}</title>
            <style>
                body {{ font-family: 'Microsoft YaHei', sans-serif; margin: 20px; }}
                .header {{ text-align: center; margin-bottom: 30px; }}
                .status-badge {{ 
                    padding: 8px 20px; 
                    border-radius: 20px; 
                    color: white; 
                    font-weight: bold;
                    display: inline-block;
                }}
                .summary-box {{ 
                    background: #f8f9fa; 
                    padding: 20px; 
                    border-radius: 8px;
                    margin-bottom: 20px;
                }}
                .result-item {{ 
                    margin: 10px 0; 
                    padding: 15px; 
                    border-radius: 5px;
                    border-left: 4px solid;
                }}
                .error {{ border-color: #dc3545; background: #f8d7da; }}
                .warning {{ border-color: #ffc107; background: #fff3cd; }}
                .info {{ border-color: #17a2b8; background: #d1ecf1; }}
                table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
                th, td {{ border: 1px solid #dee2e6; padding: 8px; text-align: left; }}
                th {{ background: #e9ecef; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>土木工程测量数据验证报告</h1>
                <p>依据标准: {summary['standard']} 《工程测量规范》</p>
                <p>生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                <div class="status-badge" style="background-color: {status_color};">
                    总体结论: {summary['overall_status']}
                </div>
            </div>
            
            <div class="summary-box">
                <h3>数据概览</h3>
                <p>总点数: {summary['total_points']} | 有效点数: {summary['valid_points']}</p>
                <p>错误数: {summary['error_count']} | 警告数: {summary['warning_count']} | 提示数: {summary['info_count']}</p>
            </div>
            
            <h3>验证结果详情</h3>
        """
        
        for result in sorted(results, key=lambda x: {'error': 0, 'warning': 1, 'info': 2}[x['level']]):
            level_class = result['level']
            level_name = {'error': '错误', 'warning': '警告', 'info': '提示'}[result['level']]
            
            points_str = ', '.join(result['point_ids'][:5])
            if len(result['point_ids']) > 5:
                points_str += f' 等{len(result["point_ids"])}个'
            
            limit_str = f" (限差: {result['limit']})" if result['limit'] else ""
            value_str = f" (实测: {result['value']})" if result['value'] is not None else ""
            
            html_content += f"""
            <div class="result-item {level_class}">
                <strong>[{level_name}] {result['rule']}</strong>
                <p>{result['description']}{value_str}{limit_str}</p>
                <p><strong>规范条文:</strong> {result['standard']} 第{result['article']}条</p>
                <p><strong>整改建议:</strong> {result['suggestion']}</p>
                {f'<p><strong>关联点:</strong> {points_str}</p>' if points_str else ''}
            </div>
            """
        
        html_content += f"""
            <h3>有效数据预览</h3>
            <table>
                <tr>
                    <th>点号</th>
                    <th>X坐标</th>
                    <th>Y坐标</th>
                    <th>高程(Z)</th>
                </tr>
        """
        
        for _, row in df.head(20).iterrows():
            html_content += f"""
                <tr>
                    <td>{row['point_id']}</td>
                    <td>{row['x']:.4f}</td>
                    <td>{row['y']:.4f}</td>
                    <td>{row['z']:.4f}</td>
                </tr>
            """
        
        html_content += """
            </table>
            <p style="text-align: center; margin-top: 30px; color: #6c757d;">
                本报告由土木工程测量数据验证系统自动生成
            </p>
        </body>
        </html>
        """
        
        return html_content
    
    def save_html_report(self, validation_result, output_path, file_name="测量数据验证报告"):
        """保存HTML报告到文件"""
        html_content = self.generate_html_report(validation_result, file_name)
        
        if not output_path.endswith('.html'):
            output_path = os.path.join(output_path, f"{file_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html")
        
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path


class DXFExporter:
    def __init__(self):
        pass
    
    def export_to_dxf(self, df, output_path, layer_name="测量点"):
        """导出数据为DXF格式"""
        valid_df = df.dropna(subset=['x', 'y', 'z'])
        
        if len(valid_df) == 0:
            raise ValueError("没有有效的坐标数据可以导出")
        
        dxf_content = self._generate_dxf_content(valid_df, layer_name)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(dxf_content)
        
        return output_path
    
    def _generate_dxf_content(self, df, layer_name):
        """生成DXF文件内容 (ASCII DXF R12格式)"""
        lines = []
        
        lines.append("0")
        lines.append("SECTION")
        lines.append("2")
        lines.append("HEADER")
        lines.append("9")
        lines.append("$INSUNITS")
        lines.append("70")
        lines.append("6")
        lines.append("0")
        lines.append("ENDSEC")
        
        lines.append("0")
        lines.append("SECTION")
        lines.append("2")
        lines.append("TABLES")
        
        lines.append("0")
        lines.append("TABLE")
        lines.append("2")
        lines.append("LAYER")
        lines.append("0")
        lines.append("LAYER")
        lines.append("2")
        lines.append(layer_name)
        lines.append("70")
        lines.append("0")
        lines.append("62")
        lines.append("7")
        lines.append("6")
        lines.append("CONTINUOUS")
        lines.append("0")
        lines.append("ENDTAB")
        
        lines.append("0")
        lines.append("ENDSEC")
        
        lines.append("0")
        lines.append("SECTION")
        lines.append("2")
        lines.append("ENTITIES")
        
        for _, row in df.iterrows():
            x, y, z = row['x'], row['y'], row['z']
            point_id = str(row['point_id'])
            
            lines.append("0")
            lines.append("POINT")
            lines.append("8")
            lines.append(layer_name)
            lines.append("10")
            lines.append(str(x))
            lines.append("20")
            lines.append(str(y))
            lines.append("30")
            lines.append(str(z))
            
            lines.append("0")
            lines.append("TEXT")
            lines.append("8")
            lines.append(layer_name)
            lines.append("10")
            lines.append(str(x + 0.5))
            lines.append("20")
            lines.append(str(y + 0.5))
            lines.append("30")
            lines.append(str(z))
            lines.append("40")
            lines.append("1.0")
            lines.append("1")
            lines.append(point_id)
        
        lines.append("0")
        lines.append("ENDSEC")
        lines.append("0")
        lines.append("EOF")
        
        return "\n".join(lines)


def export_validated_data(df, output_path, format='csv'):
    """导出验证后的有效数据"""
    valid_df = df.dropna(subset=['x', 'y', 'z'])
    
    if format.lower() == 'csv':
        valid_df.to_csv(output_path, index=False, encoding='utf-8-sig')
    elif format.lower() == 'excel' or format.lower() == 'xlsx':
        valid_df.to_excel(output_path, index=False)
    else:
        raise ValueError(f"不支持的导出格式: {format}")
    
    return output_path
