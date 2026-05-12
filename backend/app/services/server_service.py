from sqlalchemy.orm import Session

from app.models.server import Server, ServerStatus
from app.models.operation_log import OperationLog
from app.schemas.server import ServerCreate, ServerUpdate, ServerStatusUpdate


def create_server(db: Session, data: ServerCreate, admin_id: int, client_ip: str | None = None) -> Server:
    server = Server(
        name=data.name,
        host=data.host,
        agent_port=data.agent_port,
        agent_token=data.agent_token,
        cpu_total=data.cpu_total,
        memory_total=data.memory_total,
        cpu_reserve=data.cpu_reserve,
        memory_reserve=data.memory_reserve,
        port_range_start=data.port_range_start,
        port_range_end=data.port_range_end,
        is_management_server=data.is_management_server,
        status=ServerStatus.OFFLINE,
    )
    db.add(server)
    log = OperationLog(
        user_id=admin_id,
        action="create_server",
        target_type="server",
        target_id=0,
        detail={"name": data.name, "host": data.host},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(server)
    return server


def update_server(db: Session, server_id: int, data: ServerUpdate, admin_id: int, client_ip: str | None = None) -> Server:
    server = db.query(Server).filter(Server.id == server_id).first()
    if server is None:
        raise ValueError("服务器不存在")
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(server, key, value)
    log = OperationLog(
        user_id=admin_id,
        action="update_server",
        target_type="server",
        target_id=server_id,
        detail=update_data,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(server)
    return server


def update_server_status(db: Session, server_id: int, data: ServerStatusUpdate, admin_id: int, client_ip: str | None = None) -> Server:
    server = db.query(Server).filter(Server.id == server_id).first()
    if server is None:
        raise ValueError("服务器不存在")
    server.status = data.status
    log = OperationLog(
        user_id=admin_id,
        action="update_server_status",
        target_type="server",
        target_id=server_id,
        detail={"status": data.status.value},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(server)
    return server


def get_all_servers(db: Session) -> list[Server]:
    return db.query(Server).order_by(Server.id).all()


def get_server_by_id(db: Session, server_id: int) -> Server | None:
    return db.query(Server).filter(Server.id == server_id).first()


def get_accessible_servers(db: Session, user_id: int) -> list[Server]:
    user = db.query(Server).join(
        "user_servers", Server.id == "user_servers.c.server_id"
    ).filter(
        "user_servers.c.user_id" == user_id
    ).all()
    from app.models.user import User
    from app.models.user_server import user_servers
    accessible_ids = db.query(user_servers.c.server_id).filter(
        user_servers.c.user_id == user_id
    ).all()
    accessible_ids = [row[0] for row in accessible_ids]
    return db.query(Server).filter(Server.id.in_(accessible_ids)).order_by(Server.id).all()