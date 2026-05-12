import httpx
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.container import Container, ContainerStatus, ContainerMode
from app.models.server import Server, ServerStatus
from app.models.image_template import ImageTemplate
from app.models.operation_log import OperationLog
from app.models.user import User
from app.schemas.container import ContainerCreate, ContainerStartRequest, ContainerSwitchModeRequest, ContainerAdjustResourcesRequest, ContainerCopyRequest, ContainerMigrateRequest
from app.schemas.server import ContainerResourceInfo
from app.config import settings


def check_server_access(db: Session, user_id: int, server_id: int) -> Server:
    from app.models.user_server import user_servers
    link = db.query(user_servers).filter(
        user_servers.c.user_id == user_id,
        user_servers.c.server_id == server_id,
    ).first()
    if link is None:
        raise ValueError("您没有该服务器的访问权限")
    server = db.query(Server).filter(Server.id == server_id).first()
    if server is None:
        raise ValueError("服务器不存在")
    return server


def create_container(db: Session, user_id: int, data: ContainerCreate, client_ip: str | None = None) -> Container:
    server = check_server_access(db, user_id, data.server_id)
    existing = db.query(Container).filter(
        Container.user_id == user_id,
        Container.server_id == data.server_id,
    ).first()
    if existing:
        raise ValueError("您在该服务器上已有容器")

    if not server.hostname:
        raise ValueError("服务器未配置主机名")

    template = db.query(ImageTemplate).filter(ImageTemplate.id == data.image_template_id).first()
    if template is None or not template.is_active:
        raise ValueError("镜像模板不存在或不可用")

    template_server_ids = [s.id for s in template.servers]
    if template_server_ids and data.server_id not in template_server_ids:
        raise ValueError("该镜像模板在所选服务器上不可用")

    user = db.query(User).filter(User.id == user_id).first()

    container_name = f"{user.username}-{server.hostname}"

    container = Container(
        user_id=user_id,
        server_id=data.server_id,
        container_name=container_name,
        display_name=data.display_name,
        image=template.lxd_alias,
        status=ContainerStatus.CREATING,
        mode=ContainerMode.STOPPED,
        cpu_limit=0,
        memory_limit=0,
    )
    db.add(container)
    log = OperationLog(
        user_id=user_id,
        action="create_container",
        target_type="container",
        target_id=0,
        detail={"server_id": data.server_id, "image": template.lxd_alias},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(container)
    return container


def start_container(db: Session, container_id: int, user_id: int, data: ContainerStartRequest, client_ip: str | None = None) -> Container:
    container = db.query(Container).filter(Container.id == container_id).first()
    if container is None:
        raise ValueError("容器不存在")
    if container.user_id != user_id:
        raise ValueError("无权操作此容器")
    if container.status != ContainerStatus.STOPPED:
        raise ValueError("容器当前状态不允许启动")

    locked_server = db.query(Server).filter(
        Server.id == container.server_id
    ).with_for_update().first()

    allocated_cpu = db.query(func.coalesce(func.sum(Container.cpu_limit), 0)).filter(
        Container.server_id == container.server_id,
        Container.status == ContainerStatus.RUNNING,
    ).scalar()

    allocated_memory = db.query(func.coalesce(func.sum(Container.memory_limit), 0)).filter(
        Container.server_id == container.server_id,
        Container.status == ContainerStatus.RUNNING,
    ).scalar()

    cpu_allocatable = locked_server.cpu_total - locked_server.cpu_reserve
    memory_allocatable = locked_server.memory_total - locked_server.memory_reserve

    if allocated_cpu + data.cpu_limit > cpu_allocatable:
        raise ValueError(f"CPU资源不足，当前可用: {cpu_allocatable - allocated_cpu} 核")
    if allocated_memory + data.memory_limit > memory_allocatable:
        raise ValueError(f"内存资源不足，当前可用: {memory_allocatable - allocated_memory} 字节")

    container.status = ContainerStatus.RUNNING
    container.mode = data.mode if data.mode else ContainerMode.COMPUTE
    container.cpu_limit = data.cpu_limit
    container.memory_limit = data.memory_limit
    container.started_at = datetime.now(timezone.utc)

    log = OperationLog(
        user_id=user_id,
        action="start_container",
        target_type="container",
        target_id=container.id,
        detail={"cpu_limit": data.cpu_limit, "memory_limit": data.memory_limit},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(container)
    return container


def stop_container(db: Session, container_id: int, user_id: int, client_ip: str | None = None) -> Container:
    container = db.query(Container).filter(Container.id == container_id).first()
    if container is None:
        raise ValueError("容器不存在")
    if container.user_id != user_id:
        raise ValueError("无权操作此容器")
    if container.status != ContainerStatus.RUNNING:
        raise ValueError("容器当前状态不允许停止")

    container.status = ContainerStatus.STOPPED
    container.mode = ContainerMode.STOPPED
    container.stopped_at = datetime.now(timezone.utc)

    log = OperationLog(
        user_id=user_id,
        action="stop_container",
        target_type="container",
        target_id=container.id,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(container)
    return container


def switch_mode(db: Session, container_id: int, user_id: int, data: ContainerSwitchModeRequest, client_ip: str | None = None) -> Container:
    container = db.query(Container).filter(Container.id == container_id).first()
    if container is None:
        raise ValueError("容器不存在")
    if container.user_id != user_id:
        raise ValueError("无权操作此容器")
    if container.status != ContainerStatus.RUNNING:
        raise ValueError("容器必须处于运行状态才能切换模式")

    if data.mode == ContainerMode.FILE_TRANSFER:
        from app.models.system_config import SystemConfig
        ft_cpu_config = db.query(SystemConfig).filter(SystemConfig.key == "file_transfer_cpu").first()
        ft_mem_config = db.query(SystemConfig).filter(SystemConfig.key == "file_transfer_memory").first()
        if ft_cpu_config is None or ft_mem_config is None:
            raise ValueError("文件传输模式资源未配置")
        ft_cpu = float(ft_cpu_config.value)
        ft_memory = int(ft_mem_config.value)

        locked_server = db.query(Server).filter(
            Server.id == container.server_id
        ).with_for_update().first()

        allocated_cpu = db.query(func.coalesce(func.sum(Container.cpu_limit), 0)).filter(
            Container.server_id == container.server_id,
            Container.status == ContainerStatus.RUNNING,
            Container.id != container.id,
        ).scalar()

        allocated_memory = db.query(func.coalesce(func.sum(Container.memory_limit), 0)).filter(
            Container.server_id == container.server_id,
            Container.status == ContainerStatus.RUNNING,
            Container.id != container.id,
        ).scalar()

        cpu_allocatable = locked_server.cpu_total - locked_server.cpu_reserve
        memory_allocatable = locked_server.memory_total - locked_server.memory_reserve

        if allocated_cpu + ft_cpu > cpu_allocatable:
            raise ValueError(f"CPU资源不足，文件传输模式需要 {ft_cpu} 核，当前可用: {cpu_allocatable - allocated_cpu} 核")
        if allocated_memory + ft_memory > memory_allocatable:
            raise ValueError(f"内存资源不足，文件传输模式需要 {ft_memory} 字节，当前可用: {memory_allocatable - allocated_memory} 字节")

        container.mode = ContainerMode.FILE_TRANSFER
        container.cpu_limit = ft_cpu
        container.memory_limit = ft_memory
    elif data.mode == ContainerMode.COMPUTE:
        if data.cpu_limit is None or data.memory_limit is None:
            raise ValueError("切换到计算模式需要指定CPU和内存")

        locked_server = db.query(Server).filter(
            Server.id == container.server_id
        ).with_for_update().first()

        allocated_cpu = db.query(func.coalesce(func.sum(Container.cpu_limit), 0)).filter(
            Container.server_id == container.server_id,
            Container.status == ContainerStatus.RUNNING,
            Container.id != container.id,
        ).scalar()

        allocated_memory = db.query(func.coalesce(func.sum(Container.memory_limit), 0)).filter(
            Container.server_id == container.server_id,
            Container.status == ContainerStatus.RUNNING,
            Container.id != container.id,
        ).scalar()

        cpu_allocatable = locked_server.cpu_total - locked_server.cpu_reserve
        memory_allocatable = locked_server.memory_total - locked_server.memory_reserve

        if allocated_cpu + data.cpu_limit > cpu_allocatable:
            raise ValueError(f"CPU资源不足，当前可用: {cpu_allocatable - allocated_cpu} 核")
        if allocated_memory + data.memory_limit > memory_allocatable:
            raise ValueError(f"内存资源不足，当前可用: {memory_allocatable - allocated_memory} 字节")

        container.mode = ContainerMode.COMPUTE
        container.cpu_limit = data.cpu_limit
        container.memory_limit = data.memory_limit
    else:
        raise ValueError("无效的模式")

    log = OperationLog(
        user_id=user_id,
        action="switch_mode",
        target_type="container",
        target_id=container.id,
        detail={"mode": data.mode.value, "cpu_limit": container.cpu_limit, "memory_limit": container.memory_limit},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(container)
    return container


def adjust_container_resources(db: Session, container_id: int, user_id: int, data: ContainerAdjustResourcesRequest, client_ip: str | None = None) -> Container:
    container = db.query(Container).filter(Container.id == container_id).first()
    if container is None:
        raise ValueError("容器不存在")
    if container.user_id != user_id:
        raise ValueError("无权操作此容器")
    if container.status != ContainerStatus.RUNNING:
        raise ValueError("容器必须处于运行状态才能调整资源")
    if container.mode != ContainerMode.COMPUTE:
        raise ValueError("只有计算模式才能调整资源")

    locked_server = db.query(Server).filter(
        Server.id == container.server_id
    ).with_for_update().first()

    allocated_cpu = db.query(func.coalesce(func.sum(Container.cpu_limit), 0)).filter(
        Container.server_id == container.server_id,
        Container.status == ContainerStatus.RUNNING,
        Container.id != container.id,
    ).scalar()

    allocated_memory = db.query(func.coalesce(func.sum(Container.memory_limit), 0)).filter(
        Container.server_id == container.server_id,
        Container.status == ContainerStatus.RUNNING,
        Container.id != container.id,
    ).scalar()

    cpu_allocatable = locked_server.cpu_total - locked_server.cpu_reserve
    memory_allocatable = locked_server.memory_total - locked_server.memory_reserve

    if allocated_cpu + data.cpu_limit > cpu_allocatable:
        raise ValueError(f"CPU资源不足，当前可用: {cpu_allocatable - allocated_cpu} 核")
    if allocated_memory + data.memory_limit > memory_allocatable:
        raise ValueError(f"内存资源不足，当前可用: {memory_allocatable - allocated_memory} 字节")

    container.cpu_limit = data.cpu_limit
    container.memory_limit = data.memory_limit

    log = OperationLog(
        user_id=user_id,
        action="adjust_resources",
        target_type="container",
        target_id=container.id,
        detail={"cpu_limit": data.cpu_limit, "memory_limit": data.memory_limit},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(container)
    return container


def delete_container(db: Session, container_id: int, user_id: int, client_ip: str | None = None) -> Container:
    container = db.query(Container).filter(Container.id == container_id).first()
    if container is None:
        raise ValueError("容器不存在")
    if container.user_id != user_id:
        raise ValueError("无权操作此容器")

    if container.status == ContainerStatus.RUNNING:
        container.status = ContainerStatus.STOPPED
        container.mode = ContainerMode.STOPPED
        container.stopped_at = datetime.now(timezone.utc)

    container.status = ContainerStatus.DELETING

    log = OperationLog(
        user_id=user_id,
        action="delete_container",
        target_type="container",
        target_id=container.id,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(container)
    return container


def get_user_containers(db: Session, user_id: int) -> list[Container]:
    return db.query(Container).filter(Container.user_id == user_id).order_by(Container.server_id, Container.id).all()


def get_container_by_id(db: Session, container_id: int) -> Container | None:
    return db.query(Container).filter(Container.id == container_id).first()


def get_all_containers(db: Session) -> list[Container]:
    return db.query(Container).order_by(Container.server_id, Container.id).all()


def force_stop_container(db: Session, container_id: int, admin_id: int, client_ip: str | None = None) -> Container:
    container = db.query(Container).filter(Container.id == container_id).first()
    if container is None:
        raise ValueError("容器不存在")
    if container.status != ContainerStatus.RUNNING:
        raise ValueError("容器不在运行状态")

    container.status = ContainerStatus.STOPPED
    container.mode = ContainerMode.STOPPED
    container.stopped_at = datetime.now(timezone.utc)

    log = OperationLog(
        user_id=admin_id,
        action="force_stop_container",
        target_type="container",
        target_id=container.id,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(container)
    return container


def force_delete_container(db: Session, container_id: int, admin_id: int, client_ip: str | None = None) -> Container:
    container = db.query(Container).filter(Container.id == container_id).first()
    if container is None:
        raise ValueError("容器不存在")

    if container.status == ContainerStatus.RUNNING:
        container.status = ContainerStatus.STOPPED
        container.mode = ContainerMode.STOPPED

    container.status = ContainerStatus.DELETING

    log = OperationLog(
        user_id=admin_id,
        action="force_delete_container",
        target_type="container",
        target_id=container.id,
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(container)
    return container


def copy_container(db: Session, user_id: int, source_container_id: int, data: "ContainerCopyRequest", client_ip: str | None = None) -> Container:
    source = db.query(Container).filter(
        Container.id == source_container_id,
        Container.user_id == user_id,
    ).first()
    if source is None:
        raise ValueError("源容器不存在")
    if source.status != ContainerStatus.STOPPED:
        raise ValueError("只有已停止的容器才能复制")
    if source.server_id == data.target_server_id:
        raise ValueError("目标服务器不能与源服务器相同")

    existing = db.query(Container).filter(
        Container.user_id == user_id,
        Container.server_id == data.target_server_id,
    ).first()
    if existing:
        raise ValueError("您在该目标服务器上已有容器，无法复制")

    target_server = check_server_access(db, user_id, data.target_server_id)

    source_server = db.query(Server).filter(Server.id == source.server_id).first()

    user = db.query(User).filter(User.id == user_id).first()
    target_hostname = target_server.hostname or f"server{target_server.id}"
    new_name = f"{user.username}-{target_hostname}"

    target = Container(
        user_id=user_id,
        server_id=data.target_server_id,
        container_name=new_name,
        display_name=data.display_name or f"Copy of {source.display_name or source.container_name}",
        image=source.image,
        status=ContainerStatus.COPYING,
        mode=ContainerMode.STOPPED,
        cpu_limit=source.cpu_limit,
        memory_limit=source.memory_limit,
    )
    db.add(target)

    source.status = ContainerStatus.COPYING

    log = OperationLog(
        user_id=user_id,
        action="copy_container",
        target_type="container",
        target_id=source.id,
        detail={"source_server_id": source.server_id, "target_server_id": data.target_server_id},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(target)
    db.refresh(source)
    return target


def migrate_container(db: Session, user_id: int, source_container_id: int, data: "ContainerMigrateRequest", client_ip: str | None = None) -> tuple[Container, Container]:
    source = db.query(Container).filter(
        Container.id == source_container_id,
        Container.user_id == user_id,
    ).first()
    if source is None:
        raise ValueError("源容器不存在")
    if source.status != ContainerStatus.STOPPED:
        raise ValueError("只有已停止的容器才能迁移")
    if source.server_id == data.target_server_id:
        raise ValueError("目标服务器不能与源服务器相同")

    existing = db.query(Container).filter(
        Container.user_id == user_id,
        Container.server_id == data.target_server_id,
    ).first()
    if existing:
        raise ValueError("您在该目标服务器上已有容器，无法迁移")

    target_server = check_server_access(db, user_id, data.target_server_id)

    user = db.query(User).filter(User.id == user_id).first()
    target_hostname = target_server.hostname or f"server{target_server.id}"
    new_name = f"{user.username}-{target_hostname}"

    source.status = ContainerStatus.MIGRATING

    target = Container(
        user_id=user_id,
        server_id=data.target_server_id,
        container_name=new_name,
        display_name=data.display_name or source.display_name or source.container_name,
        image=source.image,
        status=ContainerStatus.MIGRATING,
        mode=ContainerMode.STOPPED,
        cpu_limit=source.cpu_limit,
        memory_limit=source.memory_limit,
    )
    db.add(target)

    log = OperationLog(
        user_id=user_id,
        action="migrate_container",
        target_type="container",
        target_id=source.id,
        detail={"source_server_id": source.server_id, "target_server_id": data.target_server_id},
        ip_address=client_ip,
    )
    db.add(log)
    db.commit()
    db.refresh(source)
    db.refresh(target)
    return source, target