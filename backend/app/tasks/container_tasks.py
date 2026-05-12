import logging
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app
from app.database import SessionLocal
from app.models.container import Container, ContainerStatus, ContainerMode
from app.models.server import Server
from app.models.user import User
from app.services.agent_client import AgentClient
from app.services.redis_pubsub import publish_event

logger = logging.getLogger(__name__)


def _get_agent_client(container: Container, db) -> AgentClient:
    server = db.query(Server).filter(Server.id == container.server_id).first()
    return AgentClient(
        host=server.host,
        port=server.agent_port,
        token=server.agent_token,
    )


def _get_user_ports(user_id: int, db) -> dict:
    user = db.query(User).filter(User.id == user_id).first()
    return {
        "ssh_port": user.port_ssh,
        "jupyter_port": user.port_jupyter,
    }


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def task_create_container(self, container_id: int):
    db = SessionLocal()
    try:
        container = db.query(Container).filter(Container.id == container_id).first()
        if container is None:
            logger.error(f"Container {container_id} not found")
            return
        if container.status != ContainerStatus.CREATING:
            logger.info(f"Container {container_id} is not in creating state, skipping")
            return

        server = db.query(Server).filter(Server.id == container.server_id).first()
        ports = _get_user_ports(container.user_id, db)
        client = AgentClient(
            host=server.host,
            port=server.agent_port,
            token=server.agent_token,
        )

        import asyncio
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                client.create_container(
                    name=container.container_name,
                    image=container.image,
                    user_ssh_port=ports["ssh_port"],
                    user_jupyter_port=ports["jupyter_port"],
                    image_remote=server.image_remote,
                )
            )
        finally:
            loop.close()

        if result.get("status") == "adopted":
            logger.info(f"Container {container_id} adopted existing LXD container {container.container_name}")

        container.status = ContainerStatus.STOPPED
        container.mode = ContainerMode.STOPPED
        db.commit()
        logger.info(f"Container {container_id} created successfully")
        publish_event("container:status_changed", {"id": container_id, "status": "stopped", "mode": "stopped"})

    except Exception as exc:
        logger.error(f"Failed to create container {container_id}: {exc}")
        db.rollback()
        container = db.query(Container).filter(Container.id == container_id).first()
        if container:
            container.status = ContainerStatus.ERROR
            container.error_message = str(exc)
            db.commit()
            publish_event("container:status_changed", {"id": container_id, "status": "error", "error_message": str(exc)})
        db.close()
        return
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def task_start_container(self, container_id: int):
    db = SessionLocal()
    try:
        container = db.query(Container).filter(Container.id == container_id).first()
        if container is None:
            logger.error(f"Container {container_id} not found")
            return
        if container.status != ContainerStatus.RUNNING:
            logger.info(f"Container {container_id} is not in running state (DB), may have been rolled back")
            return

        ports = _get_user_ports(container.user_id, db)
        client = _get_agent_client(container, db)

        import asyncio
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                client.start_container(
                    name=container.container_name,
                    cpu_limit=container.cpu_limit,
                    memory_limit=container.memory_limit,
                    user_ssh_port=ports["ssh_port"],
                    user_jupyter_port=ports["jupyter_port"],
                )
            )
        finally:
            loop.close()

        if container.mode == ContainerMode.FILE_TRANSFER:
            client2 = _get_agent_client(container, db)
            loop2 = asyncio.new_event_loop()
            try:
                loop2.run_until_complete(
                    client2.switch_mode(
                        name=container.container_name,
                        mode="file_transfer",
                        cpu_limit=container.cpu_limit,
                        memory_limit=container.memory_limit,
                    )
                )
            finally:
                loop2.close()

        logger.info(f"Container {container_id} started successfully on agent (mode={container.mode.value})")
        publish_event("container:status_changed", {"id": container_id, "status": "running", "mode": container.mode.value})

    except Exception as exc:
        logger.error(f"Failed to start container {container_id}: {exc}")
        db.rollback()
        container = db.query(Container).filter(Container.id == container_id).first()
        if container and container.status == ContainerStatus.RUNNING:
            container.status = ContainerStatus.STOPPED
            container.mode = ContainerMode.STOPPED
            container.error_message = f"Agent start failed: {exc}"
            db.commit()
            publish_event("container:status_changed", {"id": container_id, "status": "stopped", "error_message": f"Agent start failed: {exc}"})
        db.close()
        return
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def task_stop_container(self, container_id: int):
    db = SessionLocal()
    try:
        container = db.query(Container).filter(Container.id == container_id).first()
        if container is None:
            logger.error(f"Container {container_id} not found")
            return

        client = _get_agent_client(container, db)

        import asyncio
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                client.stop_container(name=container.container_name)
            )
        finally:
            loop.close()

        logger.info(f"Container {container_id} stopped on agent")
        publish_event("container:status_changed", {"id": container_id, "status": "stopped"})

    except Exception as exc:
        logger.error(f"Failed to stop container {container_id} on agent: {exc}")
        raise self.retry(exc=exc)
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def task_switch_mode(self, container_id: int):
    db = SessionLocal()
    try:
        container = db.query(Container).filter(Container.id == container_id).first()
        if container is None:
            logger.error(f"Container {container_id} not found")
            return

        previous_mode = container.mode
        previous_cpu = container.cpu_limit
        previous_memory = container.memory_limit

        client = _get_agent_client(container, db)

        import asyncio
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                client.switch_mode(
                    name=container.container_name,
                    mode=container.mode.value,
                    cpu_limit=container.cpu_limit,
                    memory_limit=container.memory_limit,
                )
            )
        finally:
            loop.close()

        logger.info(f"Container {container_id} switched to {container.mode.value} on agent")
        publish_event("container:status_changed", {"id": container_id, "status": "running", "mode": container.mode.value})

    except Exception as exc:
        logger.error(f"Failed to switch mode for container {container_id}: {exc}")
        container = db.query(Container).filter(Container.id == container_id).first()
        if container:
            container.mode = previous_mode
            container.cpu_limit = previous_cpu
            container.memory_limit = previous_memory
            db.commit()
            publish_event("container:status_changed", {"id": container_id, "status": "running", "mode": previous_mode.value, "error_message": f"Mode switch failed: {exc}"})
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def task_adjust_resources(self, container_id: int):
    db = SessionLocal()
    try:
        container = db.query(Container).filter(Container.id == container_id).first()
        if container is None:
            logger.error(f"Container {container_id} not found")
            return

        previous_cpu = container.cpu_limit
        previous_memory = container.memory_limit

        client = _get_agent_client(container, db)

        import asyncio
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                client.switch_mode(
                    name=container.container_name,
                    mode=container.mode.value,
                    cpu_limit=container.cpu_limit,
                    memory_limit=container.memory_limit,
                )
            )
        finally:
            loop.close()

        logger.info(f"Container {container_id} resources adjusted: cpu={container.cpu_limit}, memory={container.memory_limit}")
        publish_event("container:status_changed", {"id": container_id, "status": "running", "mode": container.mode.value})

    except Exception as exc:
        logger.error(f"Failed to adjust resources for container {container_id}: {exc}")
        container = db.query(Container).filter(Container.id == container_id).first()
        if container:
            container.cpu_limit = previous_cpu
            container.memory_limit = previous_memory
            db.commit()
            publish_event("container:status_changed", {"id": container_id, "status": "running", "error_message": f"Resource adjust failed: {exc}"})
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def task_delete_container(self, container_id: int):
    db = SessionLocal()
    try:
        container = db.query(Container).filter(Container.id == container_id).first()
        if container is None:
            logger.error(f"Container {container_id} not found")
            return

        ports = _get_user_ports(container.user_id, db)
        client = _get_agent_client(container, db)

        import asyncio
        loop = asyncio.new_event_loop()
        try:
            result = loop.run_until_complete(
                client.delete_container(
                    name=container.container_name,
                    user_ssh_port=ports["ssh_port"],
                    user_jupyter_port=ports["jupyter_port"],
                )
            )
        except (ConnectionError, TimeoutError) as exc:
            logger.warning(f"Agent unreachable for container {container_id}, deleting from DB only: {exc}")
        except RuntimeError as exc:
            err_msg = str(exc)
            if "not found" in err_msg.lower() or "Instance not found" in err_msg:
                logger.warning(f"Container {container.container_name} not found on agent, deleting from DB only")
            else:
                raise
        finally:
            loop.close()

        db.delete(container)
        db.commit()
        logger.info(f"Container {container_id} deleted successfully")
        publish_event("container:deleted", {"id": container_id})

    except Exception as exc:
        logger.error(f"Failed to delete container {container_id}: {exc}")
        db.rollback()
        container = db.query(Container).filter(Container.id == container_id).first()
        if container:
            container.status = ContainerStatus.ERROR
            container.error_message = f"Agent delete failed: {exc}"
            db.commit()
            publish_event("container:status_changed", {"id": container_id, "status": "error", "error_message": f"Agent delete failed: {exc}"})
        raise self.retry(exc=exc)
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def task_force_stop_container(self, container_id: int):
    return task_stop_container.apply_async(args=[container_id])


@celery_app.task(bind=True, max_retries=3, default_retry_delay=5)
def task_force_delete_container(self, container_id: int):
    return task_delete_container.apply_async(args=[container_id])


@celery_app.task(bind=True, max_retries=2, default_retry_delay=10)
def task_restart_container(self, container_id: int):
    db = SessionLocal()
    try:
        container = db.query(Container).filter(Container.id == container_id).first()
        if container is None:
            logger.error(f"Container {container_id} not found")
            return
        if container.status != ContainerStatus.RUNNING:
            logger.info(f"Container {container_id} is not in running state, skipping restart")
            return

        ports = _get_user_ports(container.user_id, db)
        client = _get_agent_client(container, db)

        import asyncio
        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(client.stop_container(name=container.container_name))
        finally:
            loop.close()

        logger.info(f"Container {container_id} stopped on agent, waiting before start")
        import time
        time.sleep(3)

        loop = asyncio.new_event_loop()
        try:
            loop.run_until_complete(
                client.start_container(
                    name=container.container_name,
                    cpu_limit=container.cpu_limit,
                    memory_limit=container.memory_limit,
                    user_ssh_port=ports["ssh_port"],
                    user_jupyter_port=ports["jupyter_port"],
                )
            )
        finally:
            loop.close()

        if container.mode == ContainerMode.FILE_TRANSFER:
            client2 = _get_agent_client(container, db)
            loop2 = asyncio.new_event_loop()
            try:
                loop2.run_until_complete(
                    client2.switch_mode(
                        name=container.container_name,
                        mode="file_transfer",
                        cpu_limit=container.cpu_limit,
                        memory_limit=container.memory_limit,
                    )
                )
            finally:
                loop2.close()

        logger.info(f"Container {container_id} restarted successfully on agent")
        publish_event("container:status_changed", {"id": container_id, "status": "running", "mode": container.mode.value})

    except Exception as exc:
        logger.error(f"Failed to restart container {container_id}: {exc}")
        container = db.query(Container).filter(Container.id == container_id).first()
        if container and container.status == ContainerStatus.RUNNING:
            container.status = ContainerStatus.STOPPED
            container.mode = ContainerMode.STOPPED
            container.error_message = f"Agent restart failed: {exc}"
            db.commit()
            publish_event("container:status_changed", {"id": container_id, "status": "stopped", "error_message": f"Agent restart failed: {exc}"})
        raise self.retry(exc=exc)
    finally:
        db.close()


def _run_async(coro):
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30, soft_time_limit=600)
def task_copy_container(self, source_container_id: int, target_container_id: int):
    db = SessionLocal()
    try:
        source = db.query(Container).filter(Container.id == source_container_id).first()
        target = db.query(Container).filter(Container.id == target_container_id).first()
        if source is None or target is None:
            logger.error(f"Source or target container not found: source={source_container_id}, target={target_container_id}")
            return

        source_server = db.query(Server).filter(Server.id == source.server_id).first()
        target_server = db.query(Server).filter(Server.id == target.server_id).first()
        user = db.query(User).filter(User.id == source.user_id).first()

        source_client = AgentClient(host=source_server.host, port=source_server.agent_port, token=source_server.agent_token)
        target_client = AgentClient(host=target_server.host, port=target_server.agent_port, token=target_server.agent_token)

        logger.info(f"Copying container {source.container_name} from server {source_server.name} to {target_server.name}")

        # Step 1: Source agent prepares transfer (snapshot -> publish -> export)
        resp = _run_async(source_client.prepare_transfer(source.container_name))
        transfer_id = resp["transfer_id"]
        image_alias = resp["image_alias"]
        logger.info(f"Source prepared transfer: transfer_id={transfer_id}")

        try:
            # Step 2: Target agent pulls image from source agent directly
            source_url = f"http://{source_server.host}:{source_server.agent_port}"
            _run_async(target_client.clone_from_remote(
                source_url=source_url,
                transfer_id=transfer_id,
                source_token=source_server.agent_token,
                new_name=target.container_name,
                image_alias=image_alias,
                user_ssh_port=user.port_ssh if user else None,
                user_jupyter_port=user.port_jupyter if user else None,
            ))
            logger.info(f"Target cloned container {target.container_name} from remote")
        except Exception as e:
            logger.error(f"Clone from remote failed: {e}")
            raise

        # Step 3: Source agent cleans up
        try:
            _run_async(source_client.cleanup_transfer(source.container_name, transfer_id))
        except Exception as e:
            logger.warning(f"Source cleanup failed (non-critical): {e}")

        # Step 4: Update DB - both containers back to STOPPED
        source = db.query(Container).filter(Container.id == source_container_id).first()
        target = db.query(Container).filter(Container.id == target_container_id).first()
        if source:
            source.status = ContainerStatus.STOPPED
        if target:
            target.status = ContainerStatus.STOPPED
        db.commit()

        logger.info(f"Copy completed: source={source_container_id}, target={target_container_id}")
        publish_event("container:status_changed", {"id": source_container_id, "status": "stopped"})
        publish_event("container:status_changed", {"id": target_container_id, "status": "stopped"})

    except Exception as exc:
        logger.error(f"Copy container failed: source={source_container_id}, target={target_container_id}: {exc}")
        source = db.query(Container).filter(Container.id == source_container_id).first()
        target = db.query(Container).filter(Container.id == target_container_id).first()
        if source:
            source.status = ContainerStatus.STOPPED
        if target:
            target.status = ContainerStatus.ERROR
            target.error_message = f"复制失败: {exc}"
        db.commit()
        publish_event("container:status_changed", {"id": source_container_id, "status": "stopped"})
        publish_event("container:status_changed", {"id": target_container_id, "status": "error", "error_message": str(exc)})
        if not self.request.retries:
            try:
                source_client_cleanup = AgentClient(host=source_server.host, port=source_server.agent_port, token=source_server.agent_token)
                _run_async(source_client_cleanup.cleanup_transfer(source.container_name, transfer_id))
            except Exception:
                pass
        raise self.retry(exc=exc)
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30, soft_time_limit=600)
def task_migrate_container(self, source_container_id: int, target_container_id: int):
    db = SessionLocal()
    transfer_id = None
    source_server = None
    try:
        source = db.query(Container).filter(Container.id == source_container_id).first()
        target = db.query(Container).filter(Container.id == target_container_id).first()
        if source is None or target is None:
            logger.error(f"Source or target container not found: source={source_container_id}, target={target_container_id}")
            return

        source_server = db.query(Server).filter(Server.id == source.server_id).first()
        target_server = db.query(Server).filter(Server.id == target.server_id).first()
        user = db.query(User).filter(User.id == source.user_id).first()

        source_client = AgentClient(host=source_server.host, port=source_server.agent_port, token=source_server.agent_token)
        target_client = AgentClient(host=target_server.host, port=target_server.agent_port, token=target_server.agent_token)

        logger.info(f"Migrating container {source.container_name} from server {source_server.name} to {target_server.name}")

        # Step 1: Source agent prepares transfer
        resp = _run_async(source_client.prepare_transfer(source.container_name))
        transfer_id = resp["transfer_id"]
        image_alias = resp["image_alias"]
        logger.info(f"Source prepared transfer: transfer_id={transfer_id}")

        try:
            # Step 2: Target agent pulls image from source agent directly
            source_url = f"http://{source_server.host}:{source_server.agent_port}"
            _run_async(target_client.clone_from_remote(
                source_url=source_url,
                transfer_id=transfer_id,
                source_token=source_server.agent_token,
                new_name=target.container_name,
                image_alias=image_alias,
                user_ssh_port=user.port_ssh if user else None,
                user_jupyter_port=user.port_jupyter if user else None,
            ))
            logger.info(f"Target cloned container {target.container_name} from remote")
        except Exception as e:
            logger.error(f"Clone from remote failed: {e}")
            raise

        # Step 3: Source agent cleans up transfer files
        try:
            _run_async(source_client.cleanup_transfer(source.container_name, transfer_id))
        except Exception as e:
            logger.warning(f"Source cleanup failed (non-critical): {e}")

        # Step 4: Delete source container on source agent
        ports = _get_user_ports(source.user_id, db)
        try:
            _run_async(source_client.delete_container(
                name=source.container_name,
                user_ssh_port=ports["ssh_port"],
                user_jupyter_port=ports["jupyter_port"],
            ))
            logger.info(f"Deleted source container {source.container_name} on agent")
        except Exception as e:
            logger.warning(f"Failed to delete source container on agent (continuing): {e}")

        # Step 5: Update DB - delete source container record, set target to STOPPED
        source = db.query(Container).filter(Container.id == source_container_id).first()
        target = db.query(Container).filter(Container.id == target_container_id).first()
        if source:
            db.delete(source)
        if target:
            target.status = ContainerStatus.STOPPED
        db.commit()

        logger.info(f"Migration completed: source={source_container_id} deleted, target={target_container_id} active")
        publish_event("container:deleted", {"id": source_container_id})
        publish_event("container:status_changed", {"id": target_container_id, "status": "stopped"})

    except Exception as exc:
        logger.error(f"Migrate container failed: source={source_container_id}, target={target_container_id}: {exc}")
        source = db.query(Container).filter(Container.id == source_container_id).first()
        target = db.query(Container).filter(Container.id == target_container_id).first()
        if source:
            source.status = ContainerStatus.STOPPED
        if target:
            target.status = ContainerStatus.ERROR
            target.error_message = f"迁移失败: {exc}"
        db.commit()
        publish_event("container:status_changed", {"id": source_container_id, "status": "stopped"})
        publish_event("container:status_changed", {"id": target_container_id, "status": "error", "error_message": str(exc)})
        if transfer_id and source_server and not self.request.retries:
            try:
                source_client_cleanup = AgentClient(host=source_server.host, port=source_server.agent_port, token=source_server.agent_token)
                _run_async(source_client_cleanup.cleanup_transfer(source.container_name, transfer_id))
            except Exception:
                pass
        raise self.retry(exc=exc)
    finally:
        db.close()