import platform
import re
import shutil
import subprocess
from typing import Dict, List, Optional

from mcp.server.fastmcp import FastMCP


app = FastMCP("safe-shell")


def _resolve_command_path(command_name: str) -> Optional[str]:
	"""Resolve a command to an absolute path, searching common sbin dirs too."""
	path = shutil.which(command_name)
	if path:
		return path
	# Some GUI apps provide a reduced PATH; check standard sbin locations explicitly
	for base in ("/usr/sbin", "/sbin", "/usr/local/sbin"):
		candidate = f"{base}/{command_name}"
		if shutil.which(candidate) or os.path.exists(candidate):  # type: ignore[name-defined]
			return candidate
	return None


def _build_allowlist() -> Dict[str, Optional[str]]:
	os_name = platform.system().lower()

	common = [
		"ls",
		"df",
		"uptime",
		"uname",
		"whoami",
		"date",
		"ps",
	]

	linux_only = [
		"free",
	]

	darwin_only = [
		"sysctl",
	]

	commands: List[str] = list(common)
	if os_name == "linux":
		commands.extend(linux_only)
	elif os_name == "darwin":
		commands.extend(darwin_only)

	# Resolve to absolute paths where possible; None if not found (will be rejected later)
	return {cmd: _resolve_command_path(cmd) for cmd in commands}


ALLOWLIST = _build_allowlist()


_SAFE_ARG_RE = re.compile(r"^[A-Za-z0-9._:\-/@+=,]*$")


def _validate_args(args: Optional[List[str]]) -> List[str]:
	if args is None:
		return []
	validated: List[str] = []
	for arg in args:
		if not isinstance(arg, str):
			raise ValueError("All args must be strings")
		# Disallow whitespace within a single arg and shell metacharacters
		if not _SAFE_ARG_RE.match(arg) or any(ch in arg for ch in [" ", "|", "&", ";", ">", "<", "`", "$(", ")", "(", "\\"]):
			raise ValueError(f"Unsafe argument detected: {arg}")
		validated.append(arg)
	return validated


@app.tool()
def list_commands() -> Dict[str, str]:
	"""List safelisted commands available on this host."""
	available: Dict[str, str] = {}
	for name, path in ALLOWLIST.items():
		if path:
			available[name] = path
	return available


@app.tool()
def run_command(name: str, args: Optional[List[str]] = None, timeout_seconds: int = 15) -> Dict[str, object]:
	"""Run a safelisted command with optional arguments (no shell).

	- name: command name from allowlist
	- args: list of safe arguments (alnum, - _ . / : @ + = ,)
	- timeout_seconds: max execution time (1-60)
	"""
	if name not in ALLOWLIST:
		raise ValueError("Command is not allowlisted")
	cmd_path = ALLOWLIST[name]
	if not cmd_path:
		raise ValueError("Command not available on this system")

	if not isinstance(timeout_seconds, int) or timeout_seconds < 1 or timeout_seconds > 60:
		raise ValueError("timeout_seconds must be between 1 and 60")

	validated_args = _validate_args(args)

	try:
		completed = subprocess.run(
			[cmd_path, *validated_args],
			capture_output=True,
			text=True,
			check=False,
			timeout=timeout_seconds,
		)
		return {
			"command": name,
			"argv": [cmd_path, *validated_args],
			"exit_code": completed.returncode,
			"stdout": completed.stdout[-10000:],  # cap output
			"stderr": completed.stderr[-10000:],
		}
	except subprocess.TimeoutExpired as exc:
		return {
			"command": name,
			"argv": [cmd_path, *validated_args],
			"error": "timeout",
			"timeout_seconds": timeout_seconds,
			"stdout": exc.stdout[-10000:] if exc.stdout else "",
			"stderr": exc.stderr[-10000:] if exc.stderr else "",
		}


if __name__ == "__main__":
	# Run the MCP server over stdio
	app.run()


