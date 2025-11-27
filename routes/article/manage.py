import os
import shutil
from flask import request, redirect, url_for, flash
from werkzeug.utils import secure_filename
from config import BASE_DIR, CACHE_DIR
from utils import zip_article, process_smart_import
from . import bp

# --- 创建文件夹 ---
@bp.route('/create_folder', methods=['POST'])
def create_folder():
    try:
        folder_name = secure_filename(request.form.get('folder_name'))
        parent_path = request.form.get('parent_path', '')
        if folder_name:
            os.makedirs(os.path.join(BASE_DIR, parent_path, folder_name), exist_ok=True)
    except Exception:
        pass
    return redirect(request.referrer)

# --- 创建文章 ---
@bp.route('/create_article', methods=['POST'])
def create_article():
    name = secure_filename(request.form.get('article_name'))
    parent = request.form.get('parent_path', '')
    if name:
        if not name.endswith('.zip'): name += '.zip'
        zip_path = os.path.join(BASE_DIR, parent, name)
        
        temp = os.path.join(CACHE_DIR, 'tmp_init_' + os.urandom(4).hex())
        os.makedirs(os.path.join(temp, 'images'), exist_ok=True)
        
        md_name = name.rsplit('.', 1)[0] + '.md'
        with open(os.path.join(temp, md_name), 'w', encoding='utf-8') as f:
            f.write(f"# {md_name[:-3]}\n\n开始您的创作...")
        
        zip_article(temp, zip_path)
        shutil.rmtree(temp)
    return redirect(url_for('article.read_web', subpath=os.path.join(parent, name).replace('\\', '/')))

# --- 导入 Zip ---
@bp.route('/import_zip', methods=['POST'])
def import_zip():
    file = request.files.get('file')
    parent_path = request.form.get('parent_path', '')
    
    if file and file.filename.endswith('.zip'):
        temp_upload_path = os.path.join(CACHE_DIR, 'upload_' + secure_filename(file.filename))
        file.save(temp_upload_path)
        
        msg = process_smart_import(temp_upload_path, os.path.join(BASE_DIR, parent_path))
        
        if os.path.exists(temp_upload_path):
            os.remove(temp_upload_path)
        flash(msg)
    else:
        flash('请上传 .zip 文件')
    return redirect(request.referrer)

# --- 移动项目 (含批量) ---
@bp.route('/move_item', methods=['POST'])
def move_item():
    data = request.get_json()
    source_paths = data.get('source_paths', [])
    if 'source_path' in data: 
        source_paths.append(data['source_path'])
        
    target_folder = data.get('target_folder')
    abs_target_dir = os.path.join(BASE_DIR, target_folder) if target_folder else BASE_DIR

    if not os.path.exists(abs_target_dir):
        return {"success": False, "msg": "目标目录不存在"}, 404

    success_count = 0
    errors = []

    for src_rel in source_paths:
        abs_src = os.path.join(BASE_DIR, src_rel)
        if not os.path.exists(abs_src): continue
            
        if os.path.isdir(abs_src) and os.path.abspath(abs_target_dir).startswith(os.path.abspath(abs_src)):
            errors.append(f"{src_rel}: 不能移动到子目录")
            continue

        try:
            item_name = os.path.basename(abs_src)
            abs_final = os.path.join(abs_target_dir, item_name)
            
            if os.path.abspath(abs_src) == os.path.abspath(abs_final): continue
                
            if os.path.exists(abs_final):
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

# --- 删除 (含目录保护逻辑) ---
@bp.route('/delete/<path:subpath>')
def delete(subpath):
    path = os.path.join(BASE_DIR, subpath)
    
    if os.path.exists(path):
        if os.path.isdir(path):
            try:
                for item in os.listdir(path):
                    item_path = os.path.join(path, item)
                    if os.path.isfile(item_path) and item.lower().endswith('.zip'):
                        target_path = os.path.join(BASE_DIR, item)
                        if os.path.exists(target_path):
                            import time
                            name, ext = os.path.splitext(item)
                            target_path = os.path.join(BASE_DIR, f"{name}_rescue_{int(time.time())}{ext}")
                        shutil.move(item_path, target_path)
                shutil.rmtree(path)
                flash(f'目录已删除，内容已移至根目录')
            except Exception as e:
                flash(f'删除失败: {str(e)}')
        else:
            os.remove(path)
            flash('已删除')
            
    return redirect(url_for('main.dashboard'))