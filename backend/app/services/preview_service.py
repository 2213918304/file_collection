"""
文件预览服务 - 将各种格式转换为可预览的格式
"""
import os
import json
import zipfile
import tempfile
from io import BytesIO

def preview_office_docx(file_path: str) -> tuple:
    """将 docx 转换为 HTML"""
    try:
        import mammoth
        with open(file_path, 'rb') as f:
            result = mammoth.convert_to_html(f)
            html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; line-height: 1.6; }}
img {{ max-width: 100%; }}
table {{ border-collapse: collapse; width: 100%; }}
td, th {{ border: 1px solid #ddd; padding: 8px; }}
</style>
</head>
<body>{result.value}</body>
</html>"""
            return html.encode('utf-8'), 'text/html'
    except Exception as e:
        return f"预览失败: {str(e)}".encode('utf-8'), 'text/plain'

def preview_office_doc(file_path: str) -> tuple:
    """将 doc 转换为 HTML (使用 antiword 或返回提示)"""
    try:
        # 尝试使用 python-docx 读取（部分 doc 文件可能兼容）
        import mammoth
        with open(file_path, 'rb') as f:
            result = mammoth.convert_to_html(f)
            html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; line-height: 1.6; }}
</style>
</head>
<body>{result.value}</body>
</html>"""
            return html.encode('utf-8'), 'text/html'
    except:
        return create_unsupported_html("DOC 格式暂不支持在线预览，请下载后查看"), 'text/html'

def preview_office_xlsx(file_path: str) -> tuple:
    """将 xlsx 转换为 HTML"""
    try:
        import openpyxl
        wb = openpyxl.load_workbook(file_path, data_only=True)
        
        html_parts = ["""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; }
.sheet-tabs { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
.sheet-tab { padding: 8px 16px; background: #f0f0f0; border-radius: 4px; cursor: pointer; }
.sheet-tab.active { background: #165DFF; color: white; }
.sheet-content { display: none; }
.sheet-content.active { display: block; }
table { border-collapse: collapse; width: 100%; margin-bottom: 20px; }
td, th { border: 1px solid #ddd; padding: 8px; text-align: left; min-width: 80px; }
th { background: #f5f5f5; font-weight: 500; }
tr:nth-child(even) { background: #fafafa; }
.sheet-name { font-size: 14px; font-weight: 500; margin-bottom: 12px; color: #333; }
</style>
</head>
<body>
<div class="sheet-tabs">"""]
        
        # 生成标签
        for i, sheet_name in enumerate(wb.sheetnames):
            active = 'active' if i == 0 else ''
            html_parts.append(f'<div class="sheet-tab {active}" onclick="showSheet({i})">{sheet_name}</div>')
        
        html_parts.append('</div>')
        
        # 生成每个工作表的内容
        for i, sheet_name in enumerate(wb.sheetnames):
            ws = wb[sheet_name]
            active = 'active' if i == 0 else ''
            html_parts.append(f'<div class="sheet-content {active}" id="sheet-{i}">')
            html_parts.append(f'<div class="sheet-name">{sheet_name}</div>')
            html_parts.append('<table><thead><tr><th></th>')
            
            # 列标题 (A, B, C...)
            max_col = min(ws.max_column or 1, 50)  # 限制最大列数
            for col in range(1, max_col + 1):
                html_parts.append(f'<th>{openpyxl.utils.get_column_letter(col)}</th>')
            html_parts.append('</tr></thead><tbody>')
            
            # 数据行
            max_row = min(ws.max_row or 1, 200)  # 限制最大行数
            for row in range(1, max_row + 1):
                html_parts.append(f'<tr><th>{row}</th>')
                for col in range(1, max_col + 1):
                    cell = ws.cell(row=row, column=col)
                    value = cell.value if cell.value is not None else ''
                    html_parts.append(f'<td>{value}</td>')
                html_parts.append('</tr>')
            
            html_parts.append('</tbody></table></div>')
        
        html_parts.append("""
<script>
function showSheet(index) {
    document.querySelectorAll('.sheet-tab').forEach((t, i) => t.classList.toggle('active', i === index));
    document.querySelectorAll('.sheet-content').forEach((c, i) => c.classList.toggle('active', i === index));
}
</script>
</body></html>""")
        
        return ''.join(html_parts).encode('utf-8'), 'text/html'
    except Exception as e:
        return f"预览失败: {str(e)}".encode('utf-8'), 'text/plain'

def preview_office_xls(file_path: str) -> tuple:
    """将 xls 转换为 HTML"""
    try:
        import xlrd
        wb = xlrd.open_workbook(file_path)
        
        html_parts = ["""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; }
table { border-collapse: collapse; width: 100%; }
td, th { border: 1px solid #ddd; padding: 8px; }
th { background: #f5f5f5; }
</style>
</head>
<body>"""]
        
        for sheet in wb.sheets():
            html_parts.append(f'<h3>{sheet.name}</h3><table>')
            for row_idx in range(min(sheet.nrows, 200)):
                html_parts.append('<tr>')
                for col_idx in range(min(sheet.ncols, 50)):
                    cell = sheet.cell(row_idx, col_idx)
                    html_parts.append(f'<td>{cell.value}</td>')
                html_parts.append('</tr>')
            html_parts.append('</table>')
        
        html_parts.append('</body></html>')
        return ''.join(html_parts).encode('utf-8'), 'text/html'
    except Exception as e:
        return create_unsupported_html(f"XLS 预览失败: {str(e)}"), 'text/html'


def preview_office_pptx(file_path: str) -> tuple:
    """将 pptx 转换为 HTML"""
    try:
        from pptx import Presentation
        from pptx.util import Emu
        
        prs = Presentation(file_path)
        
        html_parts = ["""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; background: #f5f5f5; }
.slide-nav { display: flex; gap: 8px; margin-bottom: 16px; flex-wrap: wrap; }
.slide-nav-item { padding: 6px 12px; background: #fff; border: 1px solid #ddd; border-radius: 4px; cursor: pointer; }
.slide-nav-item.active { background: #165DFF; color: white; border-color: #165DFF; }
.slide { background: white; padding: 40px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); min-height: 400px; display: none; }
.slide.active { display: block; }
.slide-title { font-size: 24px; font-weight: bold; margin-bottom: 20px; color: #333; }
.slide-content { font-size: 16px; line-height: 1.8; }
.slide-content p { margin: 8px 0; }
.slide-number { font-size: 12px; color: #999; margin-bottom: 10px; }
</style>
</head>
<body>
<div class="slide-nav">"""]
        
        # 导航
        for i in range(len(prs.slides)):
            active = 'active' if i == 0 else ''
            html_parts.append(f'<div class="slide-nav-item {active}" onclick="showSlide({i})">第 {i+1} 页</div>')
        
        html_parts.append('</div>')
        
        # 幻灯片内容
        for i, slide in enumerate(prs.slides):
            active = 'active' if i == 0 else ''
            html_parts.append(f'<div class="slide {active}" id="slide-{i}">')
            html_parts.append(f'<div class="slide-number">第 {i+1} 页 / 共 {len(prs.slides)} 页</div>')
            
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    # 判断是否是标题
                    if shape.shape_type == 14 or (hasattr(shape, 'is_placeholder') and shape.placeholder_format and shape.placeholder_format.type == 1):
                        html_parts.append(f'<div class="slide-title">{shape.text}</div>')
                    else:
                        text = shape.text.replace('\n', '<br>')
                        html_parts.append(f'<div class="slide-content"><p>{text}</p></div>')
            
            html_parts.append('</div>')
        
        html_parts.append("""
<script>
function showSlide(index) {
    document.querySelectorAll('.slide-nav-item').forEach((t, i) => t.classList.toggle('active', i === index));
    document.querySelectorAll('.slide').forEach((s, i) => s.classList.toggle('active', i === index));
}
</script>
</body></html>""")
        
        return ''.join(html_parts).encode('utf-8'), 'text/html'
    except Exception as e:
        return f"预览失败: {str(e)}".encode('utf-8'), 'text/plain'

def preview_office_ppt(file_path: str) -> tuple:
    """PPT 格式提示"""
    return create_unsupported_html("PPT 格式（旧版）暂不支持在线预览，请下载后查看或转换为 PPTX 格式"), 'text/html'

def preview_archive(file_path: str, filename: str) -> tuple:
    """预览压缩包内容列表"""
    ext = os.path.splitext(filename)[1].lower()
    files_info = []
    
    try:
        if ext == '.zip':
            with zipfile.ZipFile(file_path, 'r') as zf:
                for info in zf.infolist():
                    if not info.is_dir():
                        files_info.append({
                            'name': info.filename,
                            'size': info.file_size,
                            'compressed': info.compress_size
                        })
        elif ext == '.rar':
            try:
                import rarfile
                with rarfile.RarFile(file_path, 'r') as rf:
                    for info in rf.infolist():
                        if not info.is_dir():
                            files_info.append({
                                'name': info.filename,
                                'size': info.file_size,
                                'compressed': info.compress_size
                            })
            except ImportError:
                return create_unsupported_html("RAR 格式需要安装 rarfile 库"), 'text/html'
        elif ext == '.7z':
            try:
                import py7zr
                with py7zr.SevenZipFile(file_path, 'r') as szf:
                    for name, bio in szf.readall().items():
                        files_info.append({
                            'name': name,
                            'size': len(bio.getvalue()) if bio else 0,
                            'compressed': 0
                        })
            except ImportError:
                return create_unsupported_html("7Z 格式需要安装 py7zr 库"), 'text/html'
        else:
            return create_unsupported_html(f"不支持的压缩格式: {ext}"), 'text/html'
    except Exception as e:
        return create_unsupported_html(f"解析压缩包失败: {str(e)}"), 'text/html'
    
    # 生成 HTML
    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px; }}
.header {{ display: flex; align-items: center; gap: 12px; margin-bottom: 20px; padding-bottom: 16px; border-bottom: 1px solid #eee; }}
.header svg {{ width: 32px; height: 32px; color: #165DFF; }}
.header-info h2 {{ margin: 0; font-size: 16px; }}
.header-info p {{ margin: 4px 0 0; font-size: 12px; color: #666; }}
.file-list {{ }}
.file-item {{ display: flex; align-items: center; padding: 10px 12px; border-bottom: 1px solid #f0f0f0; }}
.file-item:hover {{ background: #f9f9f9; }}
.file-icon {{ margin-right: 10px; color: #999; }}
.file-name {{ flex: 1; font-size: 13px; word-break: break-all; }}
.file-size {{ font-size: 12px; color: #999; }}
</style>
</head>
<body>
<div class="header">
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"></path>
</svg>
<div class="header-info">
<h2>{filename}</h2>
<p>共 {len(files_info)} 个文件</p>
</div>
</div>
<div class="file-list">"""
    
    for f in files_info[:100]:  # 限制显示100个文件
        size_str = format_size(f['size'])
        html += f"""<div class="file-item">
<span class="file-icon">📄</span>
<span class="file-name">{f['name']}</span>
<span class="file-size">{size_str}</span>
</div>"""
    
    if len(files_info) > 100:
        html += f'<div class="file-item" style="color:#999;">... 还有 {len(files_info) - 100} 个文件</div>'
    
    html += '</div></body></html>'
    return html.encode('utf-8'), 'text/html'

def format_size(size: int) -> str:
    """格式化文件大小"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.1f} {unit}" if unit != 'B' else f"{size} {unit}"
        size /= 1024
    return f"{size:.1f} TB"

def create_unsupported_html(message: str) -> bytes:
    """创建不支持预览的提示页面"""
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; 
       display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0;
       background: #f5f5f5; }}
.message {{ text-align: center; padding: 40px; background: white; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
.icon {{ font-size: 48px; margin-bottom: 16px; }}
.text {{ color: #666; font-size: 14px; }}
</style>
</head>
<body>
<div class="message">
<div class="icon">📄</div>
<div class="text">{message}</div>
</div>
</body>
</html>""".encode('utf-8')

def get_preview(file_path: str, filename: str) -> tuple:
    """
    获取文件预览内容
    返回: (content_bytes, mimetype)
    """
    ext = os.path.splitext(filename)[1].lower()
    
    # Office 文件
    if ext == '.docx':
        return preview_office_docx(file_path)
    elif ext == '.doc':
        return preview_office_doc(file_path)
    elif ext == '.xlsx':
        return preview_office_xlsx(file_path)
    elif ext == '.xls':
        return preview_office_xls(file_path)
    elif ext == '.pptx':
        return preview_office_pptx(file_path)
    elif ext == '.ppt':
        return preview_office_ppt(file_path)
    
    # 压缩包
    elif ext in ['.zip', '.rar', '.7z']:
        return preview_archive(file_path, filename)
    
    # 其他格式返回 None，使用原始文件
    return None, None
