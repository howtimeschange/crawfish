"""
Data Exporter - 数据导出
"""
import json
import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from .config import get_config
from .models import TaskConfig, TaskOutput

logger = logging.getLogger(__name__)


class DataExporter:
    """数据导出器"""
    
    def __init__(self, data_dir: Path = None):
        self.data_dir = Path(data_dir) if data_dir else get_config().data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
    
    def export(
        self,
        data: list[dict[str, Any]],
        output_config: TaskOutput,
        extra_vars: dict[str, str] = None
    ) -> Path:
        """
        导出数据
        
        Args:
            data: 数据列表
            output_config: 输出配置
            extra_vars: 额外变量用于文件名替换
        """
        # 生成文件名
        filename = self._generate_filename(output_config.filename, extra_vars)
        
        # 根据类型导出
        fmt = output_config.type
        
        if fmt == "json":
            return self._export_json(data, filename, output_config)
        elif fmt == "excel":
            return self._export_excel(data, filename, output_config)
        elif fmt == "csv":
            return self._export_csv(data, filename, output_config)
        elif fmt == "sqlite":
            return self._export_sqlite(data, filename, output_config)
        else:
            raise ValueError(f"Unsupported format: {fmt}")
    
    def _generate_filename(self, template: str, extra_vars: dict = None) -> str:
        """生成文件名"""
        now = datetime.now()
        
        vars_dict = {
            "datetime": now.strftime("%Y%m%d_%H%M%S"),
            "date": now.strftime("%Y%m%d"),
            "time": now.strftime("%H%M%S"),
            "timestamp": str(int(now.timestamp())),
        }
        
        if extra_vars:
            vars_dict.update(extra_vars)
        
        filename = template
        for key, val in vars_dict.items():
            filename = filename.replace(f"{{{key}}}", str(val))
        
        return filename
    
    def _export_json(
        self,
        data: list[dict],
        filename: str,
        config: TaskOutput
    ) -> Path:
        """导出 JSON"""
        path = self.data_dir / f"{filename}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        
        output = {
            "exported_at": datetime.now().isoformat(),
            "count": len(data),
            "data": data
        }
        
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(output, f, ensure_ascii=False, indent=2)
        
        logger.info(f"Exported JSON: {path}")
        return path
    
    def _export_excel(
        self,
        data: list[dict],
        filename: str,
        config: TaskOutput
    ) -> Path:
        """导出 Excel"""
        path = self.data_dir / f"{filename}.xlsx"
        path.parent.mkdir(parents=True, exist_ok=True)
        
        if not data:
            df = pd.DataFrame()
        else:
            df = pd.DataFrame(data)
        
        with pd.ExcelWriter(path, engine='xlsxwriter') as writer:
            sheet_name = config.sheet_name or "Data"
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            
            # 自动调整列宽
            worksheet = writer.sheets[sheet_name]
            for i, col in enumerate(df.columns):
                max_len = max(
                    df[col].astype(str).map(len).max() if len(df) > 0 else 0,
                    len(str(col))
                ) + 2
                worksheet.set_column(i, i, min(max_len, 50))
        
        logger.info(f"Exported Excel: {path}")
        return path
    
    def _export_csv(
        self,
        data: list[dict],
        filename: str,
        config: TaskOutput
    ) -> Path:
        """导出 CSV"""
        path = self.data_dir / f"{filename}.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        
        if not data:
            df = pd.DataFrame()
        else:
            df = pd.DataFrame(data)
        
        df.to_csv(path, index=False, encoding='utf-8-sig')
        
        logger.info(f"Exported CSV: {path}")
        return path
    
    def _export_sqlite(
        self,
        data: list[dict],
        filename: str,
        config: TaskOutput
    ) -> Path:
        """导出 SQLite"""
        path = self.data_dir / f"{filename}.db"
        path.parent.mkdir(parents=True, exist_ok=True)
        
        conn = sqlite3.connect(path)
        
        try:
            if data:
                df = pd.DataFrame(data)
                table_name = config.sheet_name or "data"
                # 清理表名
                table_name = ''.join(c if c.isalnum() else '_' for c in table_name)
                df.to_sql(table_name, conn, if_exists='append', index=False)
            
            # 元数据表
            meta = {
                "exported_at": datetime.now().isoformat(),
                "count": len(data)
            }
            pd.DataFrame([meta]).to_sql('_metadata', conn, if_exists='append', index=False)
        
        finally:
            conn.close()
        
        logger.info(f"Exported SQLite: {path}")
        return path
    
    def list_files(self) -> list[dict]:
        """列出所有数据文件"""
        files = []
        
        for f in self.data_dir.rglob("*"):
            if f.is_file() and not f.name.startswith('.'):
                stat = f.stat()
                files.append({
                    "name": f.name,
                    "path": str(f.relative_to(self.data_dir)),
                    "size": stat.st_size,
                    "modified": stat.st_mtime,
                    "ext": f.suffix.lower()
                })
        
        return sorted(files, key=lambda x: x["modified"], reverse=True)


# 全局实例
_exporter: DataExporter = None


def get_exporter() -> DataExporter:
    """获取导出器"""
    global _exporter
    if _exporter is None:
        _exporter = DataExporter()
    return _exporter
