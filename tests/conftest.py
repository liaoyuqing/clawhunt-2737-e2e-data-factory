"""pytest 全局装配：把仓库根加入 sys.path，让 e2e 包可被直接导入。"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
