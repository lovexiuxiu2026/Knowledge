import os
import shutil
import platform
import subprocess
from flask import Blueprint, render_template, request, redirect, url_for, flash, send_from_directory, jsonify
from werkzeug.utils import secure_filename
from config import BASE_DIR, CACHE_DIR
from utils import get_cache_path, unzip_article, zip_article, find_main_md_file, process_smart_import, get_dir_tree

bp = Blueprint('article', __name__)

# ... [read_web, edit_local, sync_page, do_save_local, serve_image 保持不变] ...
# 为了节省篇幅，这里省略了上面这几个读取/编辑的函数，请保留原来的代码
# ... (请保留 read_web 到 serve_image 的代码) ...

# -------------------------------------------------------------
# 下面是本次重点修改/新增的接口
# -------------------------------------------------------------

@bp.route('/read/<path:subpath>')
def read_web(subpath):
    # ... (保持原样，参考上一版) ...
    # 只需要确保最后 return render_template 时传入了 tree=get_dir_tree(BASE_DIR)
    # 这里为了完整性，建议直接复用上一版的 read_web 代码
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
        except: md_rel_dir = ""
        try:
            with open(md_file, 'r', encoding='utf-8') as f: content = f.read()
        except UnicodeDecodeError:
            try: with open(md_file, 'r', encoding='gbk') as f: content = f.read()
            except: pass
    tree = get_dir_tree(BASE_DIR)
    return render_template('read.html', content=content, subpath=subpath, title=title, md_rel_dir=md_rel_dir, parent_path=parent_path, tree=tree)

# ... (edit_local, sync_page, do_save_local, serve_image, create_folder, create_article, import_zip 保持不变) ...
# 请务必保留它们

@bp.route('/edit_local/<path:subpath>')
def edit_local(subpath):
    # (保持原样)
    zip_path = os.path.join(BASE_DIR, subpath)
    cache_path = get_cache_path(subpath)
    unzip_article(zip_path, cache_path)
    md_file = find_main_md_file(cache_path)
    if md_file:
        try:
            if platform.system() == 'Windows': os.startfile(md_file)
            elif platform.system() == 'Darwin': subprocess.call(('open', md_file))
            else: subprocess.call(('xdg-open', md_file))
        except Exception as e: flash(f'打开失败: {e}')
    else: flash('未找到 .md 文件')
    return redirect(url_for('article.sync_page', subpath=subpath))

@bp.route('/sync/<path:subpath>')
def sync_page(subpath):
    return render_template('sync.html', subpath=subpath, title=os.path.basename(subpath))

@bp.route('/do_save_local/<path:subpath>', methods=['POST'])
def do_save_local(subpath):
    zip_article(get_cache_path(subpath), os.path.join(BASE_DIR, subpath))
    flash('✅ 同步成功')
    return redirect(url_for('article.read_web', subpath=subpath))

@bp.route('/assets/<path:subpath>/<path:filename>')
def serve_image(subpath, filename):
    return send_from_directory(get_cache_path(subpath), filename)

@bp.route('/create_folder', methods=['POST'])
def create_folder():
    try: os.makedirs(os.path.join(BASE_DIR, request.form.get('parent_path', ''), request.form.get('folder_name')), exist_ok=True)
    except: pass
    return redirect(request.referrer)

@bp.route('/create_article', methods=['POST'])
def create_article():
    name = secure_filename(request.form.get('article_name'))
    parent = request.form.get('parent_path', '')
    if name:
        if not name.endswith('.zip'): name += '.zip'
        zip_path = os.path.join(BASE_DIR, parent, name)
        temp = os.path.join(CACHE_DIR, 'tmp_init_' + os.urandom(4).hex())
        os.makedirs(os.path.join(temp, 'images'), exist_ok=True)
        with open(os.path.join(temp, name.replace('.zip', '.md')), 'w', encoding='utf-8') as f: f.write(f"# {name[:-4]}")
        zip_article(temp, zip_path)
        shutil.rmtree(temp)
    return redirect(url_for('article.read_web', subpath=os.path.join(parent, name).replace('\\', '/')))

@bp.route('/import_zip', methods=['POST'])
def import_zip():
    f = request.files.get('file')
    if f and f.filename.endswith('.zip'):
        t = os.path.join(CACHE_DIR, 'upload_' + secure_filename(f.filename))
        f.save(t)
        msg = process_smart_import(t, os.path.join(BASE_DIR, request.form.get('parent_path', '')))
        if os.path.exists(t): os.remove(t)
        flash(msg)
    return redirect(request.referrer)

# --- 核心修改 1: 批量移动 ---
@bp.route('/move_item', methods=['POST'])
def move_item():
    """
    支持批量移动
    接收 JSON: { "source_paths": ["A/1.zip", "A/2.zip"], "target_folder": "B" }
    """
    data = request.get_json()
    # 兼容单选和多选
    source_paths = data.get('source_paths', [])
    if 'source_path' in data: # 兼容旧代码
        source_paths.append(data['source_path'])
        
    target_folder = data.get('target_folder')
    abs_target_dir = os.path.join(BASE_DIR, target_folder) if target_folder else BASE_DIR

    if not os.path.exists(abs_target_dir):
        return {"success": False, "msg": "目标目录不存在"}, 404

    success_count = 0
    errors = []

    for src_rel in source_paths:
        abs_src = os.path.join(BASE_DIR, src_rel)
        if not os.path.exists(abs_src):
            continue
            
        # 防止父移入子
        if os.path.isdir(abs_src) and os.path.abspath(abs_target_dir).startswith(os.path.abspath(abs_src)):
            errors.append(f"{src_rel}: 不能移动到子目录")
            continue

        try:
            item_name = os.path.basename(abs_src)
            abs_final = os.path.join(abs_target_dir, item_name)
            
            # 如果源和目标一样，跳过
            if os.path.abspath(abs_src) == os.path.abspath(abs_final):
                continue
                
            if os.path.exists(abs_final):
                # 简单处理重名：加时间戳
                import time
                name, ext = os.path.splitext(item_name)
                abs_final = os.path.join(abs_target_dir, f"{name}_{int(time.time())}{ext}")

            shutil.move(abs_src, abs_final)
            success_count += 1
        except Exception as e:
            errors.append(f"{src_rel}: {str(e)}")

    if success_count > 0:
        return {"success": True, "msg": f"成功移动 {success_count} 个项目"}
    else:
        return {"success": False, "msg": "移动失败: " + "; ".join(errors)}

# --- 核心修改 2: 删除目录逻辑 ---
@bp.route('/delete/<path:subpath>')
def delete(subpath):
    path = os.path.join(BASE_DIR, subpath)
    
    if os.path.exists(path):
        # 1. 如果是目录
        if os.path.isdir(path):
            try:
                # 遍历目录下的所有内容
                for item in os.listdir(path):
                    item_path = os.path.join(path, item)
                    # 只要是 Zip 文章，就移动到根目录 (BASE_DIR)
                    if os.path.isfile(item_path) and item.lower().endswith('.zip'):
                        target_path = os.path.join(BASE_DIR, item)
                        # 防止根目录有重名
                        if os.path.exists(target_path):
                            import time
                            name, ext = os.path.splitext(item)
                            target_path = os.path.join(BASE_DIR, f"{name}_rescue_{int(time.time())}{ext}")
                        shutil.move(item_path, target_path)
                
                # 移完文件后，删除剩下的文件夹 (包含里面的子文件夹和其他非zip文件)
                shutil.rmtree(path)
                flash(f'目录已删除，其中的文章已移动到根目录')
            except Exception as e:
                flash(f'删除目录失败: {str(e)}')
                
        # 2. 如果是单文件，直接删除
        else:
            os.remove(path)
            flash('文章已删除')
            
    # 返回 dashboard
    return redirect(url_for('main.dashboard'))