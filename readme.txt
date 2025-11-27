1. 文件结构检查
请确保你的目录结构如下：
code
Text
KnowledgeBase/
│
├── config.py           # 1. 配置文件
├── utils.py            # 2. 工具函数文件
├── app.py              # 3. 启动入口文件
│
├── routes/             # 4. 路由文件夹
│   ├── __init__.py     # (新建一个空文件即可)
│   ├── main.py         # 5. 主路由 (浏览/搜索)
│   └── article.py      # 6. 文章路由 (阅读/编辑/操作)
│
└── templates/          # 7. 前端模板文件夹
    ├── index.html
    ├── read.html
    └── sync.html