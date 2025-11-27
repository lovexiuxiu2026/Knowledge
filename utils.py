import os
import shutil
import zipfile
from config import CACHE_DIR

def get_cache_path(subpath):
    """生成唯一的缓存路径"""
    safe_name = subpath.replace('/', '_').replace('\\', '_').replace('.zip', '')
    return os.path.join(CACHE_DIR, safe_name)

def unzip_article(zip_path, cache_path):
    """解压 Zip 到缓存"""
    if os.path.exists(cache_path):
        try: shutil.rmtree(cache_path)
        except: pass
    os.makedirs(cache_path, exist_ok=True)
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            zf.extractall(cache_path)
    except Exception as e:
        print(f"解压失败: {e}")

def zip_article(cache_path, zip_path):
    """将缓存打包回 Zip"""
    try:
        temp_zip = zip_path + ".tmp"
        with zipfile.ZipFile(temp_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root, dirs, files in os.walk(cache_path):
                for file in files:
                    abs_file = os.path.join(root, file)
                    rel_path = os.path.relpath(abs_file, cache_path)
                    zf.write(abs_file, rel_path)
        if os.path.exists(zip_path): os.remove(zip_path)
        os.rename(temp_zip, zip_path)
    except Exception as e:
        print(f"压缩失败: {e}")
        if os.path.exists(temp_zip): os.remove(temp_zip)

def find_main_md_file(root_dir):
    """寻找主要的 .md 文件"""
    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if not d.startswith('.') and not d.startswith('__')]
        for file in files:
            if file.lower().endswith('.md') and not file.startswith('.'):
                return os.path.join(root, file)
    return None

def has_md_recursive(root_path):
    """深度检查是否存在 md"""
    for root, dirs, files in os.walk(root_path):
        dirs[:] = [d for d in dirs if not d.startswith('.') and not d.startswith('__')]
        for file in files:
            if file.lower().endswith('.md') and not file.startswith('.'):
                return True
    return False

def process_smart_import(upload_zip_path, target_dir):
    """智能导入逻辑"""
    temp_extract = os.path.join(CACHE_DIR, 'import_temp_' + str(os.urandom(4).hex()))
    os.makedirs(temp_extract, exist_ok=True)
    msg = ""
    imported_count = 0
    
    try:
        with zipfile.ZipFile(upload_zip_path, 'r') as zf:
            zf.extractall(temp_extract)
        
        items = [i for i in os.listdir(temp_extract) if not i.startswith('.') and not i.startswith('__')]
        
        for item in items:
            item_path = os.path.join(temp_extract, item)
            # 情况 A: Zip
            if os.path.isfile(item_path) and item.lower().endswith('.zip'):
                shutil.move(item_path, os.path.join(target_dir, item))
                imported_count += 1
            # 情况 B: 文件夹 (递归检查)
            elif os.path.isdir(item_path):
                if has_md_recursive(item_path):
                    dest_zip_path = os.path.join(target_dir, item + '.zip')
                    if os.path.exists(dest_zip_path):
                        import time
                        dest_zip_path = os.path.join(target_dir, f"{item}_{int(time.time())}.zip")
                    zip_article(item_path, dest_zip_path)
                    imported_count += 1

        if imported_count > 0:
            msg = f"成功拆分并导入 {imported_count} 个文章包"
        else:
            filename = os.path.basename(upload_zip_path)
            shutil.move(upload_zip_path, os.path.join(target_dir, filename))
            msg = "导入成功 (单文章模式)"

    except Exception as e:
        msg = f"导入出错: {str(e)}"
    finally:
        if os.path.exists(temp_extract):
            try: shutil.rmtree(temp_extract)
            except: pass
    return msg

def get_dir_tree(start_path, relative_root=''):
    """
    递归扫描目录树，生成嵌套字典结构供侧边栏使用
    """
    tree = []
    try:
        with os.scandir(start_path) as it:
            # 排序：文件夹在前，文件在后
            entries = sorted(list(it), key=lambda e: (not e.is_dir(), e.name.lower()))
            
            for entry in entries:
                if entry.name.startswith('.') or entry.name.startswith('__'):
                    continue
                
                rel_path = os.path.join(relative_root, entry.name).replace('\\', '/')
                
                node = {
                    'name': entry.name,
                    'path': rel_path,
                    'type': 'folder' if entry.is_dir() else 'article',
                    'children': []
                }
                
                if entry.is_dir():
                    node['children'] = get_dir_tree(entry.path, rel_path)
                    tree.append(node)
                elif entry.name.endswith('.zip'):
                    tree.append(node)
    except Exception:
        pass
    return tree