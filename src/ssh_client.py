from __future__ import annotations

import base64
import shlex
from dataclasses import dataclass
from typing import Optional

import paramiko

from src.models import TargetHost


@dataclass
class CommandOutput:
    exit_code: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.exit_code == 0


class SSHClientWrapper:
    """轻量封装 Paramiko SSH 客户端，支持密码/私钥认证、sudo 与安全远程文件写入."""

    def __init__(self, host: TargetHost, timeout: float = 10.0) -> None:
        self.host = host
        self.timeout = timeout
        self._client: Optional[paramiko.SSHClient] = None

    def connect(self) -> None:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        kwargs = {
            "hostname": self.host.host,
            "port": self.host.port,
            "username": self.host.username,
            "timeout": self.timeout,
            "banner_timeout": self.timeout,
            "auth_timeout": self.timeout,
        }
        if self.host.auth_type == "key" and self.host.key_path:
            kwargs["key_filename"] = self.host.key_path
            if self.host.key_passphrase:
                kwargs["passphrase"] = self.host.key_passphrase
        else:
            kwargs["password"] = self.host.password
            kwargs["look_for_keys"] = False
            kwargs["allow_agent"] = False

        client.connect(**kwargs)
        self._client = client

    def close(self) -> None:
        if self._client is not None:
            try:
                self._client.close()
            except Exception:
                pass
            self._client = None

    def __enter__(self) -> "SSHClientWrapper":
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()

    def exec(self, command: str, sudo: bool = False, timeout: float = 60.0) -> CommandOutput:
        if self._client is None:
            self.connect()
        assert self._client is not None

        need_sudo = sudo and self.host.use_sudo and self.host.username != "root"
        if need_sudo:
            wrapped = f"sudo -S -p '' bash -lc {shlex.quote(command)}"
        else:
            wrapped = f"bash -lc {shlex.quote(command)}"

        stdin, stdout, stderr = self._client.exec_command(wrapped, timeout=timeout)
        if need_sudo and self.host.password:
            stdin.write(self.host.password + "\n")
            stdin.flush()
        stdin.channel.shutdown_write()

        out = stdout.read().decode("utf-8", errors="replace")
        err = stderr.read().decode("utf-8", errors="replace")
        code = stdout.channel.recv_exit_status()
        return CommandOutput(exit_code=code, stdout=out, stderr=err)

    def read_file(self, remote_path: str, sudo: bool = False) -> Optional[str]:
        res = self.exec(f"cat {shlex.quote(remote_path)}", sudo=sudo, timeout=15.0)
        if res.ok:
            return res.stdout
        return None

    def write_file_with_backup(
        self, remote_path: str, content: str, sudo: bool = False
    ) -> CommandOutput:
        b64 = base64.b64encode(content.encode("utf-8")).decode("ascii")
        qpath = shlex.quote(remote_path)
        script = (
            f"mkdir -p \"$(dirname {qpath})\" && "
            f"if [ -f {qpath} ]; then cp -a {qpath} {qpath}.bak.$(date +%Y%m%d%H%M%S); fi && "
            f"echo {shlex.quote(b64)} | base64 -d > {qpath}"
        )
        return self.exec(script, sudo=sudo, timeout=30.0)

    def test_connection(self) -> tuple[bool, str]:
        try:
            with self:
                res = self.exec(
                    "uname -srm && (grep -E '^(PRETTY_NAME)=' /etc/os-release 2>/dev/null || true)",
                    sudo=False,
                    timeout=10.0,
                )
                if res.ok:
                    info = " | ".join(line.strip() for line in res.stdout.splitlines() if line.strip())
                    return True, f"连接成功: {info}"
                return False, f"命令执行失败: {res.stderr.strip()}"
        except Exception as exc:
            return False, f"连接失败: {exc}"
