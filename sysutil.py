#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║  SysUtil v0.1 — Utilitário modular e personalizável para Linux   ║
║  Dependência única: python3-tk  (sudo apt install python3-tk)    ║
║  Config salva em:   ~/.config/sysutil/config.json                ║
║  Executar com:      python3 sysutil.py                           ║
╚══════════════════════════════════════════════════════════════════╝
"""
import sys, os, json, copy, re, subprocess, threading, signal, pty, select, uuid, platform, socket
from datetime import datetime
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

# core/theme.py — Paleta e fontes globais

BG        = "#0d0f18"
BG2       = "#141720"
BG3       = "#1e2130"
BG4       = "#252a3a"
ACCENT    = "#4f9cf9"
ACCENT2   = "#7c6af7"
ACCENT3   = "#f9a84f"
GREEN     = "#3dd68c"
YELLOW    = "#fbbf24"
RED       = "#f87171"
ORANGE    = "#fb923c"
TEXT      = "#dce4f5"
TEXT_DIM  = "#5a6585"
TEXT_MID  = "#8896bb"
BORDER    = "#232840"
BORDER2   = "#2e3555"
TERM_BG   = "#07090f"
TERM_FG   = "#90ffb0"
TERM_ERR  = "#ff7070"
TERM_CMD  = "#4f9cf9"
TERM_INFO = "#fbbf24"
TERM_DONE = "#3dd68c"
TERM_WARN = "#fb923c"

FONT_MONO  = "Courier New"
FONT_UI    = "TkDefaultFont"

def status_color(pct):
    if pct > 85: return RED
    if pct > 65: return YELLOW
    return GREEN


# core/config.py — Persistência de configurações em JSON


CONFIG_DIR  = os.path.expanduser("~/.config/sysutil")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

# ─── Defaults ────────────────────────────────────────────────────────────────

DEFAULT_SYSINFO_SECTIONS = [
    {
        "id": "hardware",
        "title": "🖥  Hardware",
        "enabled": True,
        "items": [
            {"id": "cpu_model",   "label": "CPU Modelo",    "cmd": "grep 'model name' /proc/cpuinfo | head -1 | cut -d: -f2 | xargs", "enabled": True},
            {"id": "cpu_cores",   "label": "Núcleos / Threads", "cmd": "echo \"$(nproc --all) núcleos / $(grep -c processor /proc/cpuinfo) threads\"", "enabled": True},
            {"id": "cpu_freq",    "label": "Frequência CPU",  "cmd": "grep 'cpu MHz' /proc/cpuinfo | head -1 | awk '{printf \"%.0f MHz\", $4}'", "enabled": True},
            {"id": "cpu_temp",    "label": "Temperatura CPU", "cmd": "cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null | awk '{printf \"%.1f°C\", $1/1000}' || sensors 2>/dev/null | grep -E 'Core 0|Tdie' | awk '{print $3}' | head -1 || echo 'N/A'", "enabled": True},
            {"id": "gpu",         "label": "GPU",             "cmd": "lspci 2>/dev/null | grep -iE 'vga|3d|display' | head -2 | sed 's/.*: //' | xargs || echo 'Não detectada'", "enabled": True},
            {"id": "ram_total",   "label": "RAM Total",       "cmd": "free -h | awk '/Mem/{print $2}'", "enabled": True},
            {"id": "ram_used",    "label": "RAM Usada",       "cmd": "free -h | awk '/Mem/{print $3 \" / \" $2 \" (\" int($3/$2*100) \"%)\"}'", "enabled": True},
            {"id": "swap",        "label": "Swap",            "cmd": "free -h | awk '/Swap/{if($2==\"0B\") print \"Sem swap\"; else print $3 \" / \" $2}'", "enabled": True},
            {"id": "disk_root",   "label": "Disco /",         "cmd": "df -h / | awk 'NR==2{print $3 \" / \" $2 \" (\" $5 \")\"}'", "enabled": True},
            {"id": "disk_all",    "label": "Todos os discos", "cmd": "df -h --output=target,size,used,pcent | grep -v tmpfs | grep -v udev", "enabled": False},
            {"id": "mobo",        "label": "Placa-mãe",       "cmd": "cat /sys/class/dmi/id/board_name 2>/dev/null || echo 'N/A'", "enabled": False},
            {"id": "bios",        "label": "BIOS/UEFI",       "cmd": "cat /sys/class/dmi/id/bios_version 2>/dev/null || echo 'N/A'", "enabled": False},
        ]
    },
    {
        "id": "os",
        "title": "🐧  Sistema Operacional",
        "enabled": True,
        "items": [
            {"id": "distro",      "label": "Distribuição",   "cmd": "lsb_release -d 2>/dev/null | cut -d: -f2 | xargs || grep PRETTY_NAME /etc/os-release | cut -d= -f2 | tr -d '\"'", "enabled": True},
            {"id": "kernel",      "label": "Kernel",         "cmd": "uname -r", "enabled": True},
            {"id": "arch",        "label": "Arquitetura",    "cmd": "uname -m", "enabled": True},
            {"id": "hostname",    "label": "Hostname",       "cmd": "hostname", "enabled": True},
            {"id": "user",        "label": "Usuário",        "cmd": "whoami", "enabled": True},
            {"id": "shell",       "label": "Shell",          "cmd": "echo $SHELL", "enabled": True},
            {"id": "desktop",     "label": "Desktop",        "cmd": "echo ${XDG_CURRENT_DESKTOP:-${DESKTOP_SESSION:-N/A}}", "enabled": True},
            {"id": "uptime",      "label": "Uptime",         "cmd": "uptime -p 2>/dev/null || uptime", "enabled": True},
            {"id": "datetime",    "label": "Data / Hora",    "cmd": "date '+%Y-%m-%d  %H:%M:%S'", "enabled": True},
            {"id": "timezone",    "label": "Timezone",       "cmd": "timedatectl 2>/dev/null | grep 'Time zone' | awk '{print $3}' || cat /etc/timezone 2>/dev/null", "enabled": False},
            {"id": "locale",      "label": "Locale",         "cmd": "locale | grep LANG= | cut -d= -f2", "enabled": False},
        ]
    },
    {
        "id": "packages",
        "title": "📦  Pacotes",
        "enabled": True,
        "items": [
            {"id": "pkg_count",   "label": "Instalados",     "cmd": "dpkg -l 2>/dev/null | grep -c '^ii' || rpm -qa 2>/dev/null | wc -l || pacman -Q 2>/dev/null | wc -l", "enabled": True},
            {"id": "pkg_upgradable","label": "Atualizações", "cmd": "apt list --upgradable 2>/dev/null | grep -c upgradable || echo '0'", "enabled": True},
            {"id": "pkg_recent",  "label": "Últ. instalado", "cmd": "grep 'install ' /var/log/dpkg.log 2>/dev/null | tail -1 | awk '{print $4}' || echo 'N/A'", "enabled": True},
            {"id": "snap_count",  "label": "Snaps",          "cmd": "snap list 2>/dev/null | tail -n +2 | wc -l || echo 'snap não disponível'", "enabled": False},
            {"id": "flatpak_count","label": "Flatpaks",      "cmd": "flatpak list 2>/dev/null | wc -l || echo 'flatpak não disponível'", "enabled": False},
        ]
    },
    {
        "id": "services",
        "title": "⚙  Serviços",
        "enabled": True,
        "items": [
            {"id": "svc_running", "label": "Rodando",        "cmd": "systemctl list-units --type=service --state=running --no-pager 2>/dev/null | grep -c '● ' || echo 'N/A'", "enabled": True},
            {"id": "svc_failed",  "label": "Com falha",      "cmd": "systemctl list-units --type=service --state=failed --no-pager 2>/dev/null | grep -c '● ' || echo '0'", "enabled": True},
            {"id": "svc_list",    "label": "Lista (top 10)", "cmd": "systemctl list-units --type=service --state=running --no-pager 2>/dev/null | grep '●' | head -10 | awk '{print $2}' | tr '\n' ' '", "enabled": False},
            {"id": "failed_list", "label": "Falhas",         "cmd": "systemctl list-units --state=failed --no-pager 2>/dev/null | grep '●' | awk '{print $2}' | tr '\n' ' ' || echo 'Nenhuma'", "enabled": True},
            {"id": "sshd",        "label": "SSH",            "cmd": "systemctl is-active sshd 2>/dev/null || systemctl is-active ssh 2>/dev/null || echo 'N/A'", "enabled": False},
        ]
    },
    {
        "id": "usage",
        "title": "📊  Utilização",
        "enabled": True,
        "items": [
            {"id": "cpu_usage",   "label": "CPU Uso",        "cmd": "top -bn1 | grep 'Cpu(s)' | awk '{printf \"%.1f%%\", 100-$8}'", "enabled": True},
            {"id": "load_avg",    "label": "Load Average",   "cmd": "uptime | awk -F'load average:' '{print $2}' | xargs", "enabled": True},
            {"id": "mem_pct",     "label": "RAM %",          "cmd": "free | awk '/Mem/{printf \"%.1f%%\", $3/$2*100}'", "enabled": True},
            {"id": "top_cpu",     "label": "Top proc CPU",   "cmd": "ps aux --sort=-%cpu | awk 'NR==2{printf \"%s (%.1f%%)\", $11, $3}'", "enabled": True},
            {"id": "top_mem",     "label": "Top proc RAM",   "cmd": "ps aux --sort=-%mem | awk 'NR==2{printf \"%s (%.1f%%)\", $11, $4}'", "enabled": True},
            {"id": "net_rx",      "label": "Rede RX",        "cmd": "cat /proc/net/dev | awk 'NR>2{rx+=$2} END{printf \"%.1f MB\", rx/1048576}'", "enabled": False},
            {"id": "open_files",  "label": "Arquivos abertos","cmd": "lsof 2>/dev/null | wc -l || echo 'N/A'", "enabled": False},
            {"id": "procs",       "label": "Processos",      "cmd": "ps aux | tail -n +2 | wc -l", "enabled": True},
            {"id": "ip_local",    "label": "IP Local",       "cmd": "hostname -I 2>/dev/null | awk '{print $1}' || ip route get 1 2>/dev/null | awk '{print $7}'", "enabled": True},
            {"id": "ip_ext",      "label": "IP Externo",     "cmd": "curl -s --max-time 3 ifconfig.me 2>/dev/null || echo 'offline'", "enabled": False},
        ]
    },
]

DEFAULT_TOOLS = [
    {
        "id": "update",     "label": "🔄  Atualizar sistema",
        "cmd": "sudo apt update && sudo apt full-upgrade -y",
        "confirm": True,  "needs_sudo": True,  "enabled": True,
        "description": "Atualiza lista de pacotes e faz upgrade completo"
    },
    {
        "id": "autoremove", "label": "🧹  Limpar orphãos",
        "cmd": "sudo apt autoremove -y && sudo apt autoclean -y",
        "confirm": True,  "needs_sudo": True,  "enabled": True,
        "description": "Remove pacotes não utilizados e limpa cache"
    },
    {
        "id": "upgradable", "label": "📋  Ver atualizações",
        "cmd": "apt list --upgradable 2>/dev/null",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Lista pacotes com atualizações disponíveis"
    },
    {
        "id": "disk",       "label": "💽  Uso dos discos",
        "cmd": "df -hT | grep -v tmpfs | grep -v udev",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Exibe uso de espaço em disco por partição"
    },
    {
        "id": "memory",     "label": "🧠  Memória",
        "cmd": "free -h",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Exibe uso de RAM e Swap"
    },
    {
        "id": "processes",  "label": "⚙  Top processos",
        "cmd": "ps aux --sort=-%cpu | head -20",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Lista processos por consumo de CPU"
    },
    {
        "id": "temp",       "label": "🌡  Temperatura",
        "cmd": "sensors 2>/dev/null || paste <(ls /sys/class/thermal/thermal_zone*/type 2>/dev/null) <(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | awk '{printf \"%.1f°C\\n\",$1/1000}')",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Temperatura dos sensores do sistema"
    },
    {
        "id": "network",    "label": "🌐  Conexões rede",
        "cmd": "ss -tuln",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Lista conexões e portas abertas"
    },
    {
        "id": "logs",       "label": "🔍  Logs do sistema",
        "cmd": "journalctl -n 50 --no-pager 2>/dev/null || tail -50 /var/log/syslog",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Últimas entradas do log do sistema"
    },
    {
        "id": "failed_svc", "label": "💥  Serviços com falha",
        "cmd": "systemctl list-units --state=failed --no-pager",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Lista serviços systemd com falha"
    },
    {
        "id": "battery",    "label": "🔋  Bateria",
        "cmd": "upower -i $(upower -e | grep BAT | head -1) 2>/dev/null || echo 'Sem bateria ou upower não disponível'",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Informações da bateria (notebooks)"
    },
    {
        "id": "boot_time",  "label": "🚀  Tempo de boot",
        "cmd": "systemd-analyze 2>/dev/null && systemd-analyze blame 2>/dev/null | head -10",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Análise do tempo de inicialização"
    },
]

DEFAULT_CUSTOM_TOOLS = [
    {
        "id": "custom_hostname", "label": "✏  Mudar hostname",
        "cmd": "sudo hostnamectl set-hostname NOVO_NOME",
        "confirm": True, "needs_sudo": True, "enabled": True,
        "description": "Altera o hostname da máquina"
    },
    {
        "id": "custom_timezone", "label": "🕐  Ajustar timezone",
        "cmd": "sudo timedatectl set-timezone America/Sao_Paulo",
        "confirm": True, "needs_sudo": True, "enabled": True,
        "description": "Define o fuso horário do sistema"
    },
    {
        "id": "custom_locale",   "label": "🌎  Configurar locale",
        "cmd": "sudo dpkg-reconfigure locales",
        "confirm": True, "needs_sudo": True, "enabled": True,
        "description": "Reconfigura localização do sistema"
    },
    {
        "id": "custom_swappiness","label": "💾  Ajustar swappiness",
        "cmd": "cat /proc/sys/vm/swappiness && echo '--- Para mudar: sudo sysctl vm.swappiness=10'",
        "confirm": False, "needs_sudo": False, "enabled": True,
        "description": "Mostra e sugere ajuste do swappiness"
    },
]

DEFAULT_CONFIG = {
    "version": 2,
    "sysinfo_sections": DEFAULT_SYSINFO_SECTIONS,
    "tools": DEFAULT_TOOLS,
    "custom_tools": DEFAULT_CUSTOM_TOOLS,
}

# ─── API pública ─────────────────────────────────────────────────────────────

def load():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE) as f:
                saved = json.load(f)
            if saved.get("version") == DEFAULT_CONFIG["version"]:
                return saved
        except Exception:
            pass
    return copy.deepcopy(DEFAULT_CONFIG)


def save(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


# core/terminal.py — Widget de terminal reutilizável



class TerminalWidget(tk.Frame):
    """
    Terminal embeddável:
    - Saída em tempo real via pty (preserva cores ANSI básicas)
    - Suporte a confirmação antes de executar
    - Suporte a entrada de senha sudo
    - Botão Parar / Limpar
    - Callback on_done(returncode)
    """

    def __init__(self, parent, on_done=None, **kwargs):
        super().__init__(parent, bg=BG, **kwargs)
        self._proc   = None
        self._thread = None
        self._on_done = on_done
        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self):
        bar = tk.Frame(self, bg=BG3)
        bar.pack(fill="x")

        for col, dot in [(RED, "●"), (YELLOW, "●"), (GREEN, "●")]:
            tk.Label(bar, text=dot, fg=col, bg=BG3,
                     font=(FONT_MONO, 11)).pack(side="left", padx=(6, 0), pady=4)

        self.title_lbl = tk.Label(bar, text="Terminal", font=(FONT_MONO, 9),
                                  fg=TEXT_DIM, bg=BG3)
        self.title_lbl.pack(side="left", padx=10)

        self.stop_btn = tk.Button(
            bar, text="⏹ Parar", command=self._kill,
            bg=BG3, fg=RED, relief="flat", padx=8, pady=2,
            font=(FONT_MONO, 9), cursor="hand2", state="disabled",
            activebackground=RED, activeforeground=BG
        )
        self.stop_btn.pack(side="right", padx=6, pady=4)

        self.clear_btn = tk.Button(
            bar, text="🗑 Limpar", command=self.clear,
            bg=BG3, fg=TEXT_DIM, relief="flat", padx=8, pady=2,
            font=(FONT_MONO, 9), cursor="hand2",
            activebackground=BG4, activeforeground=TEXT
        )
        self.clear_btn.pack(side="right", padx=2, pady=4)

        self.term = scrolledtext.ScrolledText(
            self, bg=TERM_BG, fg=TERM_FG,
            font=(FONT_MONO, 10), insertbackground=TERM_FG,
            relief="flat", state="disabled", wrap="word",
            selectbackground=BG4, selectforeground=TEXT
        )
        self.term.pack(fill="both", expand=True)

        # Tags de cor
        self.term.tag_config("cmd",  foreground=TERM_CMD,  font=(FONT_MONO, 10, "bold"))
        self.term.tag_config("out",  foreground=TERM_FG)
        self.term.tag_config("err",  foreground=TERM_ERR)
        self.term.tag_config("info", foreground=TERM_INFO)
        self.term.tag_config("done", foreground=TERM_DONE, font=(FONT_MONO, 10, "bold"))
        self.term.tag_config("warn", foreground=TERM_WARN)
        self.term.tag_config("sep",  foreground=BG4)
        self.term.tag_config("dim",  foreground=TEXT_DIM)

        self._write("SysUtil Terminal  —  aguardando comando...\n", "dim")

    # ── Escrita ───────────────────────────────────────────────────────────────

    def write(self, text, tag="out"):
        self._write(text, tag)

    def _write(self, text, tag="out"):
        self.term.config(state="normal")
        self.term.insert("end", text, tag)
        self.term.see("end")
        self.term.config(state="disabled")

    def clear(self):
        self.term.config(state="normal")
        self.term.delete("1.0", "end")
        self.term.config(state="disabled")

    def set_title(self, t):
        self.title_lbl.config(text=t)

    # ── Execução ──────────────────────────────────────────────────────────────

    def run(self, tool_cfg, sudo_password=None):
        """
        tool_cfg: dict com keys label, cmd, confirm, needs_sudo, description
        sudo_password: string ou None
        """
        label       = tool_cfg.get("label", "")
        cmd         = tool_cfg.get("cmd", "")
        confirm     = tool_cfg.get("confirm", False)
        needs_sudo  = tool_cfg.get("needs_sudo", False)
        description = tool_cfg.get("description", "")

        # Confirmação
        if confirm:
            ok = messagebox.askyesno(
                "Confirmar execução",
                f"Executar:\n\n{label}\n\n{description}\n\n"
                f"Comando:\n{cmd}\n\nDeseja continuar?",
                icon="warning"
            )
            if not ok:
                self._write("\n[Execução cancelada pelo usuário]\n", "warn")
                return

        # Senha sudo
        if needs_sudo and sudo_password is None:
            sudo_password = self._ask_password(label)
            if sudo_password is None:
                self._write("\n[Cancelado: senha não fornecida]\n", "warn")
                return

        self._write(f"\n{'─'*64}\n", "sep")
        self._write(f"▶  {label}\n", "cmd")
        if description:
            self._write(f"   {description}\n", "dim")
        self._write(f"   $ {cmd}\n\n", "info")
        self.set_title(f"Executando: {label}")
        self.stop_btn.config(state="normal")

        self._thread = threading.Thread(
            target=self._exec,
            args=(cmd, sudo_password),
            daemon=True
        )
        self._thread.start()

    def _ask_password(self, label):
        win = tk.Toplevel(self)
        win.title("Senha sudo necessária")
        win.configure(bg=BG2)
        win.resizable(False, False)
        win.grab_set()

        # Centralizar
        win.update_idletasks()
        x = self.winfo_rootx() + self.winfo_width()//2 - 180
        y = self.winfo_rooty() + self.winfo_height()//2 - 100
        win.geometry(f"380x220+{x}+{y}")

        tk.Label(win, text="🔐  Senha de Administrador",
                 font=(FONT_MONO, 12, "bold"), fg=ACCENT, bg=BG2).pack(pady=(20, 6))
        tk.Label(win, text=f"Comando requer sudo:\n{label}",
                 font=(FONT_MONO, 9), fg=TEXT_MID, bg=BG2, wraplength=340).pack(pady=4)

        entry = tk.Entry(win, show="●", font=(FONT_MONO, 12),
                         bg=BG3, fg=TEXT, insertbackground=TEXT,
                         relief="flat", bd=8)
        entry.pack(fill="x", padx=24, pady=10)
        entry.focus()

        result = [None]

        def confirm():
            result[0] = entry.get()
            win.destroy()

        def cancel():
            win.destroy()

        entry.bind("<Return>", lambda e: confirm())
        entry.bind("<Escape>", lambda e: cancel())

        btn_frame = tk.Frame(win, bg=BG2)
        btn_frame.pack()
        tk.Button(btn_frame, text="Cancelar", command=cancel,
                  bg=BG3, fg=TEXT_DIM, relief="flat", padx=14, pady=5,
                  font=(FONT_MONO, 10), cursor="hand2").pack(side="left", padx=6)
        tk.Button(btn_frame, text="✔  Confirmar", command=confirm,
                  bg=ACCENT, fg=BG, relief="flat", padx=14, pady=5,
                  font=(FONT_MONO, 10, "bold"), cursor="hand2").pack(side="left", padx=6)

        win.wait_window()
        return result[0]

    def _exec(self, cmd, password):
        try:
            if password is not None:
                # Substitui `sudo` por `sudo -S` para aceitar stdin
                cmd = cmd.replace("sudo ", "sudo -S ", 1)

            env = os.environ.copy()
            env["TERM"] = "xterm-256color"

            master_fd, slave_fd = pty.openpty()
            self._proc = subprocess.Popen(
                cmd, shell=True,
                stdin=slave_fd, stdout=slave_fd, stderr=slave_fd,
                env=env, preexec_fn=os.setsid, close_fds=True
            )
            os.close(slave_fd)

            # Injeta senha se necessário
            if password is not None:
                try:
                    os.write(master_fd, (password + "\n").encode())
                except OSError:
                    pass

            buf = b""
            while True:
                try:
                    r, _, _ = select.select([master_fd], [], [], 0.1)
                    if r:
                        data = os.read(master_fd, 4096)
                        if not data:
                            break
                        buf += data
                        # Normaliza \r\n → \n e \r isolado → \n antes de fatiar
                        buf = buf.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                        # Flush linha a linha
                        while b"\n" in buf:
                            idx  = buf.find(b"\n")
                            line = buf[:idx]          # sem o \n
                            buf  = buf[idx+1:]
                            text = self._strip_ansi(line.decode("utf-8", errors="replace"))
                            # Escreve sempre com \n para garantir quebra de linha
                            self.after(0, self._write, text + "\n", "out")
                    elif self._proc.poll() is not None:
                        break
                except OSError:
                    break

            if buf:
                text = self._strip_ansi(buf.decode("utf-8", errors="replace"))
                if text:
                    self.after(0, self._write, text + "\n", "out")

            os.close(master_fd)
            self._proc.wait()
            rc = self._proc.returncode
            tag = "done" if rc == 0 else "err"
            msg = f"\n[✔ Concluído — código {rc}]\n" if rc == 0 else f"\n[✖ Erro — código {rc}]\n"
            self.after(0, self._write, msg, tag)
            if self._on_done:
                self.after(0, self._on_done, rc)

        except Exception as e:
            self.after(0, self._write, f"\n[Exceção: {e}]\n", "err")
        finally:
            self.after(0, self.stop_btn.config, {"state": "disabled"})
            self.after(0, self.set_title, "Terminal")
            self._proc = None

    def _strip_ansi(self, text):
        # Remove escape sequences ANSI e carriage returns residuais
        text = re.sub(r'\x1b\[[0-9;]*[mGKHFABCDsuJK]|\x1b\][^\x07]*\x07|\x1b[=>]', '', text)
        return text.replace('\r', '')

    def _kill(self):
        if self._proc:
            try:
                os.killpg(os.getpgid(self._proc.pid), signal.SIGTERM)
            except Exception:
                try:
                    self._proc.terminate()
                except Exception:
                    pass
            self._write("\n[Processo interrompido pelo usuário]\n", "warn")
            self.stop_btn.config(state="disabled")
            self.set_title("Terminal")


# core/editors.py — Diálogos de edição para ferramentas e seções



class ToolEditorDialog(tk.Toplevel):
    """
    Edita ou cria um item de ferramenta (botão de comando).
    Retorna via self.result = dict | None
    """

    def __init__(self, parent, tool=None, title="Ferramenta"):
        super().__init__(parent)
        self.result = None
        self._tool  = tool or {}
        self.title(title)
        self.configure(bg=BG2)
        self.resizable(False, False)
        self.grab_set()
        self._build()
        self._center(parent)
        self.wait_window()

    def _center(self, parent):
        self.update_idletasks()
        pw = parent.winfo_rootx()
        py = parent.winfo_rooty()
        w  = parent.winfo_width()
        h  = parent.winfo_height()
        dw, dh = 540, 420
        self.geometry(f"{dw}x{dh}+{pw + w//2 - dw//2}+{py + h//2 - dh//2}")

    def _row(self, parent, label, row):
        tk.Label(parent, text=label, font=(FONT_MONO, 9), fg=TEXT_DIM,
                 bg=BG2, anchor="w").grid(row=row, column=0, sticky="w",
                                          padx=(0, 10), pady=4)

    def _entry(self, parent, row, default=""):
        e = tk.Entry(parent, font=(FONT_MONO, 10), bg=BG3, fg=TEXT,
                     insertbackground=TEXT, relief="flat", bd=6)
        e.grid(row=row, column=1, sticky="ew", pady=4)
        e.insert(0, default)
        return e

    def _build(self):
        t = self._tool
        tk.Label(self, text="✏  Editar Ferramenta",
                 font=(FONT_MONO, 13, "bold"), fg=ACCENT, bg=BG2).pack(pady=(18, 4))
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=4)

        form = tk.Frame(self, bg=BG2)
        form.pack(fill="both", padx=24, pady=8)
        form.columnconfigure(1, weight=1)

        self._row(form, "Rótulo:", 0)
        self.e_label = self._entry(form, 0, t.get("label", ""))

        self._row(form, "Descrição:", 1)
        self.e_desc = self._entry(form, 1, t.get("description", ""))

        self._row(form, "Comando:", 2)
        self.e_cmd = tk.Text(form, font=(FONT_MONO, 10), bg=BG3, fg=TERM_FG,
                             insertbackground=TEXT, relief="flat", bd=6,
                             height=5, wrap="word")
        self.e_cmd.grid(row=2, column=1, sticky="ew", pady=4)
        self.e_cmd.insert("1.0", t.get("cmd", ""))

        # Checkboxes
        chk_frame = tk.Frame(form, bg=BG2)
        chk_frame.grid(row=3, column=1, sticky="w", pady=8)

        self.v_confirm    = tk.BooleanVar(value=t.get("confirm", False))
        self.v_needs_sudo = tk.BooleanVar(value=t.get("needs_sudo", False))
        self.v_enabled    = tk.BooleanVar(value=t.get("enabled", True))

        for var, label, color in [
            (self.v_confirm,    "⚠  Pedir confirmação antes de executar", YELLOW),
            (self.v_needs_sudo, "🔐  Requer senha sudo",                    ORANGE),
            (self.v_enabled,    "✅  Habilitado",                            GREEN),
        ]:
            tk.Checkbutton(chk_frame, text=label, variable=var,
                           font=(FONT_MONO, 9), fg=color, bg=BG2,
                           selectcolor=BG3, activebackground=BG2,
                           activeforeground=color).pack(anchor="w", pady=2)

        # Botões
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=4)
        btn_frame = tk.Frame(self, bg=BG2)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="Cancelar", command=self.destroy,
                  bg=BG3, fg=TEXT_DIM, relief="flat", padx=14, pady=6,
                  font=(FONT_MONO, 10), cursor="hand2").pack(side="left", padx=8)
        tk.Button(btn_frame, text="💾  Salvar", command=self._save,
                  bg=ACCENT, fg=BG, relief="flat", padx=14, pady=6,
                  font=(FONT_MONO, 10, "bold"), cursor="hand2").pack(side="left", padx=8)

    def _save(self):
        label = self.e_label.get().strip()
        cmd   = self.e_cmd.get("1.0", "end").strip()
        if not label:
            messagebox.showerror("Erro", "Rótulo é obrigatório.", parent=self)
            return
        if not cmd:
            messagebox.showerror("Erro", "Comando é obrigatório.", parent=self)
            return
        self.result = {
            "id":          self._tool.get("id") or str(uuid.uuid4())[:8],
            "label":       label,
            "description": self.e_desc.get().strip(),
            "cmd":         cmd,
            "confirm":     self.v_confirm.get(),
            "needs_sudo":  self.v_needs_sudo.get(),
            "enabled":     self.v_enabled.get(),
        }
        self.destroy()


class SysInfoItemEditorDialog(tk.Toplevel):
    """Edita ou cria um item de informação do sistema."""

    def __init__(self, parent, item=None):
        super().__init__(parent)
        self.result = None
        self._item  = item or {}
        self.title("Item de Informação")
        self.configure(bg=BG2)
        self.resizable(False, False)
        self.grab_set()
        self._build()
        self._center(parent)
        self.wait_window()

    def _center(self, parent):
        self.update_idletasks()
        pw = parent.winfo_rootx()
        py = parent.winfo_rooty()
        w  = parent.winfo_width()
        h  = parent.winfo_height()
        dw, dh = 520, 320
        self.geometry(f"{dw}x{dh}+{pw + w//2 - dw//2}+{py + h//2 - dh//2}")

    def _build(self):
        i = self._item
        tk.Label(self, text="✏  Editar Item", font=(FONT_MONO, 13, "bold"),
                 fg=ACCENT, bg=BG2).pack(pady=(18, 4))
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=4)

        form = tk.Frame(self, bg=BG2)
        form.pack(fill="both", padx=24, pady=8)
        form.columnconfigure(1, weight=1)

        fields = [("Rótulo:", "label", ""), ("Comando:", "cmd", "")]
        self.entries = {}
        for row, (lbl, key, default) in enumerate(fields):
            tk.Label(form, text=lbl, font=(FONT_MONO, 9), fg=TEXT_DIM,
                     bg=BG2, anchor="w").grid(row=row, column=0, sticky="w",
                                              padx=(0, 10), pady=6)
            e = tk.Entry(form, font=(FONT_MONO, 10), bg=BG3, fg=TEXT,
                         insertbackground=TEXT, relief="flat", bd=6)
            e.grid(row=row, column=1, sticky="ew", pady=6)
            e.insert(0, i.get(key, default))
            self.entries[key] = e

        self.v_enabled = tk.BooleanVar(value=i.get("enabled", True))
        tk.Checkbutton(form, text="✅  Habilitado", variable=self.v_enabled,
                       font=(FONT_MONO, 9), fg=GREEN, bg=BG2,
                       selectcolor=BG3, activebackground=BG2).grid(
                       row=2, column=1, sticky="w", pady=6)

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=4)
        bf = tk.Frame(self, bg=BG2)
        bf.pack(pady=10)
        tk.Button(bf, text="Cancelar", command=self.destroy,
                  bg=BG3, fg=TEXT_DIM, relief="flat", padx=14, pady=6,
                  font=(FONT_MONO, 10), cursor="hand2").pack(side="left", padx=8)
        tk.Button(bf, text="💾  Salvar", command=self._save,
                  bg=ACCENT, fg=BG, relief="flat", padx=14, pady=6,
                  font=(FONT_MONO, 10, "bold"), cursor="hand2").pack(side="left", padx=8)

    def _save(self):
        label = self.entries["label"].get().strip()
        cmd   = self.entries["cmd"].get().strip()
        if not label or not cmd:
            messagebox.showerror("Erro", "Rótulo e Comando são obrigatórios.", parent=self)
            return
        self.result = {
            "id":      self._item.get("id") or str(uuid.uuid4())[:8],
            "label":   label,
            "cmd":     cmd,
            "enabled": self.v_enabled.get(),
        }
        self.destroy()


# tabs/tab_sysinfo.py — Aba 1: Informações do sistema (modular)

import threading, re, subprocess


def run_cmd(cmd, timeout=6):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return (r.stdout.strip() or r.stderr.strip() or "—")
    except Exception as e:
        return f"erro: {e}"


class SysInfoTab(tk.Frame):

    def __init__(self, parent, cfg, save_cfg):
        super().__init__(parent, bg=BG)
        self._cfg      = cfg          # referência ao config global
        self._save_cfg = save_cfg     # callback para salvar
        self._loading  = False
        self._build_header()
        self._build_scroll_area()
        self._load_data()

    # ── Header ────────────────────────────────────────────────────────────────

    def _build_header(self):
        h = tk.Frame(self, bg=BG)
        h.pack(fill="x", padx=20, pady=(16, 4))

        tk.Label(h, text="Informações do Sistema",
                 font=(FONT_MONO, 15, "bold"), fg=ACCENT, bg=BG).pack(side="left")

        self.btn_reload = tk.Button(
            h, text="⟳  Atualizar", command=self._load_data,
            bg=BG3, fg=ACCENT, relief="flat", padx=12, pady=4,
            font=(FONT_MONO, 10), cursor="hand2",
            activebackground=ACCENT, activeforeground=BG
        )
        self.btn_reload.pack(side="right", padx=4)

        tk.Button(
            h, text="⚙  Personalizar", command=self._open_customize,
            bg=BG3, fg=ACCENT2, relief="flat", padx=12, pady=4,
            font=(FONT_MONO, 10), cursor="hand2",
            activebackground=ACCENT2, activeforeground=BG
        ).pack(side="right", padx=4)

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=(4, 8))

    # ── Área de scroll ────────────────────────────────────────────────────────

    def _build_scroll_area(self):
        wrapper = tk.Frame(self, bg=BG)
        wrapper.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(wrapper, bg=BG, highlightthickness=0)
        sb = tk.Scrollbar(wrapper, orient="vertical", command=self.canvas.yview,
                          bg=BG3, troughcolor=BG, width=10)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)

        self.inner = tk.Frame(self.canvas, bg=BG)
        self.win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")

        self.inner.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>",
                         lambda e: self.canvas.itemconfig(self.win_id, width=e.width))
        self.canvas.bind_all("<Button-4>", lambda e: self.canvas.yview_scroll(-1, "units"))
        self.canvas.bind_all("<Button-5>", lambda e: self.canvas.yview_scroll( 1, "units"))

    # ── Carga de dados ────────────────────────────────────────────────────────

    def _load_data(self):
        if self._loading:
            return
        self._loading = True
        self.btn_reload.config(text="⏳  Carregando...", state="disabled")
        for w in self.inner.winfo_children():
            w.destroy()
        threading.Thread(target=self._fetch_all, daemon=True).start()

    def _fetch_all(self):
        sections = self._cfg.get("sysinfo_sections", [])
        results  = []
        for sec in sections:
            if not sec.get("enabled", True):
                continue
            sec_data = []
            for item in sec.get("items", []):
                if not item.get("enabled", True):
                    continue
                val = run_cmd(item["cmd"])
                sec_data.append((item["label"], val))
            if sec_data:
                results.append((sec["title"], sec_data))
        self.after(0, self._render, results)

    def _render(self, results):
        grid = tk.Frame(self.inner, bg=BG)
        grid.pack(fill="both", expand=True, padx=16, pady=8)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        for idx, (title, items) in enumerate(results):
            row, col = divmod(idx, 2)
            card = tk.Frame(grid, bg=BG2, relief="flat")
            card.grid(row=row, column=col, padx=6, pady=6, sticky="nsew")
            grid.rowconfigure(row, weight=0)

            # Cabeçalho da seção
            tk.Label(card, text=title, font=(FONT_MONO, 10, "bold"),
                     fg=ACCENT, bg=BG2, pady=7, padx=12, anchor="w").pack(fill="x")
            tk.Frame(card, bg=BORDER, height=1).pack(fill="x")

            for label, val in items:
                row_f = tk.Frame(card, bg=BG2)
                row_f.pack(fill="x", padx=12, pady=3)

                tk.Label(row_f, text=label, font=(FONT_MONO, 9),
                         fg=TEXT_DIM, bg=BG2, width=22, anchor="w").pack(side="left")

                color = self._color_for(label, val)
                # Tratar valores longos / multi-linha
                display = val if len(val) < 120 else val[:120] + "…"
                tk.Label(row_f, text=display, font=(FONT_MONO, 9, "bold"),
                         fg=color, bg=BG2, anchor="w",
                         wraplength=340, justify="left").pack(side="left", padx=4)

        self._loading = False
        self.btn_reload.config(text="⟳  Atualizar", state="normal")

    def _color_for(self, label, val):
        m = re.search(r"(\d+\.?\d*)\s*%", val)
        if m:
            n = float(m.group(1))
            return status_color(n)
        if any(x in label.lower() for x in ["temp", "°"]):
            m2 = re.search(r"(\d+\.?\d*)", val)
            if m2:
                n = float(m2.group(1))
                return status_color(n * 1.1)  # escala de temp
        if "falha" in label.lower() or "failed" in label.lower():
            try:
                if int(val.strip()) > 0:
                    return RED
            except:
                pass
        return TEXT

    # ── Personalização ────────────────────────────────────────────────────────

    def _open_customize(self):
        CustomizeInfoDialog(self, self._cfg, self._save_cfg, self._load_data)


# ── Diálogo de personalização da Aba 1 ───────────────────────────────────────

class CustomizeInfoDialog(tk.Toplevel):

    def __init__(self, parent, cfg, save_cfg, reload_cb):
        super().__init__(parent)
        self._cfg       = cfg
        self._save_cfg  = save_cfg
        self._reload_cb = reload_cb
        self._si        = None   # índice da seção selecionada (persiste independente de foco)
        self.title("Personalizar — Informações do Sistema")
        self.configure(bg=BG2)
        self.grab_set()
        self._center(parent)
        self._build()
        self.wait_window()

    def _center(self, parent):
        self.update_idletasks()
        pw, py = parent.winfo_rootx(), parent.winfo_rooty()
        w,  h  = parent.winfo_width(), parent.winfo_height()
        dw, dh = 860, 620
        self.geometry(f"{dw}x{dh}+{pw + w//2 - dw//2}+{py + h//2 - dh//2}")
        self.minsize(700, 480)

    def _build(self):
        tk.Label(self, text="⚙  Personalizar Informações do Sistema",
                 font=(FONT_MONO, 13, "bold"), fg=ACCENT, bg=BG2).pack(pady=(16, 4))
        tk.Label(self, text="Habilite/desabilite seções e itens. Adicione, edite ou remova comandos.",
                 font=(FONT_MONO, 9), fg=TEXT_DIM, bg=BG2).pack()
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=8)

        # Split: esquerda = lista de seções, direita = itens da seção
        main = tk.Frame(self, bg=BG2)
        main.pack(fill="both", expand=True, padx=16, pady=4)
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=3)
        main.rowconfigure(0, weight=1)

        # Painel esquerdo — seções
        left = tk.Frame(main, bg=BG3)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        tk.Label(left, text="Seções", font=(FONT_MONO, 10, "bold"),
                 fg=ACCENT2, bg=BG3, pady=6).pack()
        tk.Frame(left, bg=BORDER, height=1).pack(fill="x")

        self.sec_listbox = tk.Listbox(
            left, bg=BG3, fg=TEXT, font=(FONT_MONO, 10),
            selectbackground=ACCENT2, selectforeground=BG,
            relief="flat", bd=0, activestyle="none",
            exportselection=False
        )
        self.sec_listbox.pack(fill="both", expand=True, padx=4, pady=4)
        self.sec_listbox.bind("<<ListboxSelect>>", self._on_sec_select)

        sec_btns = tk.Frame(left, bg=BG3)
        sec_btns.pack(fill="x", padx=4, pady=4)
        for text, cmd, fg in [
            ("▲", self._sec_up,      ACCENT),
            ("▼", self._sec_down,    ACCENT),
            ("✓", self._sec_toggle,  GREEN),
        ]:
            tk.Button(sec_btns, text=text, command=cmd, bg=BG4, fg=fg,
                      relief="flat", padx=8, pady=3, font=(FONT_MONO, 11),
                      cursor="hand2").pack(side="left", padx=2)

        # Painel direito — itens da seção
        right = tk.Frame(main, bg=BG3)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=1)
        right.columnconfigure(0, weight=1)

        self.sec_title_lbl = tk.Label(right, text="Selecione uma seção",
                                      font=(FONT_MONO, 10, "bold"),
                                      fg=ACCENT2, bg=BG3, pady=6)
        self.sec_title_lbl.grid(row=0, column=0, sticky="w", padx=8)
        tk.Frame(right, bg=BORDER, height=1).grid(row=0, column=0, sticky="ew",
                                                  padx=0, pady=(30, 0))

        # Listbox de itens
        item_frame = tk.Frame(right, bg=BG3)
        item_frame.grid(row=1, column=0, sticky="nsew", padx=4, pady=4)
        item_frame.rowconfigure(0, weight=1)
        item_frame.columnconfigure(0, weight=1)

        self.item_listbox = tk.Listbox(
            item_frame, bg=BG3, fg=TEXT, font=(FONT_MONO, 10),
            selectbackground=ACCENT, selectforeground=BG,
            relief="flat", bd=0, activestyle="none",
            exportselection=False
        )
        self.item_listbox.grid(row=0, column=0, sticky="nsew")
        ysb = tk.Scrollbar(item_frame, orient="vertical",
                           command=self.item_listbox.yview, bg=BG4)
        ysb.grid(row=0, column=1, sticky="ns")
        self.item_listbox.configure(yscrollcommand=ysb.set)

        # Botões de itens
        item_btns = tk.Frame(right, bg=BG3)
        item_btns.grid(row=2, column=0, sticky="ew", padx=4, pady=4)

        for text, cmd, fg in [
            ("➕ Adicionar",  self._item_add,    GREEN),
            ("✏ Editar",     self._item_edit,   ACCENT),
            ("▲",            self._item_up,     ACCENT),
            ("▼",            self._item_down,   ACCENT),
            ("✓ Toggle",     self._item_toggle, YELLOW),
            ("🗑 Remover",   self._item_remove, RED),
        ]:
            tk.Button(item_btns, text=text, command=cmd, bg=BG4, fg=fg,
                      relief="flat", padx=8, pady=4, font=(FONT_MONO, 9),
                      cursor="hand2").pack(side="left", padx=3)

        # Botões finais
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=6)
        bf = tk.Frame(self, bg=BG2)
        bf.pack(pady=8)
        tk.Button(bf, text="Fechar sem salvar", command=self.destroy,
                  bg=BG3, fg=TEXT_DIM, relief="flat", padx=14, pady=6,
                  font=(FONT_MONO, 10), cursor="hand2").pack(side="left", padx=8)
        tk.Button(bf, text="💾  Salvar e Aplicar", command=self._save,
                  bg=ACCENT, fg=BG, relief="flat", padx=14, pady=6,
                  font=(FONT_MONO, 10, "bold"), cursor="hand2").pack(side="left", padx=8)

        self._refresh_sec_list()

    def _refresh_sec_list(self, keep_sel=None):
        secs = self._cfg["sysinfo_sections"]
        self.sec_listbox.delete(0, "end")
        for s in secs:
            flag = "✓" if s.get("enabled", True) else "✗"
            self.sec_listbox.insert("end", f" {flag}  {s['title']}")
        if keep_sel is not None:
            self.sec_listbox.selection_set(keep_sel)
            self._on_sec_select(None)

    def _cur_sec_idx(self):
        sel = self.sec_listbox.curselection()
        if sel:
            self._si = sel[0]   # actualiza sempre que houver seleção real
        return self._si          # retorna o último índice conhecido

    def _on_sec_select(self, _event):
        idx = self._cur_sec_idx()   # já actualiza self._si internamente
        if idx is None:
            return
        self._si = idx
        sec = self._cfg["sysinfo_sections"][idx]
        self.sec_title_lbl.config(text=sec["title"])
        self._refresh_item_list(sec_idx=idx)

    def _refresh_item_list(self, sec_idx, keep_item=None):
        """Repopula item_listbox mantendo sec_idx em self._si para não depender de foco."""
        self._si = sec_idx
        sec = self._cfg["sysinfo_sections"][sec_idx]
        # Reforça highlight visual da seção selecionada
        self.sec_listbox.selection_clear(0, "end")
        self.sec_listbox.selection_set(sec_idx)
        self.sec_listbox.see(sec_idx)
        self.item_listbox.delete(0, "end")
        for it in sec.get("items", []):
            flag = "✓" if it.get("enabled", True) else "✗"
            self.item_listbox.insert("end", f" {flag}  {it['label']}  →  {it['cmd'][:50]}")
        if keep_item is not None and keep_item < self.item_listbox.size():
            self.item_listbox.selection_set(keep_item)
            self.item_listbox.see(keep_item)

    def _cur_item_idx(self):
        sel = self.item_listbox.curselection()
        return sel[0] if sel else None

    # Seções
    def _sec_toggle(self):
        idx = self._cur_sec_idx()
        if idx is None: return
        s = self._cfg["sysinfo_sections"][idx]
        s["enabled"] = not s.get("enabled", True)
        self._refresh_sec_list(idx)

    def _sec_up(self):
        idx = self._cur_sec_idx()
        if idx is None or idx == 0: return
        s = self._cfg["sysinfo_sections"]
        s[idx-1], s[idx] = s[idx], s[idx-1]
        self._refresh_sec_list(idx-1)

    def _sec_down(self):
        idx = self._cur_sec_idx()
        s = self._cfg["sysinfo_sections"]
        if idx is None or idx >= len(s)-1: return
        s[idx+1], s[idx] = s[idx], s[idx+1]
        self._refresh_sec_list(idx+1)

    # Itens — captura índices ANTES de qualquer dialog/operação
    def _get_si(self):
        """Retorna índice da seção — usa self._si que persiste mesmo sem foco no listbox."""
        return self._si

    def _get_ii(self):
        """Retorna índice do item selecionado no item_listbox."""
        sel = self.item_listbox.curselection()
        return sel[0] if sel else None

    def _item_add(self):
        si = self._get_si()
        if si is None:
            messagebox.showinfo("Aviso", "Selecione uma seção primeiro.", parent=self)
            return
        dlg = SysInfoItemEditorDialog(self)
        if dlg.result:
            self._cfg["sysinfo_sections"][si]["items"].append(dlg.result)
            new_idx = len(self._cfg["sysinfo_sections"][si]["items"]) - 1
            self._refresh_item_list(sec_idx=si, keep_item=new_idx)

    def _item_edit(self):
        si = self._get_si()
        ii = self._get_ii()
        if si is None or ii is None: return
        item = self._cfg["sysinfo_sections"][si]["items"][ii]
        dlg = SysInfoItemEditorDialog(self, item=item)
        if dlg.result:
            self._cfg["sysinfo_sections"][si]["items"][ii] = dlg.result
            self._refresh_item_list(sec_idx=si, keep_item=ii)

    def _item_toggle(self):
        si = self._get_si()
        ii = self._get_ii()
        if si is None or ii is None: return
        it = self._cfg["sysinfo_sections"][si]["items"][ii]
        it["enabled"] = not it.get("enabled", True)
        self._refresh_item_list(sec_idx=si, keep_item=ii)

    def _item_up(self):
        si = self._get_si()
        ii = self._get_ii()
        if si is None or ii is None or ii == 0: return
        items = self._cfg["sysinfo_sections"][si]["items"]
        items[ii-1], items[ii] = items[ii], items[ii-1]
        self._refresh_item_list(sec_idx=si, keep_item=ii-1)

    def _item_down(self):
        si = self._get_si()
        ii = self._get_ii()
        if si is None or ii is None: return
        items = self._cfg["sysinfo_sections"][si]["items"]
        if ii >= len(items)-1: return
        items[ii+1], items[ii] = items[ii], items[ii+1]
        self._refresh_item_list(sec_idx=si, keep_item=ii+1)

    def _item_remove(self):
        si = self._get_si()
        ii = self._get_ii()
        if si is None or ii is None: return
        items = self._cfg["sysinfo_sections"][si]["items"]
        label = items[ii]["label"]
        if messagebox.askyesno("Remover", f"Remover '{label}'?", parent=self):
            items.pop(ii)
            self._refresh_item_list(sec_idx=si,
                                    keep_item=min(ii, len(items)-1) if items else None)

    def _save(self):
        self._save_cfg()
        self._reload_cb()
        self.destroy()


# tabs/tab_tools.py — Aba 2: Ferramentas do sistema



class ToolsTab(tk.Frame):

    def __init__(self, parent, cfg, save_cfg, cfg_key="tools",
                 tab_title="Ferramentas do Sistema",
                 tab_subtitle="Execute comandos pré-definidos com saída em tempo real"):
        super().__init__(parent, bg=BG)
        self._cfg      = cfg
        self._save_cfg = save_cfg
        self._cfg_key  = cfg_key
        self._title    = tab_title
        self._subtitle = tab_subtitle
        self._sudo_pw  = None   # cache de senha sudo por sessão
        self._build()

    # ── Layout ────────────────────────────────────────────────────────────────

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=20, pady=(16, 4))

        tk.Label(hdr, text=self._title,
                 font=(FONT_MONO, 15, "bold"), fg=ACCENT, bg=BG).pack(side="left")

        tk.Button(
            hdr, text="⚙  Personalizar", command=self._open_customize,
            bg=BG3, fg=ACCENT2, relief="flat", padx=12, pady=4,
            font=(FONT_MONO, 10), cursor="hand2",
            activebackground=ACCENT2, activeforeground=BG
        ).pack(side="right", padx=4)

        tk.Button(
            hdr, text="🔐  Definir sudo", command=self._set_sudo,
            bg=BG3, fg=ORANGE, relief="flat", padx=12, pady=4,
            font=(FONT_MONO, 10), cursor="hand2",
            activebackground=ORANGE, activeforeground=BG
        ).pack(side="right", padx=4)

        self.sudo_lbl = tk.Label(hdr, text="⬤ sudo: não definido",
                                 font=(FONT_MONO, 8), fg=TEXT_DIM, bg=BG)
        self.sudo_lbl.pack(side="right", padx=8)

        if self._subtitle:
            tk.Label(self, text=self._subtitle,
                     font=(FONT_MONO, 9), fg=TEXT_DIM, bg=BG).pack(anchor="w", padx=20)
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=(4, 0))

        # ── PanedWindow vertical: botões (top, scrollável) + terminal (bottom, 50%) ──
        self._paned = tk.PanedWindow(self, orient="vertical", bg=BORDER,
                                     sashwidth=5, sashrelief="flat",
                                     sashpad=0, handlesize=0, showhandle=False)
        self._paned.pack(fill="both", expand=True, padx=20, pady=(0, 6))

        # — Painel superior: botões com barra de scroll —
        top_frame = tk.Frame(self._paned, bg=BG)
        self._paned.add(top_frame, stretch="always", minsize=60)

        self.btn_canvas = tk.Canvas(top_frame, bg=BG, highlightthickness=0)
        btn_vsb = tk.Scrollbar(top_frame, orient="vertical",
                               command=self.btn_canvas.yview,
                               bg=BG3, troughcolor=BG, width=10)
        self.btn_canvas.configure(yscrollcommand=btn_vsb.set)
        btn_vsb.pack(side="right", fill="y")
        self.btn_canvas.pack(side="left", fill="both", expand=True)

        self.btn_inner = tk.Frame(self.btn_canvas, bg=BG)
        self._btn_win  = self.btn_canvas.create_window((0, 0), window=self.btn_inner, anchor="nw")
        self.btn_inner.bind("<Configure>", self._on_btn_resize)
        self.btn_canvas.bind("<Configure>",
                             lambda e: self.btn_canvas.itemconfig(self._btn_win, width=e.width))

        # Scroll com roda do mouse na área de botões
        def _scroll_btns(delta):
            self.btn_canvas.yview_scroll(delta, "units")
        self.btn_canvas.bind("<Enter>",  lambda e: self.btn_canvas.bind_all(
                             "<Button-4>", lambda ev: _scroll_btns(-1)))
        self.btn_canvas.bind("<Enter>",  lambda e: self.btn_canvas.bind_all(
                             "<Button-5>", lambda ev: _scroll_btns(1)))
        self.btn_canvas.bind("<Leave>",  lambda e: self.btn_canvas.unbind_all("<Button-4>"))
        self.btn_canvas.bind("<Leave>",  lambda e: self.btn_canvas.unbind_all("<Button-5>"))

        # — Painel inferior: terminal —
        bot_frame = tk.Frame(self._paned, bg=BG)
        self._paned.add(bot_frame, stretch="always", minsize=120)

        self.terminal = TerminalWidget(bot_frame)
        self.terminal.pack(fill="both", expand=True)

        # Posiciona o sash em 50% quando a janela estiver visível
        self._paned.bind("<Map>", self._init_sash)

        self._render_buttons()

    def _init_sash(self, _=None):
        self._paned.unbind("<Map>")
        self.update_idletasks()
        h = self._paned.winfo_height()
        if h > 10:
            self._paned.sash_place(0, 0, max(80, h // 2))

    def _on_btn_resize(self, e):
        self.btn_canvas.configure(scrollregion=self.btn_canvas.bbox("all"))

    # ── Botões ────────────────────────────────────────────────────────────────

    def _render_buttons(self):
        for w in self.btn_inner.winfo_children():
            w.destroy()

        tools  = [t for t in self._cfg.get(self._cfg_key, []) if t.get("enabled", True)]
        COLS   = 3
        COLORS = [ACCENT, ACCENT2, ACCENT3, GREEN, ORANGE]

        for i, tool in enumerate(tools):
            r, c = divmod(i, COLS)
            color = COLORS[i % len(COLORS)]

            # Card compacto: linha única com [barra] [▶ btn] [label + badges] [desc]
            card = tk.Frame(self.btn_inner, bg=BG2)
            card.grid(row=r, column=c, padx=4, pady=3, sticky="ew")
            self.btn_inner.columnconfigure(c, weight=1)

            # Barra de cor lateral fina
            tk.Frame(card, bg=color, width=3).pack(side="left", fill="y")

            # Botão executar compacto (à esquerda)
            btn = tk.Button(
                card, text="▶",
                command=lambda t=tool: self._run_tool(t),
                bg=color, fg=BG, relief="flat", padx=6, pady=6,
                font=(FONT_MONO, 10, "bold"), cursor="hand2",
                activebackground=TEXT, activeforeground=BG,
                width=2
            )
            btn.pack(side="left", padx=(4, 0), pady=4)

            # Área de texto à direita do botão
            txt = tk.Frame(card, bg=BG2)
            txt.pack(side="left", fill="both", expand=True, padx=8, pady=4)

            # Linha superior: label + badges
            top = tk.Frame(txt, bg=BG2)
            top.pack(fill="x")
            badges = ""
            if tool.get("confirm"):    badges += " ⚠"
            if tool.get("needs_sudo"): badges += " 🔐"
            label_text = tool["label"] + badges
            tk.Label(top, text=label_text,
                     font=(FONT_MONO, 9, "bold"), fg=TEXT, bg=BG2,
                     anchor="w").pack(side="left")

            # Linha inferior: descrição (menor, dimmed)
            desc = tool.get("description", "")
            if desc:
                tk.Label(txt, text=desc,
                         font=(FONT_MONO, 8), fg=TEXT_DIM, bg=BG2,
                         anchor="w", wraplength=280).pack(fill="x")

        if not tools:
            tk.Label(self.btn_inner,
                     text="Nenhuma ferramenta habilitada. Clique em ⚙ Personalizar.",
                     font=(FONT_MONO, 10), fg=TEXT_DIM, bg=BG).pack(pady=20)

    # ── Execução ──────────────────────────────────────────────────────────────

    def _run_tool(self, tool):
        pw = None
        if tool.get("needs_sudo"):
            if self._sudo_pw:
                pw = self._sudo_pw
            else:
                # Pede senha — o terminal vai lidar internamente
                pw = None  # TerminalWidget pedirá se necessário
        self.terminal.run(tool, sudo_password=pw)

    def _set_sudo(self):
        """Permite ao usuário pré-definir a senha sudo para a sessão."""
        win = tk.Toplevel(self)
        win.title("Definir senha sudo")
        win.configure(bg=BG2)
        win.resizable(False, False)
        win.grab_set()
        win.geometry("360x200")

        tk.Label(win, text="🔐  Senha sudo (sessão)",
                 font=(FONT_MONO, 12, "bold"), fg=ORANGE, bg=BG2).pack(pady=(20, 4))
        tk.Label(win, text="Será usada automaticamente em comandos\nque requerem sudo nesta sessão.",
                 font=(FONT_MONO, 9), fg=TEXT_DIM, bg=BG2).pack()

        entry = tk.Entry(win, show="●", font=(FONT_MONO, 12),
                         bg=BG3, fg=TEXT, insertbackground=TEXT,
                         relief="flat", bd=8)
        entry.pack(fill="x", padx=24, pady=10)
        if self._sudo_pw:
            entry.insert(0, self._sudo_pw)
        entry.focus()

        def confirm():
            val = entry.get()
            self._sudo_pw = val if val else None
            self.sudo_lbl.config(
                text="⬤ sudo: definido" if self._sudo_pw else "⬤ sudo: não definido",
                fg=GREEN if self._sudo_pw else TEXT_DIM
            )
            win.destroy()

        def clear_pw():
            self._sudo_pw = None
            self.sudo_lbl.config(text="⬤ sudo: não definido", fg=TEXT_DIM)
            win.destroy()

        entry.bind("<Return>", lambda e: confirm())
        entry.bind("<Escape>", lambda e: win.destroy())

        bf = tk.Frame(win, bg=BG2)
        bf.pack()
        tk.Button(bf, text="Limpar senha", command=clear_pw,
                  bg=BG3, fg=RED, relief="flat", padx=10, pady=5,
                  font=(FONT_MONO, 9), cursor="hand2").pack(side="left", padx=4)
        tk.Button(bf, text="✔  Confirmar", command=confirm,
                  bg=ACCENT, fg=BG, relief="flat", padx=10, pady=5,
                  font=(FONT_MONO, 10, "bold"), cursor="hand2").pack(side="left", padx=4)

    # ── Personalização ────────────────────────────────────────────────────────

    def _open_customize(self):
        CustomizeToolsDialog(
            self,
            self._cfg,
            self._save_cfg,
            self._cfg_key,
            self._render_buttons
        )


# ── Diálogo de personalização das ferramentas ─────────────────────────────────

class CustomizeToolsDialog(tk.Toplevel):

    def __init__(self, parent, cfg, save_cfg, cfg_key, refresh_cb):
        super().__init__(parent)
        self._cfg        = cfg
        self._save_cfg   = save_cfg
        self._cfg_key    = cfg_key
        self._refresh_cb = refresh_cb
        self.title("Personalizar Ferramentas")
        self.configure(bg=BG2)
        self.grab_set()
        self._center(parent)
        self._build()
        self.wait_window()

    def _center(self, parent):
        self.update_idletasks()
        pw, py = parent.winfo_rootx(), parent.winfo_rooty()
        w,  h  = parent.winfo_width(), parent.winfo_height()
        dw, dh = 820, 560
        self.geometry(f"{dw}x{dh}+{pw + w//2 - dw//2}+{py + h//2 - dh//2}")
        self.minsize(600, 420)

    def _build(self):
        tk.Label(self, text="⚙  Personalizar Ferramentas",
                 font=(FONT_MONO, 13, "bold"), fg=ACCENT, bg=BG2).pack(pady=(16, 4))
        tk.Label(self, text="Adicione, edite, reordene e habilite/desabilite ferramentas.",
                 font=(FONT_MONO, 9), fg=TEXT_DIM, bg=BG2).pack()
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=8)

        center = tk.Frame(self, bg=BG2)
        center.pack(fill="both", expand=True, padx=16, pady=4)
        center.rowconfigure(0, weight=1)
        center.columnconfigure(0, weight=1)

        # Listbox
        lb_frame = tk.Frame(center, bg=BG3)
        lb_frame.grid(row=0, column=0, sticky="nsew")
        lb_frame.rowconfigure(0, weight=1)
        lb_frame.columnconfigure(0, weight=1)

        self.listbox = tk.Listbox(
            lb_frame, bg=BG3, fg=TEXT, font=(FONT_MONO, 10),
            selectbackground=ACCENT, selectforeground=BG,
            relief="flat", bd=0, activestyle="none"
        )
        self.listbox.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
        ysb = tk.Scrollbar(lb_frame, orient="vertical",
                           command=self.listbox.yview, bg=BG4)
        ysb.grid(row=0, column=1, sticky="ns")
        self.listbox.configure(yscrollcommand=ysb.set)

        # Botões de ação
        btns = tk.Frame(center, bg=BG2)
        btns.grid(row=1, column=0, sticky="ew", pady=6)

        for text, cmd, fg in [
            ("➕ Novo",       self._add,    GREEN),
            ("✏ Editar",     self._edit,   ACCENT),
            ("▲",            self._up,     ACCENT),
            ("▼",            self._down,   ACCENT),
            ("✓ Toggle",     self._toggle, YELLOW),
            ("🗑 Remover",   self._remove, RED),
        ]:
            tk.Button(btns, text=text, command=cmd, bg=BG3, fg=fg,
                      relief="flat", padx=10, pady=5, font=(FONT_MONO, 9),
                      cursor="hand2").pack(side="left", padx=4)

        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", padx=20, pady=6)
        bf = tk.Frame(self, bg=BG2)
        bf.pack(pady=8)
        tk.Button(bf, text="Fechar sem salvar", command=self.destroy,
                  bg=BG3, fg=TEXT_DIM, relief="flat", padx=14, pady=6,
                  font=(FONT_MONO, 10), cursor="hand2").pack(side="left", padx=8)
        tk.Button(bf, text="💾  Salvar e Aplicar", command=self._save,
                  bg=ACCENT, fg=BG, relief="flat", padx=14, pady=6,
                  font=(FONT_MONO, 10, "bold"), cursor="hand2").pack(side="left", padx=8)

        self._refresh()

    def _tools(self):
        return self._cfg.setdefault(self._cfg_key, [])

    def _refresh(self, keep=None):
        self.listbox.delete(0, "end")
        for t in self._tools():
            flag  = "✓" if t.get("enabled", True) else "✗"
            badges = ""
            if t.get("confirm"):    badges += " ⚠"
            if t.get("needs_sudo"): badges += " 🔐"
            self.listbox.insert("end", f" {flag}  {t['label']}{badges}")
        if keep is not None:
            self.listbox.selection_set(keep)

    def _cur(self):
        sel = self.listbox.curselection()
        return sel[0] if sel else None

    def _add(self):
        dlg = ToolEditorDialog(self, title="Nova Ferramenta")
        if dlg.result:
            self._tools().append(dlg.result)
            self._refresh(len(self._tools())-1)

    def _edit(self):
        idx = self._cur()
        if idx is None: return
        dlg = ToolEditorDialog(self, tool=self._tools()[idx], title="Editar Ferramenta")
        if dlg.result:
            self._tools()[idx] = dlg.result
            self._refresh(idx)

    def _toggle(self):
        idx = self._cur()
        if idx is None: return
        t = self._tools()[idx]
        t["enabled"] = not t.get("enabled", True)
        self._refresh(idx)

    def _up(self):
        idx = self._cur()
        if idx is None or idx == 0: return
        t = self._tools()
        t[idx-1], t[idx] = t[idx], t[idx-1]
        self._refresh(idx-1)

    def _down(self):
        idx = self._cur()
        t   = self._tools()
        if idx is None or idx >= len(t)-1: return
        t[idx+1], t[idx] = t[idx], t[idx+1]
        self._refresh(idx+1)

    def _remove(self):
        idx = self._cur()
        if idx is None: return
        lbl = self._tools()[idx]["label"]
        if messagebox.askyesno("Remover", f"Remover '{lbl}'?", parent=self):
            self._tools().pop(idx)
            self._refresh()

    def _save(self):
        self._save_cfg()
        self._refresh_cb()
        self.destroy()



# ══════════════════════════════════════════════════════════════════════════════
#  MAIN WINDOW
# ══════════════════════════════════════════════════════════════════════════════

import platform, socket as _socket_

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self._cfg = load()
        self.title("SysUtil v0.1")
        self.geometry("1080x760")
        self.minsize(860, 600)
        self.configure(bg=BG)
        self._style()
        self._titlebar()
        self._notebook()

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TNotebook", background=BG, borderwidth=0, tabmargins=0)
        s.configure("TNotebook.Tab", background=BG3, foreground=TEXT_DIM,
                    font=(FONT_MONO, 11, "bold"), padding=[20, 9], borderwidth=0)
        s.map("TNotebook.Tab",
              background=[("selected", BG2), ("active", BG4)],
              foreground=[("selected", ACCENT), ("active", TEXT)])

    def _titlebar(self):
        bar = tk.Frame(self, bg=BG2, height=46)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        tk.Label(bar, text="\u27c1", font=(FONT_MONO, 18, "bold"),
                 fg=ACCENT, bg=BG2).pack(side="left", padx=(14, 4))
        tk.Label(bar, text="SysUtil", font=(FONT_MONO, 14, "bold"),
                 fg=TEXT, bg=BG2).pack(side="left")
        tk.Label(bar, text="v0.1", font=(FONT_MONO, 9),
                 fg=TEXT_DIM, bg=BG2).pack(side="left", padx=(2, 0), pady=(8, 0))
        u = platform.uname()
        info = f"{_socket_.gethostname()}  \u00b7  {u.system} {u.release}  \u00b7  {u.machine}"
        tk.Label(bar, text=info, font=(FONT_MONO, 9),
                 fg=TEXT_DIM, bg=BG2).pack(side="right", padx=16)
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

    def _notebook(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        nb.add(SysInfoTab(nb, self._cfg, self._save), text="  \U0001f4ca  Sistema  ")
        nb.add(ToolsTab(nb, self._cfg, self._save,
                        cfg_key="tools",
                        tab_title="Ferramentas do Sistema",
                        tab_subtitle="Diagn\u00f3stico, manuten\u00e7\u00e3o e monitoramento"),
               text="  \U0001f6e0  Ferramentas  ")
        nb.add(ToolsTab(nb, self._cfg, self._save,
                        cfg_key="custom_tools",
                        tab_title="Personaliza\u00e7\u00e3o do Sistema",
                        tab_subtitle="Seus comandos para configurar e ajustar o sistema"),
               text="  \U0001f39b  Personaliza\u00e7\u00e3o  ")

    def _save(self):
        save(self._cfg)


if __name__ == "__main__":
    App().mainloop()
