import os
import shutil
import atexit
from flask import Flask
from config import CACHE_DIR, SECRET_KEY
from routes.main import bp as main_bp
# 这里导入的是 routes.article 包，它会自动加载 __init__.py 中的 bp
from routes.article import bp as article_bp

app = Flask(__name__)
app.secret_key = SECRET_KEY

app.register_blueprint(main_bp)
app.register_blueprint(article_bp)

def cleanup():
    if os.path.exists(CACHE_DIR):
        try: shutil.rmtree(CACHE_DIR)
        except: pass
atexit.register(cleanup)

if __name__ == '__main__':
    # 记得保持 use_reloader=False 避免Windows下重启死循环
    app.run(debug=True, port=5000)