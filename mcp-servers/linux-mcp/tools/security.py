"""Command security validation — whitelist, dangerous pattern detection, path restrictions."""

import re

ALLOWED_COMMANDS = {
    "hostnamectl", "uptime", "uname", "cat", "lscpu", "free", "df", "lsblk",
    "ip", "ss", "ps", "systemctl", "journalctl", "top", "vmstat", "iostat",
    "netstat", "ls", "tail", "head", "grep", "wc", "du", "mount",
    "hostname", "date", "whoami", "id", "which", "file", "stat",
    "curl", "wget",
    "k3s", "kubectl", "crictl",
    "shutdown", "reboot",
}

DANGEROUS_PATTERNS = [
    r"rm\s+-rf\s+/",
    r"mkfs\.",
    r"dd\s+if=",
    r"chmod\s+777\s+/",
    r">\s*/dev/sd",
    r":\(\)\{.*\}",
]

ALLOWED_LOG_PATHS = [
    "/var/log/messages", "/var/log/syslog", "/var/log/auth.log",
    "/var/log/secure", "/var/log/kern.log", "/var/log/dmesg",
    "/var/log/boot.log", "/var/log/cron", "/var/log/maillog",
]

ALLOWED_READ_DIRS = ["/var/log", "/etc", "/proc", "/sys", "/tmp", "/opt"]

SHELL_OPERATORS = re.compile(r"[;|&`$()]")


class CommandValidator:
    def validate_command(self, command: str) -> tuple[bool, str]:
        if not command or not command.strip():
            return False, "Empty command"

        for pattern in DANGEROUS_PATTERNS:
            if re.search(pattern, command):
                return False, f"Dangerous pattern detected: {pattern}"

        base_cmd = command.strip().split()[0].split("/")[-1]
        if base_cmd not in ALLOWED_COMMANDS:
            return False, f"Command '{base_cmd}' not in whitelist. Allowed: {sorted(ALLOWED_COMMANDS)}"

        return True, ""

    def validate_file_path(self, path: str) -> tuple[bool, str]:
        if ".." in path:
            return False, "Path traversal not allowed"
        if not any(path.startswith(d) for d in ALLOWED_READ_DIRS):
            return False, f"Path not in allowed directories: {ALLOWED_READ_DIRS}"
        return True, ""

    def sanitize_command(self, cmd: str) -> str:
        return SHELL_OPERATORS.sub("", cmd)

    def validate_service_name(self, name: str) -> tuple[bool, str]:
        if not re.match(r"^[a-zA-Z0-9._@-]+$", name):
            return False, "Invalid service name"
        return True, ""
