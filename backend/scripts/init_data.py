"""
Init data seed script.
Usage: docker compose run --rm backend python scripts/init_data.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ.setdefault("PYTHONPATH", "/app")

from app.database import SessionLocal, engine, Base
from app.models.user import User, UserRole, UserStatus
from app.models.server import Server, ServerStatus
from app.models.system_config import SystemConfig
from app.models.image_template import ImageTemplate
from app.utils.security import hash_password


def init():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        admin = db.query(User).filter(User.username == "admin").first()
        if admin is None:
            admin = User(
                username="admin",
                password_hash=hash_password("changeme"),
                real_name="\u7cfb\u7edf\u7ba1\u7406\u5458",
                email="admin@example.com",
                purpose="\u7cfb\u7edf\u7ba1\u7406\u5458",
                status=UserStatus.APPROVED,
                role=UserRole.ADMIN,
                port_ssh=10022,
                port_jupyter=18888,
            )
            db.add(admin)
            db.commit()
            print("[OK] Admin account created: admin / changeme")
            print("     Please change the admin password immediately!")
        else:
            print("[SKIP] Admin account already exists")

        configs = [
            SystemConfig(key="file_transfer_cpu", value="1"),
            SystemConfig(key="file_transfer_memory", value="1073741824"),
        ]
        for config in configs:
            existing = db.query(SystemConfig).filter(SystemConfig.key == config.key).first()
            if existing is None:
                db.add(config)
                print(f"[OK] System config {config.key}={config.value} created")
            else:
                print(f"[SKIP] System config {config.key} already exists")

        templates = [
            ImageTemplate(name="Ubuntu 22.04", lxd_alias="ubuntu:22.04", description="Ubuntu 22.04 LTS"),
            ImageTemplate(name="Ubuntu 24.04", lxd_alias="ubuntu:24.04", description="Ubuntu 24.04 LTS"),
        ]
        for template in templates:
            existing = db.query(ImageTemplate).filter(ImageTemplate.lxd_alias == template.lxd_alias).first()
            if existing is None:
                db.add(template)
                print(f"[OK] Image template {template.name} created")
            else:
                print(f"[SKIP] Image template {template.lxd_alias} already exists")

        mgmt_server = db.query(Server).filter(Server.is_management_server == True).first()
        if mgmt_server is None:
            mgmt_server = Server(
                name="\u7ba1\u7406\u670d\u52a1\u5668",
                host="127.0.0.1",
                agent_port=9100,
                agent_token="your-agent-token-here",
                cpu_total=32,
                memory_total=68719476736,
                cpu_reserve=0.3,
                memory_reserve=0.3,
                status=ServerStatus.OFFLINE,
                is_management_server=True,
            )
            db.add(mgmt_server)
            db.commit()
            db.refresh(mgmt_server)
            print(f"[OK] Management server registered (ID={mgmt_server.id})")
            print(f"     Set agent config.yaml server_id to {mgmt_server.id}")
        else:
            print(f"[SKIP] Management server already registered (ID={mgmt_server.id})")

        db.commit()
        print("\n[DONE] Init data seed script completed")

    except Exception as e:
        print(f"[ERROR] {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    init()