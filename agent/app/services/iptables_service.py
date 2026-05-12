import subprocess
import logging
import requests

from app.config import agent_config

logger = logging.getLogger(__name__)


class IptablesService:
    CUSTOM_CHAIN_NAT = "LXD_MGR_NAT"
    CUSTOM_CHAIN_FWD = "LXD_MGR_FWD"
    CUSTOM_CHAIN_SNAT = "LXD_MGR_SNAT"

    def _run_iptables(self, *args) -> str:
        cmd = ["iptables"] + list(args)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            raise RuntimeError(f"iptables failed: {result.stderr.strip()}")
        return result.stdout.strip()

    def _run_iptables_nat(self, *args) -> str:
        cmd = ["iptables", "-t", "nat"] + list(args)
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            raise RuntimeError(f"iptables-nat failed: {result.stderr.strip()}")
        return result.stdout.strip()

    def init_chains(self):
        try:
            self._run_iptables_nat("-N", self.CUSTOM_CHAIN_NAT)
        except Exception:
            pass
        try:
            self._run_iptables_nat("-C", "PREROUTING", "-j", self.CUSTOM_CHAIN_NAT)
        except Exception:
            self._run_iptables_nat("-I", "PREROUTING", "1", "-j", self.CUSTOM_CHAIN_NAT)

        try:
            self._run_iptables("-N", self.CUSTOM_CHAIN_FWD)
        except Exception:
            pass
        try:
            self._run_iptables("-C", "FORWARD", "-j", self.CUSTOM_CHAIN_FWD)
        except Exception:
            self._run_iptables("-I", "FORWARD", "1", "-j", self.CUSTOM_CHAIN_FWD)

        try:
            self._run_iptables_nat("-N", self.CUSTOM_CHAIN_SNAT)
        except Exception:
            pass
        try:
            self._run_iptables_nat("-C", "POSTROUTING", "-j", self.CUSTOM_CHAIN_SNAT)
        except Exception:
            self._run_iptables_nat("-I", "POSTROUTING", "1", "-j", self.CUSTOM_CHAIN_SNAT)

    def flush_chains(self):
        self._run_iptables_nat("-F", self.CUSTOM_CHAIN_NAT)
        self._run_iptables_nat("-F", self.CUSTOM_CHAIN_SNAT)
        self._run_iptables("-F", self.CUSTOM_CHAIN_FWD)

    def add_forward(self, host_port: int, container_ip: str, container_port: int, host_ip: str | None = None):
        self.init_chains()
        dnat_rule = f"{container_ip}:{container_port}"

        check_args = ["-C", self.CUSTOM_CHAIN_NAT, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT", "--to-destination", dnat_rule]
        add_args = ["-A", self.CUSTOM_CHAIN_NAT, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT", "--to-destination", dnat_rule]
        if host_ip:
            check_args = ["-C", self.CUSTOM_CHAIN_NAT, "-d", host_ip, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT", "--to-destination", dnat_rule]
            add_args = ["-A", self.CUSTOM_CHAIN_NAT, "-d", host_ip, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT", "--to-destination", dnat_rule]

        try:
            self._run_iptables_nat(*check_args)
            logger.info(f"DNAT rule already exists: {host_port} -> {container_ip}:{container_port}, skipping")
        except Exception:
            self._run_iptables_nat(*add_args)
            logger.info(f"Added DNAT: {host_port} -> {container_ip}:{container_port}")

        try:
            self._run_iptables(
                "-C", self.CUSTOM_CHAIN_FWD,
                "-p", "tcp",
                "-d", container_ip,
                "--dport", str(container_port),
                "-j", "ACCEPT",
            )
        except Exception:
            self._run_iptables(
                "-A", self.CUSTOM_CHAIN_FWD,
                "-p", "tcp",
                "-d", container_ip,
                "--dport", str(container_port),
                "-j", "ACCEPT",
            )

        if host_ip:
            try:
                self._run_iptables_nat(
                    "-C", self.CUSTOM_CHAIN_SNAT,
                    "-d", container_ip,
                    "-p", "tcp",
                    "--dport", str(container_port),
                    "-j", "SNAT",
                    "--to-source", host_ip,
                )
            except Exception:
                self._run_iptables_nat(
                    "-A", self.CUSTOM_CHAIN_SNAT,
                    "-d", container_ip,
                    "-p", "tcp",
                    "--dport", str(container_port),
                    "-j", "SNAT",
                    "--to-source", host_ip,
                )
                logger.info(f"Added SNAT: {container_ip}:{container_port} -> {host_ip}")

    def remove_forward(self, host_port: int, container_ip: str, container_port: int, host_ip: str | None = None):
        dnat_rule = f"{container_ip}:{container_port}"
        dnat_args = ["-D", self.CUSTOM_CHAIN_NAT, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT", "--to-destination", dnat_rule]
        if host_ip:
            dnat_args = ["-D", self.CUSTOM_CHAIN_NAT, "-d", host_ip, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT", "--to-destination", dnat_rule]
        try:
            self._run_iptables_nat(*dnat_args)
            logger.info(f"Removed DNAT: {host_port} -> {container_ip}:{container_port}")
        except Exception:
            logger.warning(f"DNAT rule not found for port {host_port}, skipping")

        try:
            self._run_iptables(
                "-D", self.CUSTOM_CHAIN_FWD,
                "-p", "tcp",
                "-d", container_ip,
                "--dport", str(container_port),
                "-j", "ACCEPT",
            )
            logger.info(f"Removed FWD rule: {container_ip}:{container_port}")
        except Exception:
            logger.warning(f"FWD rule not found for {container_ip}:{container_port}, skipping")

        if host_ip:
            try:
                self._run_iptables_nat(
                    "-D", self.CUSTOM_CHAIN_SNAT,
                    "-d", container_ip,
                    "-p", "tcp",
                    "--dport", str(container_port),
                    "-j", "SNAT",
                    "--to-source", host_ip,
                )
                logger.info(f"Removed SNAT: {container_ip}:{container_port} -> {host_ip}")
            except Exception:
                pass

    def remove_forward_by_host_port(self, host_port: int, host_ip: str | None = None):
        rules_to_remove = []

        if host_ip:
            try:
                output = self._run_iptables_nat("-S", self.CUSTOM_CHAIN_NAT)
                for line in output.splitlines():
                    parts = line.split()
                    if len(parts) >= 2 and parts[0] == "-A" and parts[1] == self.CUSTOM_CHAIN_NAT:
                        in_chain = False
                        has_dport = False
                        has_dest = False
                        dport_val = None
                        dest_ip = None
                        dest_port = None
                        has_snat = False
                        snat_src = None
                        i = 2
                        while i < len(parts):
                            if parts[i] == "-d" and i + 1 < len(parts):
                                ip_part = parts[i + 1]
                                if ip_part == host_ip:
                                    in_chain = True
                                i += 2
                                continue
                            if parts[i] == "--dport" and i + 1 < len(parts):
                                if parts[i + 1] == str(host_port):
                                    has_dport = True
                                dport_val = parts[i + 1]
                                i += 2
                                continue
                            if parts[i] == "-j" and i + 1 < len(parts):
                                if parts[i + 1] == "DNAT" and i + 2 < len(parts) and parts[i + 2] == "--to-destination" and i + 3 < len(parts):
                                    dest = parts[i + 3]
                                    if ":" in dest:
                                        dest_ip, dest_port_str = dest.rsplit(":", 1)
                                        dest_port = int(dest_port_str) if dest_port_str.isdigit() else None
                                    else:
                                        dest_ip = dest
                                    has_dest = True
                                    i += 4
                                    continue
                                elif parts[i + 1] == "SNAT" and i + 2 < len(parts) and parts[i + 2] == "--to-source" and i + 3 < len(parts):
                                    snat_src = parts[i + 3]
                                    has_snat = True
                                    i += 4
                                    continue
                            i += 1

                        if has_dport and in_chain and has_dest:
                            rules_to_remove.append(("DNAT", host_port, dest_ip, dest_port))

                for proto in [("DNAT", self.remove_forward), ("SNAT", None)]:
                    pass

            except Exception:
                pass

            dnat_args = ["-D", self.CUSTOM_CHAIN_NAT, "-d", host_ip, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT"]
            try:
                self._run_iptables_nat(*dnat_args)
                logger.info(f"Removed DNAT rules for host port {host_port} (host {host_ip})")
            except Exception:
                pass

            for dest_ip, dest_port in set((r[2], r[3]) for r in rules_to_remove if r[3] is not None):
                try:
                    self._run_iptables(
                        "-D", self.CUSTOM_CHAIN_FWD,
                        "-p", "tcp",
                        "-d", dest_ip,
                        "--dport", str(dest_port),
                        "-j", "ACCEPT",
                    )
                    logger.info(f"Removed orphaned FWD rule for {dest_ip}:{dest_port}")
                except Exception:
                    pass
                try:
                    self._run_iptables_nat(
                        "-D", self.CUSTOM_CHAIN_SNAT,
                        "-d", dest_ip,
                        "-p", "tcp",
                        "--dport", str(dest_port),
                        "-j", "SNAT",
                        "--to-source", host_ip,
                    )
                    logger.info(f"Removed SNAT rule for {dest_ip}:{dest_port} -> {host_ip}")
                except Exception:
                    pass
        else:
            try:
                self._run_iptables_nat("-D", self.CUSTOM_CHAIN_NAT, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT")
                logger.info(f"Removed DNAT rules for host port {host_port}")
            except Exception:
                pass

    def update_forward(self, host_port: int, container_ip: str, container_port: int, host_ip: str | None = None):
        self.remove_forward(host_port, "0.0.0.0", container_port, host_ip)
        self.add_forward(host_port, container_ip, container_port, host_ip)

    def rebuild_all(self):
        self.init_chains()

        try:
            central_url = agent_config.central_server_url
            server_id = agent_config.server_id
            agent_token = agent_config.agent_token
            host_ip = agent_config.host_ip

            response = requests.get(
                f"{central_url}/api/v1/internal/agent-containers",
                headers={"X-Agent-Token": agent_token},
                params={"server_id": server_id},
                timeout=10,
                verify=False,
            )
            if response.status_code != 200:
                logger.warning(f"Failed to fetch containers from central server: {response.status_code}, keeping existing rules")
                return

            containers = response.json()
            from app.services.lxd_service import LXDService
            lxd = LXDService()

            active_host_ports = set()
            for c in containers:
                container_name = c.get("container_name")
                user_ssh_port = c.get("user_ssh_port")
                user_jupyter_port = c.get("user_jupyter_port")

                if not container_name:
                    continue

                if user_ssh_port:
                    active_host_ports.add(user_ssh_port)
                if user_jupyter_port:
                    active_host_ports.add(user_jupyter_port)

                container_ip = lxd.get_container_ip(container_name)
                if container_ip:
                    if user_ssh_port:
                        self.add_forward(user_ssh_port, container_ip, 22, host_ip)
                    if user_jupyter_port:
                        self.add_forward(user_jupyter_port, container_ip, 8888, host_ip)
                    logger.info(f"Ensured rules for container {container_name} -> {container_ip}")
                else:
                    logger.warning(f"Container {container_name} has no IP, skipping iptables for this container")

            self._cleanup_stale_rules(active_host_ports, host_ip)

        except Exception as e:
            logger.error(f"Failed to rebuild iptables rules: {e}, keeping existing rules")

    def _cleanup_stale_rules(self, active_host_ports: set[int], host_ip: str | None = None):
        if not active_host_ports:
            return

        stale_entries = []

        try:
            output = self._run_iptables_nat("-S", self.CUSTOM_CHAIN_NAT)
            for line in output.splitlines():
                parts = line.split()
                if len(parts) < 2 or parts[0] != "-A" or parts[1] != self.CUSTOM_CHAIN_NAT:
                    continue
                host_port = None
                dest_ip = None
                dest_port = None
                i = 2
                while i < len(parts):
                    if parts[i] == "--dport" and i + 1 < len(parts):
                        try:
                            host_port = int(parts[i + 1])
                        except ValueError:
                            pass
                        i += 2
                        continue
                    if parts[i] == "-j" and i + 1 < len(parts) and parts[i + 1] == "DNAT":
                        if i + 2 < len(parts) and parts[i + 2] == "--to-destination" and i + 3 < len(parts):
                            dest_str = parts[i + 3]
                            if ":" in dest_str:
                                dest_ip, port_str = dest_str.rsplit(":", 1)
                                dest_port = int(port_str) if port_str.isdigit() else None
                        i += 4
                        continue
                    i += 1
                if host_port is not None and host_port not in active_host_ports and dest_ip and dest_port is not None:
                    stale_entries.append((host_port, dest_ip, dest_port))

            for host_port, dest_ip, dest_port in stale_entries:
                self._remove_stale_rule(host_port, dest_ip, dest_port, host_ip)

        except Exception as e:
            logger.warning(f"Failed to cleanup stale rules: {e}")

    def _remove_stale_rule(self, host_port: int, dest_ip: str, dest_port: int, host_ip: str | None = None):
        dnat_args = ["-D", self.CUSTOM_CHAIN_NAT, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT", "--to-destination", f"{dest_ip}:{dest_port}"]
        if host_ip:
            dnat_args = ["-D", self.CUSTOM_CHAIN_NAT, "-d", host_ip, "-p", "tcp", "--dport", str(host_port), "-j", "DNAT", "--to-destination", f"{dest_ip}:{dest_port}"]
        try:
            self._run_iptables_nat(*dnat_args)
            logger.info(f"Removed stale DNAT: {host_port} -> {dest_ip}:{dest_port}")
        except Exception:
            pass

        try:
            self._run_iptables(
                "-D", self.CUSTOM_CHAIN_FWD,
                "-p", "tcp",
                "-d", dest_ip,
                "--dport", str(dest_port),
                "-j", "ACCEPT",
            )
            logger.info(f"Removed stale FWD rule: {dest_ip}:{dest_port}")
        except Exception:
            pass

        if host_ip:
            try:
                self._run_iptables_nat(
                    "-D", self.CUSTOM_CHAIN_SNAT,
                    "-d", dest_ip,
                    "-p", "tcp",
                    "--dport", str(dest_port),
                    "-j", "SNAT",
                    "--to-source", host_ip,
                )
                logger.info(f"Removed stale SNAT rule: {dest_ip}:{dest_port} -> {host_ip}")
            except Exception:
                pass