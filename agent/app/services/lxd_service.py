import subprocess
import json
import logging
import re
import threading
import time

logger = logging.getLogger(__name__)

_cpu_samples: dict[str, tuple[int, float]] = {}
_cpu_samples_lock = threading.Lock()


class LXDService:

    def _run_lxc(self, *args) -> str:
        cmd = ["lxc"] + list(args)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if result.returncode != 0:
            raise RuntimeError(f"LXC command failed: {result.stderr.strip()}")
        return result.stdout.strip()

    def create_container(self, name: str, image: str) -> dict:
        try:
            self._run_lxc("launch", image, name)
            return {"name": name, "status": "Running"}
        except RuntimeError as e:
            logger.error(f"Failed to create container {name}: {e}")
            raise

    def start_container(self, name: str) -> None:
        try:
            self._run_lxc("start", name)
        except RuntimeError as e:
            if "is already running" not in str(e):
                raise

    def stop_container(self, name: str) -> None:
        try:
            self._run_lxc("stop", name, "--force")
        except RuntimeError as e:
            if "is not running" not in str(e):
                raise

    def delete_container(self, name: str) -> None:
        try:
            self._run_lxc("delete", name, "--force")
        except RuntimeError as e:
            if "Instance not found" in str(e) or "not found" in str(e):
                logger.warning(f"Container {name} not found, skipping delete")
                return
            raise

    def set_cpu_limit(self, name: str, cpu_limit: float) -> None:
        if cpu_limit == int(cpu_limit):
            cpu_str = str(int(cpu_limit))
        else:
            cpu_str = str(cpu_limit)
        self._run_lxc("config", "set", name, "limits.cpu", cpu_str)

    def set_memory_limit(self, name: str, memory_limit_bytes: int) -> None:
        memory_mb = memory_limit_bytes // (1024 * 1024)
        self._run_lxc("config", "set", name, "limits.memory", f"{memory_mb}MiB")

    def get_container_ip(self, name: str) -> str | None:
        try:
            output = self._run_lxc("list", name, "--format=json")
            containers = json.loads(output)
            for c in containers:
                if c.get("name") == name:
                    state = c.get("state", {})
                    network = state.get("network") or {}
                    for iface_name, iface_data in network.items():
                        if iface_name == "lo":
                            continue
                        addresses = iface_data.get("addresses", [])
                        for addr in addresses:
                            if addr.get("family") == "inet":
                                return addr.get("address")
            return None
        except Exception as e:
            logger.error(f"Failed to get IP for container {name}: {e}")
            return None

    def list_containers(self) -> list[dict]:
        try:
            output = self._run_lxc("list", "--format=json")
            containers = json.loads(output)
            now = time.monotonic()
            result = []
            current_samples: dict[str, tuple[int, float]] = {}

            for c in containers:
                name = c.get("name", "")
                status = c.get("status", "Unknown")
                state = c.get("state", {})

                cpu_limit = 0
                memory_limit = 0
                cpu_usage = 0
                memory_usage = 0

                config = c.get("config", {})
                if "limits.cpu" in config:
                    try:
                        cpu_limit = float(config["limits.cpu"])
                    except (ValueError, TypeError):
                        pass
                if "limits.memory" in config:
                    memory_limit = self._parse_memory(config["limits.memory"])

                cpu_actual_percent = None

                if status == "Running":
                    memory = state.get("memory", {})
                    memory_usage = memory.get("usage", 0)
                    cpu_usage = state.get("cpu", {}).get("usage", 0)

                    if cpu_usage > 0:
                        with _cpu_samples_lock:
                            prev = _cpu_samples.get(name)
                        if prev:
                            prev_ns, prev_ts = prev
                            elapsed_ns = (now - prev_ts) * 1e9
                            if elapsed_ns > 0 and cpu_limit > 0:
                                delta_ns = cpu_usage - prev_ns
                                if delta_ns > 0:
                                    cpu_actual_percent = round(delta_ns / (elapsed_ns * cpu_limit) * 100, 2)
                        current_samples[name] = (cpu_usage, now)
                    else:
                        current_samples[name] = (cpu_usage, now)

                result.append({
                    "name": name,
                    "status": status,
                    "cpu_limit": cpu_limit,
                    "memory_limit_bytes": memory_limit,
                    "cpu_actual_usage_percent": cpu_actual_percent,
                    "memory_actual_usage_bytes": memory_usage,
                })

            with _cpu_samples_lock:
                _cpu_samples.update(current_samples)

            return result
        except Exception as e:
            logger.error(f"Failed to list containers: {e}")
            return []

    def _parse_memory(self, value: str) -> int:
        if not value:
            return 0
        value = value.strip()
        if value.endswith("GiB"):
            return int(float(value[:-3]) * 1024 * 1024 * 1024)
        elif value.endswith("MiB"):
            return int(float(value[:-3]) * 1024 * 1024)
        elif value.endswith("KiB"):
            return int(float(value[:-3]) * 1024)
        elif value.endswith("GB"):
            return int(float(value[:-2]) * 1000 * 1000 * 1000)
        elif value.endswith("MB"):
            return int(float(value[:-2]) * 1000 * 1000)
        try:
            return int(value)
        except ValueError:
            return 0

    def init_container(self, name: str, password: str = "changeme") -> None:
        try:
            self._run_lxc("exec", name, "--", "bash", "-c",
                           "cloud-init status --wait 2>/dev/null; true")
            logger.info(f"Container {name}: cloud-init finished (or not present)")
        except Exception as e:
            logger.warning(f"Container {name}: cloud-init wait failed: {e}")

        try:
            self._run_lxc("exec", name, "--", "bash", "-c",
                           "mkdir -p /etc/cloud/cloud.cfg.d && echo 'ssh_pwauth: true' > /etc/cloud/cloud.cfg.d/99-moss-ssh.cfg && echo 'disable_root: false' >> /etc/cloud/cloud.cfg.d/99-moss-ssh.cfg && echo 'chpasswd: { expire: false }' >> /etc/cloud/cloud.cfg.d/99-moss-ssh.cfg && echo 'cloud_init_modules: []' >> /etc/cloud/cloud.cfg.d/99-moss-ssh.cfg && echo 'cloud_config_modules: []' >> /etc/cloud/cloud.cfg.d/99-moss-ssh.cfg && echo 'cloud_final_modules: []' >> /etc/cloud/cloud.cfg.d/99-moss-ssh.cfg")
        except Exception as e:
            logger.warning(f"Container {name}: failed to configure cloud-init override: {e}")

        try:
            self._run_lxc("exec", name, "--", "bash", "-c",
                           f'echo "root:{password}" | chpasswd')
            self._run_lxc("exec", name, "--", "bash", "-c",
                           f'echo "ubuntu:{password}" | chpasswd')
            self._run_lxc("exec", name, "--", "bash", "-c",
                           "sed -i 's/^#*PasswordAuthentication.*/PasswordAuthentication yes/' /etc/ssh/sshd_config")
            self._run_lxc("exec", name, "--", "bash", "-c",
                           "grep -q '^PasswordAuthentication' /etc/ssh/sshd_config || echo 'PasswordAuthentication yes' >> /etc/ssh/sshd_config")
            self._run_lxc("exec", name, "--", "bash", "-c",
                           "sed -i 's/^#*PermitRootLogin.*/PermitRootLogin yes/' /etc/ssh/sshd_config")
            self._run_lxc("exec", name, "--", "bash", "-c",
                           "touch /etc/cloud/cloud-init.disabled")
            self._run_lxc("exec", name, "--", "bash", "-c",
                           "service ssh restart 2>/dev/null || systemctl restart sshd 2>/dev/null || true")
            logger.info(f"Initialized container {name}: set passwords, enabled SSH password auth, disabled cloud-init")
        except Exception as e:
            logger.warning(f"Failed to fully initialize container {name}: {e}")

    def wait_for_ip(self, name: str, timeout: int = 30) -> str | None:
        import time
        start = time.time()
        while time.time() - start < timeout:
            ip = self.get_container_ip(name)
            if ip:
                return ip
            time.sleep(2)
        return None

    def container_exists(self, name: str) -> bool:
        try:
            self._run_lxc("info", name)
            return True
        except RuntimeError:
            return False

    def rename_container(self, old_name: str, new_name: str) -> None:
        state = self._get_container_state(old_name)
        was_running = state == "Running"
        if was_running:
            logger.info(f"Stopping container {old_name} for rename")
            self.stop_container(old_name)
        try:
            self._run_lxc("move", old_name, new_name)
            logger.info(f"Renamed container {old_name} -> {new_name}")
        finally:
            if was_running:
                logger.info(f"Starting container {new_name} after rename")
                self.start_container(new_name)

    def _get_container_state(self, name: str) -> str | None:
        try:
            output = self._run_lxc("list", name, "--format=json")
            containers = json.loads(output)
            for c in containers:
                if c.get("name") == name:
                    return c.get("status")
            return None
        except Exception:
            return None

    def list_images(self) -> list[dict]:
        try:
            output = self._run_lxc("image", "list", "--format=json")
            images = json.loads(output)
            result = []
            for img in images:
                aliases = img.get("aliases", [])
                alias_names = [a.get("name", "") for a in aliases]
                fingerprint = img.get("fingerprint", "")[:12]
                description = img.get("properties", {}).get("description", "")
                arch = img.get("architecture", "")
                size = img.get("size", 0)
                result.append({
                    "fingerprint": fingerprint,
                    "aliases": alias_names,
                    "description": description,
                    "architecture": arch,
                    "size": size,
                })
            return result
        except Exception as e:
            logger.error(f"Failed to list images: {e}")
            return []

    def snapshot_container(self, name: str, snapshot_name: str) -> None:
        try:
            self._run_lxc("snapshot", name, snapshot_name)
            logger.info(f"Created snapshot {snapshot_name} for container {name}")
        except RuntimeError as e:
            if "already exists" in str(e):
                logger.warning(f"Snapshot {snapshot_name} already exists for {name}, deleting and recreating")
                self._run_lxc("snapshot", name, snapshot_name, "--force")
            else:
                raise

    def delete_snapshot(self, name: str, snapshot_name: str) -> None:
        try:
            self._run_lxc("snapshot", name, snapshot_name, "--force")
            logger.info(f"Deleted snapshot {snapshot_name} for container {name}")
        except RuntimeError as e:
            if "not found" not in str(e).lower():
                logger.warning(f"Failed to delete snapshot {snapshot_name}: {e}")

    def publish_snapshot(self, name: str, snapshot_name: str, alias: str) -> None:
        self._run_lxc("publish", f"{name}/{snapshot_name}", "--alias", alias)
        logger.info(f"Published snapshot {name}/{snapshot_name} as image {alias}")

    def export_image(self, alias: str, filepath: str) -> str:
        self._run_lxc("image", "export", alias, filepath)
        logger.info(f"Exported image {alias} to {filepath}")
        return filepath

    def import_image(self, filepath: str, alias: str) -> None:
        self._run_lxc("image", "import", filepath, "--alias", alias)
        logger.info(f"Imported image from {filepath} as {alias}")

    def delete_image(self, alias: str) -> None:
        try:
            self._run_lxc("image", "delete", alias)
            logger.info(f"Deleted image {alias}")
        except RuntimeError as e:
            if "not found" not in str(e).lower():
                raise
            logger.warning(f"Image {alias} not found, skipping delete")

    def launch_from_image_alias(self, name: str, image_alias: str) -> dict:
        self._run_lxc("launch", image_alias, name)
        logger.info(f"Launched container {name} from image {image_alias}")
        return {"name": name, "status": "Running"}