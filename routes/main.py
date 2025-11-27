import os
from flask import Blueprint, render_template, request, redirect, url_for, flash
from config import BASE_DIR
from utils import get_dir_tree # 导入新函数

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    return redirect(url_for('main.dashboard'))

@bp.route('/dashboard')
def dashboard():
    # 获取完整的侧边栏树
    tree = get_dir_tree(BASE_DIR)
    return render_template('dashboard.html', tree=tree, current_path='')

@bp.route('/add_page')
def add_page():
    """新建文章/导入的独立页面"""
    tree = get_dir_tree(BASE_DIR)
    # 获取所有文件夹列表，供下拉选择父目录
    folders = []
    for root, dirs, files in os.walk(BASE_DIR):
        for d in dirs:
            if not d.startswith('.'):
                full_p = os.path.join(root, d)
                rel_p = os.path.relpath(full_p, BASE_DIR).replace('\\', '/')
                folders.append(rel_p)
    folders.sort()
    
    return render_template('add.html', tree=tree, folders=folders, current_path='add')

@bp.route('/search')
def search():
    query = request.args.get('q', '').strip()
    tree = get_dir_tree(BASE_DIR)
    
    if not query: return redirect(url_for('main.dashboard'))
    
    results = []
    for root, dirs, files in os.walk(BASE_DIR):
        for file in files:
            if file.endswith('.zip') and query.lower() in file.lower():
                rel_path = os.path.relpath(os.path.join(root, file), BASE_DIR).replace('\\', '/')
                parent = os.path.dirname(rel_path)
                results.append({'name': file, 'path': rel_path, 'folder': parent or '根目录', 'type': 'article'})
                
    return render_template('search_result.html', tree=tree, items=results, search_query=query, current_path='search')