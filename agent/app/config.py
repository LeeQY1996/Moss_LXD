import yaml
from pathlib import Path


class AgentConfig:
    def __init__(self, config_path: str = "/etc/lxd-agent/config.yaml"):
        self.config_path = config_path
        self._config = {}
        self.load()

    def load(self):
        path = Path(self.config_path)
        if path.exists():
            with open(path, "r") as f:
                self._config = yaml.safe_load(f) or {}
        else:
            self._config = {}

    @property
    def server_id(self) -> int:
        return self._config.get("server_id", 1)

    @property
    def central_server_url(self) -> str:
        return self._config.get("central_server_url", "http://localhost:8000")

    @property
    def agent_port(self) -> int:
        return self._config.get("agent_port", 9100)

    @property
    def agent_token(self) -> str:
        return self._config.get("agent_token", "")

    @property
    def heartbeat_interval(self) -> int:
        return self._config.get("heartbeat_interval", 10)

    @property
    def log_file(self) -> str:
        return self._config.get("log_file", "/var/log/lxd-agent/agent.log")

    @property
    def host_ip(self) -> str:
        return self._config.get("host_ip", "")


agent_config = AgentConfig()