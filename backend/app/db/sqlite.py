import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.core.config import get_settings


def get_connection() -> sqlite3.Connection:
    db_path = get_settings().db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    schema_path = Path(__file__).with_name("schema.sql")
    with db_session() as conn:
        conn.executescript(schema_path.read_text(encoding="utf-8"))
        conn.execute(
            """
            INSERT OR IGNORE INTO workflows
            (id, equipment_type, equipment_model, maintenance_level, title, description)
            VALUES
            (1, '摩托车发动机', '通用', '常规检修', '发动机启动困难检修流程',
             '用于发动机启动困难、怠速不稳、点火异常等常见故障的标准化排查。')
            """
        )
        conn.execute("DELETE FROM workflow_steps WHERE workflow_id = 1")
        steps = [
            (1, 1, "安全确认", "关闭点火开关，固定车辆，确认通风良好。", "避免误启动和燃油挥发风险。", "绝缘手套、支架", "电源关闭、车辆固定"),
            (1, 2, "外观检查", "检查线束、油管、进气管和明显漏油漏气位置。", "避免接触高温部件。", "手电筒、擦拭布", "无破损、无松脱、无泄漏"),
            (1, 3, "火花塞检查", "拆检火花塞，观察积碳、电极间隙和跳火情况。", "拆装前清理周边灰尘。", "火花塞套筒、塞尺", "电极颜色正常、间隙合规"),
            (1, 4, "燃油供给检查", "检查油量、油路通畅性、化油器或喷油器供油情况。", "远离明火，及时擦净燃油。", "油压表、清洗剂", "供油连续、无堵塞"),
            (1, 5, "压缩压力检查", "使用压力表检测气缸压缩压力，判断活塞环和气门密封状态。", "测试时保持火花塞高压线安全接地。", "气缸压力表", "压力值在手册允许范围"),
            (1, 6, "复检与记录", "完成维修后试车，记录故障原因、处理措施和复检结果。", "试车区域保持安全距离。", "维修记录单", "故障消除、记录完整"),
        ]
        conn.executemany(
            """
            INSERT OR IGNORE INTO workflow_steps
            (workflow_id, step_no, step_title, step_content, safety_notice, required_tools, check_item)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            steps,
        )
