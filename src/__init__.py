"""Kiểm tra tín hiệu rủi ro tĩnh trước khi mở ví mô phỏng."""

import os
import tempfile
from pathlib import Path

# SHAP nhập matplotlib; cache nằm ở thư mục tạm có quyền ghi trên máy chủ.
os.environ.setdefault(
    "MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "preflight-matplotlib")
)
