"""Docker Simulator — pure Python, no Tk.

Simulates Docker CLI: images, containers, ports, volumes, networks, logs,
build cache layers, and virtual disk. Realistic errors included.
"""
from __future__ import annotations

import json
import re
import shlex
import uuid
from dataclasses import dataclass, field
from typing import Any


class DockerError(Exception):
    """Base Docker error with realistic message."""
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ImageNotFound(DockerError):
    pass


class ContainerNameInUse(DockerError):
    pass


class PortAlreadyAllocated(DockerError):
    pass


class NoSuchContainer(DockerError):
    pass


class ContainerNotRunning(DockerError):
    pass


class InvalidReferenceFormat(DockerError):
    pass


class NetworkNotFound(DockerError):
    pass


class VolumeNotFound(DockerError):
    pass


class BuildError(DockerError):
    pass


class ComposeError(DockerError):
    pass


@dataclass
class ImageLayer:
    """Single layer in image cache."""
    id: str
    instruction: str
    size: int
    cached: bool = True


@dataclass
class Image:
    """Docker image with layers."""
    name: str
    tag: str = "latest"
    layers: list[ImageLayer] = field(default_factory=list)
    size: int = 0
    created: str = ""

    @property
    def full_name(self) -> str:
        return f"{self.name}:{self.tag}"


@dataclass
class PortBinding:
    """Port mapping host:container."""
    host_port: int
    container_port: int
    protocol: str = "tcp"


@dataclass
class VolumeMount:
    """Volume or bind mount."""
    source: str
    target: str
    read_only: bool = False
    type: str = "volume"  # volume, bind, tmpfs


@dataclass
class Container:
    """Docker container state."""
    id: str
    name: str
    image: Image
    command: list[str] = field(default_factory=list)
    status: str = "created"  # created, running, paused, stopped, dead
    ports: list[PortBinding] = field(default_factory=list)
    volumes: list[VolumeMount] = field(default_factory=list)
    networks: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)
    logs: list[str] = field(default_factory=list)
    exit_code: int = 0
    created_at: str = ""
    started_at: str = ""
    finished_at: str = ""
    restart: str = "no"
    memory: str = ""

    def add_log(self, line: str) -> None:
        self.logs.append(line)


@dataclass
class Network:
    """Docker network."""
    name: str
    driver: str = "bridge"
    containers: list[str] = field(default_factory=list)  # container ids
    subnet: str = ""
    gateway: str = ""


@dataclass
class Volume:
    """Docker volume."""
    name: str
    driver: str = "local"
    mountpoint: str = ""
    labels: dict[str, str] = field(default_factory=dict)


class DockerSimulator:
    """Pure Docker simulator with realistic behavior."""

    # Predefined ship module images
    SHIP_IMAGES = {
        "radio": "ship/radio:latest",
        "orion": "ship/orion:latest",
        "lab": "ship/lab:latest",
        "scanner": "ship/scanner:latest",
        "base": "ship/base:latest",
    }

    def __init__(self) -> None:
        self.images: dict[str, Image] = {}  # key: name:tag
        self.containers: dict[str, Container] = {}  # key: container id
        self.networks: dict[str, Network] = {}
        self.volumes: dict[str, Volume] = {}
        self._used_host_ports: set[int] = set()
        self._disk_usage: int = 0  # bytes
        self._layer_cache: dict[str, ImageLayer] = {}  # instruction hash -> layer
        self._init_builtin_images()

    def _init_builtin_images(self) -> None:
        """Initialize built-in ship module images."""
        for name, full_name in self.SHIP_IMAGES.items():
            img_name, tag = full_name.split(":")
            img = Image(name=img_name, tag=tag)
            # Add base layers
            img.layers = [
                ImageLayer(id=self._layer_id("FROM scratch"), instruction="FROM scratch", size=0),
                ImageLayer(id=self._layer_id(f"COPY {name} /app"), instruction=f"COPY {name} /app", size=1024 * 1024),
                ImageLayer(id=self._layer_id(f"EXPOSE {self._default_port(name)}"), instruction=f"EXPOSE {self._default_port(name)}", size=0),
                ImageLayer(id=self._layer_id(f"CMD [\"./{name}\"]"), instruction=f'CMD ["./{name}"]', size=512 * 1024),
            ]
            img.size = sum(l.size for l in img.layers)
            self.images[img.full_name] = img

    def _default_port(self, name: str) -> int:
        ports = {"radio": 8080, "orion": 9000, "lab": 8888, "scanner": 7777, "base": 5432}
        return ports.get(name, 80)

    def _layer_id(self, instruction: str) -> str:
        """Generate deterministic layer ID from instruction."""
        return "sha256:" + str(hash(instruction))[2:14]

    def _container_id(self) -> str:
        return str(uuid.uuid4())[:12]

    def _parse_image_ref(self, ref: str) -> tuple[str, str]:
        """Parse image reference into (name, tag)."""
        if ":" in ref and not ref.startswith("sha256:"):
            parts = ref.rsplit(":", 1)
            if "/" in parts[1]:          # localhost:5000/app — это порт реестра, а не тег (1.0 — тег)
                # It's a hostname:port, not a tag
                return ref, "latest"
            return parts[0], parts[1]
        return ref, "latest"

    def _get_image(self, ref: str) -> Image:
        name, tag = self._parse_image_ref(ref)
        key = f"{name}:{tag}"
        if key not in self.images:
            raise ImageNotFound(f"pull access denied for {ref}, repository does not exist or may require 'docker login': image not found")
        return self.images[key]

    def _find_container(self, name_or_id: str) -> Container | None:
        """Find container by name or ID prefix."""
        # Exact ID match
        if name_or_id in self.containers:
            return self.containers[name_or_id]
        # Exact name match
        for c in self.containers.values():
            if c.name == name_or_id:
                return c
        # ID prefix match
        for cid, c in self.containers.items():
            if cid.startswith(name_or_id):
                return c
        return None

    # ─── Commands ────────────────────────────────────────────────────────

    def cmd_run(self, args: list[str]) -> tuple[str, int]:
        """docker run [OPTIONS] IMAGE [COMMAND] [ARG...]"""
        parser = _RunParser()
        parsed = parser.parse(args)

        image = self._get_image(parsed.image)

        # Check name conflict
        if parsed.name:
            for c in self.containers.values():
                if c.name == parsed.name:
                    raise ContainerNameInUse(f"Conflict. The container name \"{parsed.name}\" is already in use by container \"{c.id}\". You have to remove (or rename) that container to be able to reuse that name.")

        # Check port conflicts
        for pb in parsed.ports:
            if pb.host_port in self._used_host_ports:
                raise PortAlreadyAllocated(f"driver failed programming external connectivity on endpoint {parsed.name or 'container'}: Bind for 0.0.0.0:{pb.host_port} failed: port is already allocated")

        net_name = parsed.network or "bridge"
        if net_name != "bridge" and net_name not in self.networks:
            raise NetworkNotFound(f"network {net_name} not found")

        # Create container
        cid = self._container_id()
        container = Container(
            id=cid,
            name=parsed.name or f"ship_{cid[:8]}",
            image=image,
            command=parsed.command,
            ports=parsed.ports,
            volumes=parsed.volumes,
            env=parsed.env,
            labels=parsed.labels,
            restart=parsed.restart,
            memory=parsed.memory,
        )

        # Reserve ports
        for pb in parsed.ports:
            self._used_host_ports.add(pb.host_port)

        # Default network
        if "bridge" not in self.networks:
            self.networks["bridge"] = Network(name="bridge", driver="bridge", subnet="172.17.0.0/16", gateway="172.17.0.1")
        container.networks.append(net_name)
        self.networks[net_name].containers.append(cid)
        # Именованный том создаётся при первом использовании — как в настоящем Docker
        for vm in parsed.volumes:
            if vm.type == "volume":
                self.volumes.setdefault(vm.source, Volume(
                    name=vm.source, mountpoint=f"/var/lib/docker/volumes/{vm.source}/_data"))

        self.containers[cid] = container

        if parsed.detach:
            # Start immediately in background - set status to running and generate logs
            container.status = "running"
            container.started_at = "2026-11-20T10:00:00Z"
            logs = self._generate_startup_logs(container)
            for log in logs:
                container.add_log(log)
            return cid + "\n", 0
        else:
            # Foreground - simulate running and capturing logs
            out = self._run_foreground(cid)
            if parsed.command:
                container.exit_code = 0 if self._inside(container, parsed.command)[1] == 0 else 127
                out = self._inside(container, parsed.command)
                container.logs = out[0].splitlines()
            if parsed.rm:
                self.cmd_rm([cid])
            return out

    def _run_foreground(self, cid: str) -> tuple[str, int]:
        """Run container in foreground mode."""
        container = self.containers[cid]
        container.status = "running"
        container.started_at = "2026-11-20T10:00:00Z"

        # Simulate startup logs
        logs = self._generate_startup_logs(container)
        for log in logs:
            container.add_log(log)

        output = "\n".join(logs)
        container.status = "stopped"
        container.finished_at = "2026-11-20T10:00:05Z"
        container.exit_code = 0
        return output, 0

    def _generate_startup_logs(self, container: Container) -> list[str]:
        """Generate realistic startup logs for ship modules."""
        name = container.image.name.rpartition("/")[2]
        logs = [
            f"[{name}] Starting module...",
            f"[{name}] Loading configuration...",
            f"[{name}] Initializing systems...",
        ]

        # Module-specific logs
        if name == "radio":
            logs.extend([
                "[radio] Scanning frequencies...",
                "[radio] Found: Jazz, Swing, BBC World Service",
                "[radio] Receiver online at port 8080",
            ])
        elif name == "orion":
            logs.extend([
                "[orion] Neural core initializing...",
                "[orion] Loading agent manifests...",
                "[orion] Agent 'Orion' ready on port 9000",
            ])
        elif name == "lab":
            logs.extend([
                "[lab] Knowledge constellation loading...",
                "[lab] Entities: 1247, Connections: 8923",
                "[lab] Visualization ready on port 8888",
            ])
        elif name == "scanner":
            logs.extend([
                "[scanner] Calibrating sensors...",
                "[scanner] Frequency sweep complete",
                "[scanner] Active on port 7777",
            ])
        elif name == "base":
            logs.extend([
                "[base] Pilot database connecting...",
                "[base] Migrations up to date",
                "[base] PostgreSQL ready on port 5432",
            ])

        logs.append(f"[{name}] Module ready ✓")
        return logs

    def cmd_ps(self, args: list[str]) -> tuple[str, int]:
        """docker ps [OPTIONS]"""
        show_all = "-a" in args or "--all" in args
        containers = list(self.containers.values())
        if not show_all:
            containers = [c for c in containers if c.status == "running"]

        for i, a in enumerate(args):
            if a in ("--filter", "-f") and i + 1 < len(args):
                key, _, val = args[i + 1].partition("=")
                val = {"exited": "stopped"}.get(val, val)
                pool = list(self.containers.values()) if key == "status" else containers
                containers = [c for c in pool if key == "status" and c.status == val
                              or key == "name" and val in c.name or key == "network" and val in c.networks]
        if "-q" in args or "-aq" in args or "-qa" in args:
            pool = self.containers.values() if "a" in "".join(a for a in args if a.startswith("-")) else containers
            return "".join(c.id + "\n" for c in pool), 0
        if not containers:
            return "CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES\n", 0

        lines = ["CONTAINER ID   IMAGE                COMMAND                  CREATED         STATUS         PORTS                    NAMES"]
        for c in containers:
            ports_str = ", ".join(f"0.0.0.0:{pb.host_port}->{pb.container_port}/{pb.protocol}" for pb in c.ports) or "—"
            cmd_str = " ".join(c.command) if c.command else (c.image.layers[-1].instruction if c.image.layers else "—")
            if len(cmd_str) > 40:
                cmd_str = cmd_str[:37] + "..."
            status = c.status
            if c.status == "stopped":
                status = f"Exited ({c.exit_code})"
            lines.append(f"{c.id}   {c.image.full_name:<20} {cmd_str:<24} 5 min ago      {status:<14} {ports_str:<22} {c.name}")

        return "\n".join(lines) + "\n", 0

    def cmd_logs(self, args: list[str]) -> tuple[str, int]:
        """docker logs [OPTIONS] CONTAINER"""
        if not args:
            return "", 1
        tail, names, i = None, [], 0
        while i < len(args):
            key, eq, val = args[i].partition("=")
            if key in ("--tail", "-n"):
                if not eq:
                    i += 1
                    val = args[i] if i < len(args) else ""
                tail = None if val == "all" else int(val)
            elif not args[i].startswith("-"):
                names.append(args[i])
            i += 1
        container = self._must(names[0] if names else "")
        lines = container.logs if tail is None else container.logs[-tail:] if tail else []
        return "\n".join(lines) + "\n", 0

    def cmd_stop(self, args: list[str]) -> tuple[str, int]:
        """docker stop [OPTIONS] CONTAINER [CONTAINER...]"""
        if not args:
            raise DockerError('"docker stop" requires at least 1 argument')
        for name_or_id in args:
            container = self._find_container(name_or_id)
            if not container:
                raise NoSuchContainer(f"No such container: {name_or_id}")
            if container.status == "running":
                container.status = "stopped"
                container.finished_at = "2026-11-20T10:05:00Z"
                container.exit_code = 0
                # Release ports
                for pb in container.ports:
                    self._used_host_ports.discard(pb.host_port)
        return "\n".join(args) + "\n", 0

    def cmd_rm(self, args: list[str]) -> tuple[str, int]:
        """docker rm [OPTIONS] CONTAINER [CONTAINER...]"""
        force = "-f" in args or "--force" in args
        targets = [a for a in args if not a.startswith("-")]
        if not targets:
            return "", 1

        for name_or_id in targets:
            container = self._find_container(name_or_id)
            if not container:
                raise NoSuchContainer(f"No such container: {name_or_id}")
            if container.status == "running" and not force:
                raise DockerError(f"You cannot remove a running container {container.id}. Stop the container before removing or use -f")
            # Release ports
            for pb in container.ports:
                self._used_host_ports.discard(pb.host_port)
            # Remove from network
            for net in self.networks.values():
                if container.id in net.containers:
                    net.containers.remove(container.id)
            del self.containers[container.id]
        return "\n".join(targets) + "\n", 0

    def cmd_images(self, args: list[str]) -> tuple[str, int]:
        """docker images [OPTIONS] [REPOSITORY[:TAG]]"""
        lines = ["REPOSITORY          TAG       IMAGE ID       CREATED       SIZE"]
        for img in self.images.values():
            size_mb = img.size / (1024 * 1024)
            lines.append(f"{img.name:<18} {img.tag:<9} {img.layers[0].id if img.layers else 'sha256:0':<14} 5 min ago      {size_mb:.1f}MB")
        return "\n".join(lines) + "\n", 0

    def cmd_pull(self, args: list[str]) -> tuple[str, int]:
        """docker pull [OPTIONS] NAME[:TAG]"""
        if not args:
            return "", 1
        ref = args[0]
        name, tag = self._parse_image_ref(ref)
        key = f"{name}:{tag}"
        if key in self.images:
            return f"Status: Image is up to date for {ref}\n", 0
        known = ("nginx", "redis", "postgres", "python", "alpine", "ubuntu", "node", "ship/")
        if not name.startswith(known):
            raise ImageNotFound(f"pull access denied for {name}, repository does not exist or may require 'docker login'")
        img = Image(name=name, tag=tag)
        img.layers = [ImageLayer(id=self._layer_id(f"PULL {key}"), instruction=f"PULL {key}", size=48 * 1024 * 1024)]
        img.size = 48 * 1024 * 1024
        self.images[key] = img
        # Simulate pulling
        return f"Pulling from {name}\nDigest: sha256:abcdef123456\nStatus: Downloaded newer image for {ref}\n", 0

    def cmd_build(self, args: list[str]) -> tuple[str, int]:
        """docker build [OPTIONS] PATH | URL | -"""
        # Simplified: parse -t tag and Dockerfile content from stdin or context
        tag = None
        i = 0
        while i < len(args):
            if args[i] == "-t" and i + 1 < len(args):
                tag = args[i + 1]
                i += 2
            else:
                i += 1
        if not tag:
            raise BuildError("requires a tag with -t")

        if not any(not a.startswith("-") for k, a in enumerate(args) if k == 0 or args[k - 1] not in ("-t", "--tag", "-f")):
            raise BuildError('"docker build" requires exactly 1 argument: контекст сборки, обычно точка')
        name, ver = self._parse_image_ref(tag)
        img = Image(name=name, tag=ver)
        img.layers = [ImageLayer(id=self._layer_id(x), instruction=x, size=n) for x, n in (
            ("FROM ship/base", 1536 * 1024), ("COPY app.py /app", 2048), ("EXPOSE 8080", 0),
            ('CMD ["python", "app.py"]', 0))]
        img.size = sum(x.size for x in img.layers)
        self.images[img.full_name] = img
        # Simulate build with cache
        lines = [
            "Sending build context to Docker daemon  2.56kB",
            "Step 1/4 : FROM ship/base",
            " ---> " + self._layer_id("FROM ship/base"),
            "Step 2/4 : COPY app.py /app",
            " ---> Using cache",
            " ---> " + self._layer_id("COPY app.py /app"),
            "Step 3/4 : EXPOSE 8080",
            " ---> Using cache",
            " ---> " + self._layer_id("EXPOSE 8080"),
            "Step 4/4 : CMD [\"python\", \"app.py\"]",
            " ---> Running in abcdef123456",
            " ---> " + self._layer_id("CMD [\"python\", \"app.py\"]"),
            f"Successfully built {self._layer_id('final')[:12]}",
            f"Successfully tagged {tag}",
        ]
        return "\n".join(lines) + "\n", 0

    def cmd_port(self, args: list[str]) -> tuple[str, int]:
        """docker port CONTAINER [PRIVATE_PORT[/PROTO]]"""
        if not args:
            return "", 1
        container = self._find_container(args[0])
        if not container:
            raise NoSuchContainer(f"No such container: {args[0]}")
        if not container.ports:
            return "", 0
        lines = []
        for pb in container.ports:
            lines.append(f"{pb.container_port}/{pb.protocol} -> 0.0.0.0:{pb.host_port}")
        return "\n".join(lines) + "\n", 0

    def cmd_volume_ls(self, args: list[str]) -> tuple[str, int]:
        """docker volume ls"""
        lines = ["DRIVER    VOLUME NAME"]
        for vol in self.volumes.values():
            lines.append(f"{vol.driver:<9} {vol.name}")
        return "\n".join(lines) + "\n", 0

    def cmd_volume_create(self, args: list[str]) -> tuple[str, int]:
        """docker volume create [OPTIONS] [VOLUME]"""
        name = None
        for a in args:
            if not a.startswith("-"):
                name = a
                break
        if not name:
            name = f"vol_{uuid.uuid4().hex[:8]}"
        if name in self.volumes:
            raise DockerError(f"volume {name} already exists")
        vol = Volume(name=name, mountpoint=f"/var/lib/docker/volumes/{name}/_data")
        self.volumes[name] = vol
        return name + "\n", 0

    def cmd_volume_rm(self, args: list[str]) -> tuple[str, int]:
        """docker volume rm [OPTIONS] VOLUME [VOLUME...]"""
        for name in args:
            if name not in self.volumes:
                raise VolumeNotFound(f"No such volume: {name}")
            del self.volumes[name]
        return "\n".join(args) + "\n", 0

    def cmd_network_ls(self, args: list[str]) -> tuple[str, int]:
        """docker network ls"""
        lines = ["NETWORK ID     NAME      DRIVER    SCOPE"]
        for net in self.networks.values():
            lines.append(f"{net.name[:12]:<14} {net.name:<9} {net.driver:<9} local")
        return "\n".join(lines) + "\n", 0

    def cmd_network_create(self, args: list[str]) -> tuple[str, int]:
        """docker network create [OPTIONS] NETWORK"""
        name = None
        driver = "bridge"
        i = 0
        while i < len(args):
            if args[i] == "-d" and i + 1 < len(args):
                driver = args[i + 1]
                i += 2
            elif not args[i].startswith("-"):
                name = args[i]
                i += 1
            else:
                i += 1
        if not name:
            raise DockerError("network name is required")
        if name in self.networks:
            raise DockerError(f"network with name {name} already exists")
        net = Network(name=name, driver=driver)
        self.networks[name] = net
        return name + "\n", 0

    def cmd_compose_up(self, args: list[str]) -> tuple[str, int]:
        """docker compose up [OPTIONS] [SERVICE...]"""
        detached = "-d" in args or "--detach" in args
        services = [a for a in args if not a.startswith("-")]

        if not services:
            services = ["orion", "lab", "base"]

        outputs = []
        for svc in services:
            if svc not in self.SHIP_IMAGES:
                raise ComposeError(f"Service {svc} not defined in compose file")
            ref = self.SHIP_IMAGES[svc]
            name = f"compose_{svc}"
            # Check if already running
            existing = None
            for c in self.containers.values():
                if c.name == name and c.status == "running":
                    existing = c
                    break
            if existing:
                outputs.append(f"Container {name}  Running")
                continue

            # Run detached
            try:
                out, _ = self.cmd_run(["--name", name, "-d", ref])
                outputs.append(f"Container {name}  Started")
            except Exception as e:
                raise ComposeError(str(e))

        return "\n".join(outputs) + "\n", 0

    def cmd_compose_down(self, args: list[str]) -> tuple[str, int]:
        """docker compose down [OPTIONS]"""
        volumes = "-v" in args or "--volumes" in args
        removed = []
        for cid, c in list(self.containers.items()):
            if c.name.startswith("compose_"):
                if c.status == "running":
                    self.cmd_stop([cid])
                self.cmd_rm([cid])
                removed.append(c.name)
        if volumes:
            for name in list(self.volumes.keys()):
                if name.startswith("compose_"):
                    del self.volumes[name]
                    removed.append(f"volume {name}")
        return "\n".join(removed) + "\n" if removed else "Nothing to remove\n", 0

    def cmd_compose_ps(self, args: list[str]) -> tuple[str, int]:
        """docker compose ps"""
        lines = ["NAME                IMAGE                COMMAND                  SERVICE             CREATED         STATUS         PORTS"]
        for c in self.containers.values():
            if c.name.startswith("compose_"):
                svc = c.name.replace("compose_", "")
                ports_str = ", ".join(f"{pb.host_port}:{pb.container_port}" for pb in c.ports) or "—"
                lines.append(f"{c.name:<18} {c.image.full_name:<20} {' '.join(c.command)[:24]:<24} {svc:<17} 5 min ago      {c.status:<14} {ports_str}")
        return "\n".join(lines) + "\n", 0

    def cmd_system_prune(self, args: list[str]) -> tuple[str, int]:
        """docker system prune [OPTIONS]"""
        removed_containers = 0
        removed_images = 0
        removed_volumes = 0
        removed_networks = 0

        # Remove stopped containers
        for cid, c in list(self.containers.items()):
            if c.status != "running":
                self.cmd_rm([cid])
                removed_containers += 1

        # Remove unused images (not referenced by any container)
        used_images = {c.image.full_name for c in self.containers.values()}
        for key, img in list(self.images.items()):
            if key not in used_images and not key.startswith("ship/"):
                del self.images[key]
                removed_images += 1

        # Remove unused volumes
        used_volumes = set()
        for c in self.containers.values():
            for vm in c.volumes:
                if vm.type == "volume":
                    used_volumes.add(vm.source)
        for name in list(self.volumes.keys()):
            if name not in used_volumes:
                del self.volumes[name]
                removed_volumes += 1

        # Remove unused networks (except bridge)
        for name in list(self.networks.keys()):
            if name != "bridge" and not self.networks[name].containers:
                del self.networks[name]
                removed_networks += 1

        return (
            f"Deleted Containers: {removed_containers}\n"
            f"Deleted Images: {removed_images}\n"
            f"Deleted Volumes: {removed_volumes}\n"
            f"Deleted Networks: {removed_networks}\n"
            f"Total reclaimed space: 0B\n"
        ), 0

    # ─── Диагностика и жизненный цикл ───────────────────────────────────

    #: Файлы проекта рядом с терминалом: их читают миссии про сборку и compose.
    HOST_FILES = {
        "Dockerfile": 'FROM ship/base\nWORKDIR /app\nCOPY app.py /app\nEXPOSE 8080\nCMD ["python", "app.py"]\n',
        "app.py": 'print("ship app started")\n',
        "compose.yml": ("services:\n  orion:\n    image: ship/orion\n    ports: [\"9000:9000\"]\n    depends_on: [base]\n"
                        "  lab:\n    image: ship/lab\n  base:\n    image: ship/base\n    volumes: [db_data:/var/lib/data]\n"
                        "volumes:\n  db_data:\n"),
        ".dockerignore": ".git\nnode_modules\n*.log\n.env\n",
    }

    def _host(self, tokens: list[str]) -> tuple[str, int]:
        if tokens[0] == "pwd":
            return "/home/orion/app\n", 0
        if tokens[0] == "ls":
            hidden = any("a" in t for t in tokens[1:] if t.startswith("-"))
            return "".join(n + "\n" for n in sorted(self.HOST_FILES) if hidden or not n.startswith(".")), 0
        out = ""
        for name in tokens[1:]:
            if name.removeprefix("./") not in self.HOST_FILES:
                return f"cat: {name}: No such file or directory\n", 1
            out += self.HOST_FILES[name.removeprefix("./")]
        return out, 0

    def _must(self, ref: str) -> Container:
        if not ref:
            raise DockerError("не указан контейнер (requires at least 1 argument)")
        container = self._find_container(ref)
        if not container:
            raise NoSuchContainer(f"No such container: {ref}")
        return container

    @staticmethod
    def _names(args: list[str]) -> list[str]:
        return [a for a in args if not a.startswith("-")]

    def cmd_start(self, args: list[str]) -> tuple[str, int]:
        """docker start CONTAINER [CONTAINER...]"""
        for ref in self._names(args) or [""]:
            c = self._must(ref)
            if c.status != "running":
                for pb in c.ports:
                    if pb.host_port in self._used_host_ports:
                        raise PortAlreadyAllocated(f"Bind for 0.0.0.0:{pb.host_port} failed: port is already allocated")
                    self._used_host_ports.add(pb.host_port)
                c.status, c.exit_code = "running", 0
                c.logs += self._generate_startup_logs(c)
        return "\n".join(self._names(args)) + "\n", 0

    def cmd_restart(self, args: list[str]) -> tuple[str, int]:
        names = self._names(args)
        for ref in names or [""]:
            self.cmd_stop([self._must(ref).id])
        return self.cmd_start(names)

    def cmd_kill(self, args: list[str]) -> tuple[str, int]:
        out = self.cmd_stop([self._must(ref).id for ref in self._names(args) or [""]])
        for ref in self._names(args):
            self._must(ref).exit_code = 137
        return "\n".join(self._names(args)) + "\n", out[1]

    def cmd_rename(self, args: list[str]) -> tuple[str, int]:
        if len(args) != 2:
            raise DockerError('"docker rename" requires exactly 2 arguments')
        self._must(args[0]).name = args[1]
        return "", 0

    def _inside(self, c: Container, cmd: list[str]) -> tuple[str, int]:
        """Несколько обычных команд внутри контейнера."""
        if cmd and cmd[0] in ("sh", "bash") and "-c" in cmd:
            cmd = shlex.split(cmd[cmd.index("-c") + 1])
        head = cmd[0] if cmd else ""
        short = c.image.name.rpartition("/")[2]
        if head in ("sh", "bash"):
            return ("(оболочка внутри контейнера; в тренажёре выполняй команды сразу: "
                    f"docker exec {c.name} ls /app)\n"), 0
        if head in ("env", "printenv"):
            env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOSTNAME": c.id, **c.env}
            if len(cmd) > 1:
                return (env[cmd[1]] + "\n", 0) if cmd[1] in env else ("", 1)
            return "".join(f"{k}={v}\n" for k, v in env.items()), 0
        if head == "ls":
            path = next((a for a in cmd[1:] if not a.startswith("-")), "/")
            mounts = {v.target.rstrip("/"): "data.db\n" for v in c.volumes}
            return {"/": "app\nbin\netc\nusr\nvar\n", "/app": f"{short}\nconfig.yml\nlog.txt\n", **mounts}.get(
                path.rstrip("/") or "/", f"ls: {path}: No such file or directory\n"), 0
        if head in ("ping", "curl", "getent"):
            host = next((a for a in reversed(cmd) if not a.startswith("-") and a not in ("hosts",)), "")
            host = re.sub(r"^https?://|[:/].*$", "", host)
            mates = [x for x in self.containers.values() if x is not c and x.status == "running" and x.name == host
                     and any(n in c.networks and n != "bridge" for n in x.networks)]
            if host == "localhost" or mates:
                return (f"PING {host} (172.18.0.3): 56 data bytes\n64 bytes from 172.18.0.3: seq=0 ttl=64 time=0.08 ms\n"
                        if head == "ping" else f"hello from {host}\n"), 0
            return f"{head}: bad address '{host}' (контейнеры находят друг друга по имени только в общей своей сети)\n", 1
        simple = {"whoami": "root\n", "hostname": c.id + "\n", "pwd": "/app\n", "date": "Fri Nov 20 10:00:00 UTC 2026\n",
                  "ps": f"PID   USER     COMMAND\n1     root     ./{short}\n"}
        if head in simple:
            return simple[head], 0
        if head == "echo":
            return " ".join(cmd[1:]) + "\n", 0
        if head == "cat":
            path = cmd[-1]
            texts = {"/app/config.yml": f"module: {short}\n", "/app/log.txt": "\n".join(c.logs) + "\n",
                     "/etc/os-release": 'NAME="Alpine Linux"\n'}
            return (texts[path], 0) if path in texts else (f"cat: {path}: No such file or directory\n", 1)
        return f'OCI runtime exec failed: exec: "{head}": executable file not found in $PATH\n', 127

    def cmd_exec(self, args: list[str]) -> tuple[str, int]:
        """docker exec [OPTIONS] CONTAINER COMMAND [ARG...]"""
        i = 0
        while i < len(args) and args[i].startswith("-"):
            i += 2 if args[i] in ("-u", "--user", "-e", "-w") else 1
        if i >= len(args):
            raise DockerError('"docker exec" requires at least 2 arguments: контейнер и команда')
        c = self._must(args[i])
        if c.status != "running":
            raise ContainerNotRunning(f"Container {c.name} is not running")
        if not args[i + 1:]:
            raise DockerError('"docker exec" requires at least 2 arguments: контейнер и команда')
        return self._inside(c, args[i + 1:])

    def _describe(self, c: Container) -> dict:
        return {
            "Id": c.id, "Name": "/" + c.name, "Image": c.image.full_name,
            "State": {"Status": {"stopped": "exited"}.get(c.status, c.status), "Running": c.status == "running",
                      "ExitCode": c.exit_code},
            "Config": {"Env": [f"{k}={v}" for k, v in c.env.items()], "Cmd": c.command, "Labels": c.labels},
            "HostConfig": {"RestartPolicy": {"Name": c.restart}, "Memory": c.memory or 0},
            "Mounts": [{"Type": v.type, "Source": v.source, "Destination": v.target, "RW": not v.read_only} for v in c.volumes],
            "NetworkSettings": {"Networks": {n: {"IPAddress": "172.18.0.3" if n != "bridge" else "172.17.0.2"} for n in c.networks},
                                "Ports": {f"{p.container_port}/{p.protocol}": [{"HostPort": str(p.host_port)}] for p in c.ports}},
        }

    def cmd_inspect(self, args: list[str]) -> tuple[str, int]:
        """docker inspect [-f ШАБЛОН] ИМЯ"""
        fmt, names, i = "", [], 0
        while i < len(args):
            key, eq, val = args[i].partition("=")
            if key in ("-f", "--format"):
                if not eq:
                    i += 1
                    val = args[i] if i < len(args) else ""
                fmt = val
            else:
                names.append(args[i])
            i += 1
        out = []
        for ref in names or [""]:
            c = self._find_container(ref) if ref else None
            if c:
                out.append(self._describe(c))
            elif ref in self.networks:
                out.append(self._net_info(ref))
            elif ref in self.volumes:
                out.append(self._vol_info(ref))
            else:
                img = self.images.get(":".join(self._parse_image_ref(ref)))
                if img is None:
                    raise DockerError(f"No such object: {ref}")
                out.append({"RepoTags": [img.full_name], "Size": img.size,
                            "RootFS": {"Layers": [x.id for x in img.layers]}, "Config": {"Cmd": img.layers[-1].instruction}})
        if fmt:
            def value(data, m):
                cur = data
                for part in filter(None, m[1].split(".")):
                    if not isinstance(cur, dict) or part not in cur:
                        raise DockerError(f"template parsing error: map has no entry for key \"{part}\"")
                    cur = cur[part]
                return cur if isinstance(cur, str) else json.dumps(cur)
            return "".join(re.sub(r"\{\{\s*(?:json\s+)?(\.[\w.]*)\s*\}\}", lambda m, d=d: value(d, m), fmt) + "\n" for d in out), 0
        return json.dumps(out, indent=4, ensure_ascii=False) + "\n", 0

    def cmd_stats(self, args: list[str]) -> tuple[str, int]:
        rows = [c for c in self.containers.values() if c.status == "running"]
        return "CONTAINER ID   NAME            CPU %     MEM USAGE / LIMIT\n" + "".join(
            f"{c.id:<14} {c.name:<15} {0.4 + i:.2f}%     {38 + 11 * i}MiB / {c.memory or '7.6GiB'}\n" for i, c in enumerate(rows)), 0

    def cmd_top(self, args: list[str]) -> tuple[str, int]:
        c = self._must(self._names(args)[0] if self._names(args) else "")
        return f"UID    PID    CMD\nroot   4021   ./{c.image.name.rpartition('/')[2]}\n", 0

    def cmd_cp(self, args: list[str]) -> tuple[str, int]:
        names = self._names(args)
        if len(names) != 2 or (":" in names[0]) == (":" in names[1]):
            raise DockerError("вид команды: docker cp КОНТЕЙНЕР:ПУТЬ ПУТЬ или docker cp ПУТЬ КОНТЕЙНЕР:ПУТЬ")
        c = self._must((names[0] if ":" in names[0] else names[1]).partition(":")[0])
        return f"Successfully copied 2.05kB {'from' if ':' in names[0] else 'to'} {c.name}\n", 0

    # образы
    def cmd_tag(self, args: list[str]) -> tuple[str, int]:
        if len(args) != 2:
            raise DockerError('"docker tag" requires exactly 2 arguments: исходный образ и новое имя')
        src = self._get_image(args[0])
        name, tag = self._parse_image_ref(args[1])
        self.images[f"{name}:{tag}"] = Image(name=name, tag=tag, size=src.size, layers=list(src.layers))
        return "", 0

    def cmd_rmi(self, args: list[str]) -> tuple[str, int]:
        out = ""
        for ref in self._names(args):
            img = self._get_image(ref)
            users = [c for c in self.containers.values() if c.image.full_name == img.full_name]
            if users and "-f" not in args:
                raise DockerError(f"conflict: unable to remove repository reference \"{ref}\" - container {users[0].id} is using it")
            del self.images[img.full_name]
            out += f"Untagged: {img.full_name}\n"
        return out, 0

    def cmd_push(self, args: list[str]) -> tuple[str, int]:
        img = self._get_image(self._names(args)[0] if self._names(args) else "")
        return f"The push refers to repository [docker.io/{img.name}]\n{img.tag}: digest: sha256:abcdef123456 size: 1573\n", 0

    def cmd_history(self, args: list[str]) -> tuple[str, int]:
        img = self._get_image(self._names(args)[0] if self._names(args) else "")
        return "IMAGE          CREATED BY                      SIZE\n" + "".join(
            f"{x.id[7:19]:<14} {x.instruction:<31} {x.size}B\n" for x in reversed(img.layers)), 0

    def cmd_image_prune(self, args: list[str]) -> tuple[str, int]:
        used = {c.image.full_name for c in self.containers.values()}
        gone = [k for k in self.images if k not in used and not k.startswith("ship/")] if "-a" in args else []
        for k in gone:
            del self.images[k]
        return f"Deleted Images: {len(gone)}\n", 0

    def cmd_container_prune(self, args: list[str]) -> tuple[str, int]:
        gone = [cid for cid, c in self.containers.items() if c.status != "running"]
        if gone:
            self.cmd_rm(gone)
        return f"Deleted Containers: {len(gone)}\n", 0

    def cmd_system_df(self, args: list[str]) -> tuple[str, int]:
        run = sum(c.status == "running" for c in self.containers.values())
        size = sum(i.size for i in self.images.values()) / 1024 / 1024
        return ("TYPE            TOTAL     ACTIVE    SIZE\n"
                f"Images          {len(self.images):<9} {len({c.image.full_name for c in self.containers.values()}):<9} {size:.1f}MB\n"
                f"Containers      {len(self.containers):<9} {run:<9} 0B\nLocal Volumes   {len(self.volumes):<9} 0         0B\n"), 0

    # сети и тома
    def _net(self, name: str) -> Network:
        if name not in self.networks:
            raise NetworkNotFound(f"network {name} not found")
        return self.networks[name]

    def _net_info(self, name: str) -> dict:
        net = self._net(name)
        return {"Name": name, "Driver": net.driver, "Containers": {
            cid: {"Name": self.containers[cid].name} for cid in net.containers if cid in self.containers}}

    def _vol_info(self, name: str) -> dict:
        if name not in self.volumes:
            raise VolumeNotFound(f"No such volume: {name}")
        v = self.volumes[name]
        return {"Name": v.name, "Driver": v.driver, "Mountpoint": v.mountpoint}

    def cmd_network_inspect(self, args: list[str]) -> tuple[str, int]:
        return json.dumps([self._net_info(n) for n in self._names(args)], indent=4) + "\n", 0

    def cmd_volume_inspect(self, args: list[str]) -> tuple[str, int]:
        return json.dumps([self._vol_info(n) for n in self._names(args)], indent=4) + "\n", 0

    def cmd_network_connect(self, args: list[str]) -> tuple[str, int]:
        if len(self._names(args)) != 2:
            raise DockerError("вид команды: docker network connect СЕТЬ КОНТЕЙНЕР")
        net, c = self._net(self._names(args)[0]), self._must(self._names(args)[1])
        if c.id not in net.containers:
            net.containers.append(c.id)
            c.networks.append(net.name)
        return "", 0

    def cmd_network_disconnect(self, args: list[str]) -> tuple[str, int]:
        if len(self._names(args)) != 2:
            raise DockerError("вид команды: docker network disconnect СЕТЬ КОНТЕЙНЕР")
        net, c = self._net(self._names(args)[0]), self._must(self._names(args)[1])
        if c.id in net.containers:
            net.containers.remove(c.id)
            c.networks.remove(net.name)
        return "", 0

    def cmd_network_rm(self, args: list[str]) -> tuple[str, int]:
        for name in self._names(args):
            if self._net(name).containers:
                raise DockerError(f"error while removing network: network {name} has active endpoints")
            del self.networks[name]
        return "\n".join(self._names(args)) + "\n", 0

    def cmd_volume_prune(self, args: list[str]) -> tuple[str, int]:
        used = {v.source for c in self.containers.values() for v in c.volumes}
        gone = [v for v in self.volumes if v not in used]
        for v in gone:
            del self.volumes[v]
        return f"Deleted Volumes: {len(gone)}\n", 0

    def cmd_compose_logs(self, args: list[str]) -> tuple[str, int]:
        want = self._names(args)
        rows = [c for c in self.containers.values() if c.name.startswith("compose_") and (not want or c.name[8:] in want)]
        return "".join(f"{c.name[8:]}  | {ln}\n" for c in rows for ln in c.logs), 0

    def cmd_compose_exec(self, args: list[str]) -> tuple[str, int]:
        names = [a for a in args if a not in ("-it", "-T", "-i", "-t")]
        return self.cmd_exec([f"compose_{names[0]}", *names[1:]]) if names else ("не указан сервис\n", 1)

    def cmd_compose_restart(self, args: list[str]) -> tuple[str, int]:
        rows = [c for c in self.containers.values() if c.name.startswith("compose_") and (not args or c.name[8:] in args)]
        for c in rows:
            self.cmd_restart([c.id])
        return "".join(f"Container {c.name}  Started\n" for c in rows), 0

    def cmd_compose_config(self, args: list[str]) -> tuple[str, int]:
        return self.HOST_FILES["compose.yml"], 0

    # ─── Main entry point ──────────────────────────────────────────────

    def execute(self, command_line: str) -> tuple[str, int]:
        """Execute a docker command line string."""
        try:
            tokens = shlex.split(command_line.strip())
        except ValueError as e:
            return f"docker: {e}\n", 1

        if tokens and tokens[0] in ("cat", "ls", "pwd"):
            return self._host(tokens)
        if not tokens or tokens[0] != "docker":
            return "docker: invalid command\n", 1

        if len(tokens) < 2:
            return "docker: \"docker\" requires a command\n", 1

        subcmd = tokens[1]
        args = tokens[2:]

        # Handle compose subcommands
        if subcmd == "compose":
            if not args:
                return "docker compose: \"compose\" requires a command\n", 1
            compose_cmd = args[0]
            compose_args = args[1:]
            method_name = f"cmd_compose_{compose_cmd.replace('-', '_')}"
            method = getattr(self, method_name, None)
            if not method:
                return f"docker compose: '{compose_cmd}' is not a docker compose command.\n", 1
            try:
                return method(compose_args)
            except DockerError as e:
                return f"docker: {e.message}\n", 1
            except Exception as e:
                return f"docker: {e}\n", 1

        aliases = {("container", "ls"): "ps", ("container", "rm"): "rm", ("container", "stop"): "stop",
                   ("container", "start"): "start", ("container", "logs"): "logs", ("image", "ls"): "images",
                   ("image", "rm"): "rmi", ("image", "pull"): "pull", ("image", "build"): "build"}
        if args and (subcmd, args[0]) in aliases:
            return self.execute(shlex.join(["docker", aliases[subcmd, args[0]], *args[1:]]))
        if subcmd in ("--version", "-v", "version"):
            return "Docker version 27.3.1, build ce12230\n", 0

        # Handle subcommands with two-word commands (volume create, network create, system prune, etc.)
        if subcmd in ("volume", "network", "system", "image", "container") and args:
            sub_subcmd = args[0]
            sub_args = args[1:]
            method_name = f"cmd_{subcmd}_{sub_subcmd.replace('-', '_')}"
            method = getattr(self, method_name, None)
            if method:
                try:
                    return method(sub_args)
                except DockerError as e:
                    return f"docker: {e.message}\n", 1
                except Exception as e:
                    return f"docker: {e}\n", 1

        # Regular docker commands
        method_name = f"cmd_{subcmd.replace('-', '_')}"
        method = getattr(self, method_name, None)
        if not method:
            return f"docker: '{subcmd}' is not a docker command.\nSee 'docker --help'.\n", 1

        try:
            return method(args)
        except DockerError as e:
            return f"docker: {e.message}\n", 1
        except Exception as e:
            return f"docker: {e}\n", 1

    # ─── State serialization ───────────────────────────────────────────

    def to_dict(self) -> dict[str, Any]:
        """Serialize simulator state for sandbox persistence."""
        return {
            "images": {k: {"name": v.name, "tag": v.tag, "size": v.size, "layers": [{"id": l.id, "instruction": l.instruction, "size": l.size, "cached": l.cached} for l in v.layers]} for k, v in self.images.items()},
            "containers": {k: {"id": v.id, "name": v.name, "image": v.image.full_name, "command": v.command, "status": v.status, "ports": [{"host_port": p.host_port, "container_port": p.container_port, "protocol": p.protocol} for p in v.ports], "volumes": [{"source": vm.source, "target": vm.target, "read_only": vm.read_only, "type": vm.type} for vm in v.volumes], "networks": v.networks, "env": v.env, "labels": v.labels, "logs": v.logs, "exit_code": v.exit_code, "restart": v.restart, "memory": v.memory} for k, v in self.containers.items()},
            "networks": {k: {"name": v.name, "driver": v.driver, "containers": v.containers, "subnet": v.subnet, "gateway": v.gateway} for k, v in self.networks.items()},
            "volumes": {k: {"name": v.name, "driver": v.driver, "mountpoint": v.mountpoint, "labels": v.labels} for k, v in self.volumes.items()},
            "used_host_ports": list(self._used_host_ports),
            "disk_usage": self._disk_usage,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "DockerSimulator":
        """Deserialize simulator state."""
        sim = cls.__new__(cls)
        sim.images = {}
        for k, v in data.get("images", {}).items():
            img = Image(name=v["name"], tag=v["tag"], size=v["size"])
            img.layers = [ImageLayer(**l) for l in v["layers"]]
            sim.images[k] = img

        sim.containers = {}
        for k, v in data.get("containers", {}).items():
            img = sim.images.get(v["image"])
            if not img:
                img = Image(name=v["image"].split(":")[0], tag=v["image"].split(":")[1] if ":" in v["image"] else "latest")
            c = Container(
                id=v["id"],
                name=v["name"],
                image=img,
                command=v["command"],
                status=v["status"],
                ports=[PortBinding(**p) for p in v["ports"]],
                volumes=[VolumeMount(**vm) for vm in v["volumes"]],
                networks=v["networks"],
                env=v["env"],
                labels=v["labels"],
                logs=v["logs"],
                exit_code=v["exit_code"],
                restart=v.get("restart", "no"),
                memory=v.get("memory", ""),
            )
            sim.containers[k] = c

        sim.networks = {}
        for k, v in data.get("networks", {}).items():
            sim.networks[k] = Network(**v)

        sim.volumes = {}
        for k, v in data.get("volumes", {}).items():
            sim.volumes[k] = Volume(**v)

        sim._used_host_ports = set(data.get("used_host_ports", []))
        sim._disk_usage = data.get("disk_usage", 0)
        sim._layer_cache = {}
        return sim


class _RunParser:
    """Parser for docker run arguments."""

    def __init__(self) -> None:
        self.detach = False
        self.name: str | None = None
        self.ports: list[PortBinding] = []
        self.volumes: list[VolumeMount] = []
        self.env: dict[str, str] = {}
        self.labels: dict[str, str] = {}
        self.command: list[str] = []
        self.image: str = ""
        self.network = ""
        self.restart = "no"
        self.memory = ""
        self.rm = False

    def parse(self, args: list[str]) -> "_RunParser":
        i = 0
        while i < len(args):
            arg = args[i]
            if arg in ("-d", "--detach"):
                self.detach = True
                i += 1
            elif arg in ("--name", "-n"):
                i += 1
                if i < len(args):
                    self.name = args[i]
                i += 1
            elif arg in ("-p", "--publish"):
                i += 1
                if i < len(args):
                    self.ports.append(self._parse_port(args[i]))
                i += 1
            elif arg in ("-v", "--volume"):
                i += 1
                if i < len(args):
                    self.volumes.append(self._parse_volume(args[i]))
                i += 1
            elif arg in ("-e", "--env"):
                i += 1
                if i < len(args):
                    k, _, v = args[i].partition("=")
                    self.env[k] = v
                i += 1
            elif arg in ("--label",):
                i += 1
                if i < len(args):
                    k, _, v = args[i].partition("=")
                    self.labels[k] = v
                i += 1
            elif arg == "--rm":
                self.rm = True
                i += 1
            elif arg.partition("=")[0] in ("--network", "--net", "--restart", "--memory", "-m"):
                key, eq, val = arg.partition("=")
                if not eq:
                    i += 1
                    val = args[i] if i < len(args) else ""
                field = {"--network": "network", "--net": "network", "--restart": "restart"}.get(key, "memory")
                setattr(self, field, val)
                i += 1
            elif arg in ("--mount", "--env-file", "--entrypoint", "-u", "--user", "-w", "--workdir", "--health-cmd",
                         "--cpus", "--hostname", "-h"):
                val = args[i + 1] if i + 1 < len(args) else ""
                if arg == "--mount":
                    opts = dict(x.partition("=")[::2] for x in val.split(","))
                    self.volumes.append(VolumeMount(source=opts.get("src", opts.get("source", "")),
                                                    target=opts.get("dst", opts.get("target", "")),
                                                    type=opts.get("type", "volume")))
                i += 2
            elif re.fullmatch(r"-[ditP]{2,}", arg):
                self.detach = self.detach or "d" in arg
                i += 1
            elif arg.startswith("-"):
                # Skip unknown flags
                i += 1
            else:
                # First non-flag is image
                self.image = arg
                i += 1
                self.command = args[i:]
                break
        if not self.image:
            raise DockerError('"docker run" requires at least 1 argument (не указан образ)')
        return self

    def _parse_port(self, spec: str) -> PortBinding:
        # Format: [host_ip:]host_port:container_port[/protocol]
        parts = spec.split(":")
        if len(parts) == 2:
            host_port = int(parts[0])
            container_part = parts[1]
        elif len(parts) == 3:
            host_port = int(parts[1])
            container_part = parts[2]
        else:
            raise ValueError(f"Invalid port spec: {spec}")

        if "/" in container_part:
            container_port, protocol = container_part.split("/")
        else:
            container_port, protocol = container_part, "tcp"
        return PortBinding(host_port=host_port, container_port=int(container_port), protocol=protocol)

    def _parse_volume(self, spec: str) -> VolumeMount:
        # Format: [source:]target[:ro]
        parts = spec.split(":")
        if len(parts) == 1:
            return VolumeMount(source=f"vol_{uuid.uuid4().hex[:8]}", target=parts[0], type="volume")
        elif len(parts) == 2:
            source, target = parts
            if source.startswith("/") or source.startswith(".") or source.startswith("~"):
                return VolumeMount(source=source, target=target, type="bind")
            return VolumeMount(source=source, target=target, type="volume")
        else:
            source, target, mode = parts[0], parts[1], parts[2]
            read_only = "ro" in mode
            if source.startswith("/") or source.startswith(".") or source.startswith("~"):
                return VolumeMount(source=source, target=target, read_only=read_only, type="bind")
            return VolumeMount(source=source, target=target, read_only=read_only, type="volume")