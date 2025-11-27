import os
import platform
import subprocess
from flask import render_template, redirect, url_for, flash
from config import BASE_DIR
from utils import get_cache_path, unzip_article, zip_article, find_main_md_file
from . import bp

# --- 调用本地 Typora 编辑 ---
@bp.route('/edit_local/<path:subpath>')
def edit_local(subpath):
    zip_path = os.path.join(BASE_DIR, subpath)
    cache_path = get_cache_path(subpath)
    
    unzip_article(zip_path, cache_path)
    md_file = find_main_md_file(cache_path)
    
    if md_file:
        try:
            if platform.system() == 'Windows':
                os.startfile(md_file)
            elif platform.system() == 'Darwin':
                subprocess.call(('open', md_file))
            else:
                subprocess.call(('xdg-open', md_file))
        except Exception as e:
            flash(f'打开失败: {e}')
    else:
        flash('未找到 .md 文件，无法编辑')
    
    return redirect(url_for('article.sync_page', subpath=subpath))

# --- 同步页面 ---
@bp.route('/sync/<path:subpath>')
def sync_page(subpath):
    return render_template('sync.html', subpath=subpath, title=os.path.basename(subpath))

# --- 执行同步 ---
@bp.route('/do_save_local/<path:subpath>', methods=['POST'])
def do_save_local(subpath):
    zip_article(get_cache_path(subpath), os.path.join(BASE_DIR, subpath))
    flash('✅ 同步成功')
    return redirect(url_for('article.read_web', subpath=subpath))