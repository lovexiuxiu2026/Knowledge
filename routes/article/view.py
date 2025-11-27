import os
from flask import render_template, send_from_directory
from config import BASE_DIR
from utils import get_cache_path, unzip_article, find_main_md_file, get_dir_tree
from . import bp  # 从当前包的 __init__.py 导入 bp

# --- Web 阅读模式 ---
@bp.route('/read/<path:subpath>')
def read_web(subpath):
    zip_path = os.path.join(BASE_DIR, subpath)
    cache_path = get_cache_path(subpath)
    
    unzip_article(zip_path, cache_path)
    md_file = find_main_md_file(cache_path)
    
    content = "> ⚠️ 压缩包内未找到 .md 文件"
    title = os.path.basename(subpath)
    md_rel_dir = "" 
    parent_path = os.path.dirname(subpath).replace('\\', '/')

    if md_file:
        title = os.path.basename(md_file).replace('.md', '')
        try:
            rel_path = os.path.relpath(os.path.dirname(md_file), cache_path)
            md_rel_dir = rel_path.replace('\\', '/')
            if md_rel_dir == '.': md_rel_dir = ""
        except:
            md_rel_dir = ""

        try:
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            try:
                with open(md_file, 'r', encoding='gbk') as f:
                    content = f.read()
            except:
                content = "> ⚠️ 文件编码无法识别。"

    tree = get_dir_tree(BASE_DIR)

    return render_template(
        'read.html', 
        content=content, 
        subpath=subpath, 
        title=title, 
        md_rel_dir=md_rel_dir, 
        parent_path=parent_path,
        tree=tree
    )

# --- 图片资源服务 ---
@bp.route('/assets/<path:subpath>/<path:filename>')
def serve_image(subpath, filename):
    cache_path = get_cache_path(subpath)
    return send_from_directory(cache_path, filename)