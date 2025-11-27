import os
import tempfile

# 获取当前项目根目录
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

# 数据存储目录 (Zip文件存放处)
BASE_DIR = os.path.join(ROOT_DIR, 'data')

# ----------------------------------------------------------------------
# 【关键】将缓存目录移至系统临时文件夹，避免 Flask 自动重启导致的死循环
# Windows 下通常是 C:\Users\用户名\AppData\Local\Temp\KnowledgeBase_Cache
# ----------------------------------------------------------------------
CACHE_DIR = os.path.join(tempfile.gettempdir(), 'KnowledgeBase_Cache')

# 密钥
SECRET_KEY = 'your_secret_key_here'

# 自动创建目录
for d in [BASE_DIR, CACHE_DIR]:
    if not os.path.exists(d):
        os.makedirs(d)