from flask import Blueprint

# 1. 创建蓝图对象
bp = Blueprint('article', __name__)

# 2. 导入子模块 (让路由生效)
# 注意：必须放在创建 bp 之后，否则会循环导入
from . import view, edit, manage