# PANDORA (versão gratuita) - Copyright (C) 2026 Suavi
# SPDX-License-Identifier: LicenseRef-PANDORA-Gratuito
"""IAs de texto instaladas como aplicativo, fora do npm e do PATH: onde o Windows as guarda.

O aplicativo do Codex vem da Loja da Microsoft e traz dentro dele o codex.exe de verdade (app/resources), o mesmo da linha
de comando e com o mesmo login (~/.codex). A pasta da Loja não deixa listar e troca de nome a cada atualização, então o
caminho sai do registro de pacotes do usuário. O aplicativo do Antigravity (o editor) não traz o agy, a linha de comando que
o PANDORA usa: o agy é instalado à parte, e aqui só se descobre se o aplicativo está no PC, para o aviso dizer o que falta.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

PACOTES = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages"
CODEX_PACOTE = "OpenAI.Codex_"  # com o "_": o pacote de apoio (OpenAI.CodexPrimaryRuntime...) fica de fora
CODEX_AUSENTE = ("Codex não encontrado. Instale o aplicativo Codex (Loja da Microsoft) ou a linha de comando "
                 "('npm i -g @openai/codex') e entre com a sua conta.")
AGY_INSTALAR = "irm https://antigravity.google/cli/install.ps1 | iex"
ANTIGRAVITY_SO_O_APP = ("O aplicativo Antigravity está instalado, mas o PANDORA conversa com ele pela linha de comando dele, o agy, "
                        f"que é instalada à parte. No PowerShell: {AGY_INSTALAR}. Depois rode agy uma vez para entrar com a "
                        "conta Google e volte aqui.")
ANTIGRAVITY_AUSENTE = f"Antigravity (agy) não encontrado. No PowerShell: {AGY_INSTALAR}. Depois rode agy uma vez para entrar com a conta."


def _pacotes(prefixo: str) -> list[tuple[str, Path]]:
    """(nome completo, pasta) dos aplicativos da Loja deste usuário com o nome começando pelo prefixo; vazio fora do Windows
    ou sem acesso ao registro."""
    try:
        import winreg
        raiz = winreg.OpenKey(winreg.HKEY_CURRENT_USER, PACOTES)
    except (ImportError, OSError):
        return []
    achados = []
    with raiz:
        for i in range(winreg.QueryInfoKey(raiz)[0]):
            try:
                nome = winreg.EnumKey(raiz, i)
                if nome.startswith(prefixo):
                    with winreg.OpenKey(raiz, nome) as pacote:
                        achados.append((nome, Path(str(winreg.QueryValueEx(pacote, "PackageRootFolder")[0]))))
            except OSError:  # pacote sem a pasta registrada ou removido no meio da leitura: os outros continuam
                continue
    return achados


def _versao(nome: str) -> tuple[int, ...]:
    """OpenAI.Codex_26.1209.5187.0_x64__2p2nqsd0c76g0 → (26, 1209, 5187, 0)."""
    return tuple(int(n) for n in re.findall(r"\d+", nome.split("_")[1]))


def codex_do_aplicativo() -> str | None:
    """O codex.exe de dentro do aplicativo Codex da Loja (o da versão mais nova); None sem o aplicativo."""
    do_codex = sorted(_pacotes(CODEX_PACOTE), key=lambda p: _versao(p[0]), reverse=True)
    return next((str(exe) for _, pasta in do_codex if (exe := pasta / "app" / "resources" / "codex.exe").is_file()), None)


def antigravity_aplicativo() -> bool:
    """O editor do Antigravity está no PC (instalação do usuário ou de todos)?"""
    pastas = (Path(os.environ.get("LOCALAPPDATA", "")) / "Programs", Path(os.environ.get("ProgramFiles", "")))
    return any((p / "Antigravity" / "Antigravity.exe").is_file() for p in pastas)


def agy_candidato(configurado: str | None) -> str | None:
    """O agy da config, do PATH ou da pasta do instalador oficial, sem conferir se abre; None se não há nenhum."""
    padrao = Path(os.environ.get("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe"
    return configurado or which_atualizado("agy") or (str(padrao) if padrao.is_file() else None)


def aviso_sem_agy() -> str:
    """O erro quando não há nenhum agy: com o editor no PC, explica que o agy é instalado à parte."""
    return ANTIGRAVITY_SO_O_APP if antigravity_aplicativo() else ANTIGRAVITY_AUSENTE


def antigravity_so_o_app(configurado: str | None) -> str | None:
    """O aviso da tela: só o editor no PC e nenhum agy (um agy que não abre tem o aviso dele, "instalado com defeito")."""
    return None if agy_candidato(configurado) or not antigravity_aplicativo() else ANTIGRAVITY_SO_O_APP


def path_do_registro() -> str:
    """PATH atualizado do Registro do Windows (acha CLIs instaladas com o PANDORA já aberto); fora do Windows devolve ''."""
    try:
        import winreg
    except ImportError:
        return ""
    partes = []
    chaves = ((winreg.HKEY_CURRENT_USER, r"Environment"),
              (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"))
    for raiz, sub in chaves:
        try:
            with winreg.OpenKey(raiz, sub) as k:
                v = os.path.expandvars(str(winreg.QueryValueEx(k, "Path")[0]))
                if v:
                    partes.append(v)
        except OSError:
            continue
    return os.pathsep.join(partes)


def which_atualizado(nome: str) -> str | None:
    """Procura no PATH do processo e, se não achar, no PATH atualizado do Registro do Windows."""
    c = shutil.which(nome)
    if c:
        return c
    reg = path_do_registro()
    return shutil.which(nome, path=reg) if reg else None


def claude_candidato(configurado: str | None) -> str | None:
    """Claude Code oficial: config, pastas padrão (~/.local/bin, ~/.claude/local), PATH atualizado ou npm; nunca Claude-Data."""
    if configurado:
        return configurado
    home = Path.home()
    appdata = Path(os.environ.get("APPDATA", ""))
    fixos = [home / ".local" / "bin" / "claude.exe", home / ".claude" / "local" / "claude.exe",
             appdata / "npm" / "claude.exe", appdata / "npm" / "claude.cmd"]
    c = next((str(p) for p in fixos if p.is_file()), None) or which_atualizado("claude")
    return None if c and "Claude-Data" in c else c


_OPENCODE_GUI_PASTAS = ("@opencodedesktop", "ai.opencode.desktop", "opencode")


def _eh_gui_opencode(p: Path) -> bool:
    """No Windows, OpenCode.exe dentro da pasta do app Desktop é a janela visual (abre e fecha em 'run'), nunca o CLI."""
    if p.name.lower() != "opencode.exe":
        return False
    partes = {x.lower() for x in p.parts}
    return "programs" in partes and any(g in partes for g in _OPENCODE_GUI_PASTAS)


def opencode_candidatos() -> list[Path]:
    """Somente o motor CLI do OpenCode (opencode-cli.exe nas pastas do Desktop, ou opencode.exe nativo CLI fora do app GUI)."""
    loc = Path(os.environ.get("LOCALAPPDATA", ""))
    pastas = [loc / "Programs" / "@opencodedesktop" / "resources", loc / "Programs" / "ai.opencode.desktop" / "resources",
              loc / "Programs" / "ai.opencode.desktop", loc / "ai.opencode.desktop" / "resources",
              loc / "ai.opencode.desktop", loc / "Programs" / "OpenCode" / "resources", loc / "OpenCode" / "resources"]
    achados = [p / "opencode-cli.exe" for p in pastas]
    nativo = which_atualizado("opencode")
    if nativo:
        from .plataforma import eh_windows

        p = Path(nativo)
        if eh_windows():
            if nativo.lower().endswith(".exe") and not _eh_gui_opencode(p):
                achados.append(p)
        else:
            # Linux/macOS: CLI nativo no PATH (ex.: /usr/bin/opencode); nunca o GUI do Desktop
            achados.append(p)
    return achados


def opencode_dica_vazia(exe: str, modelo: str) -> str:
    """Quando o OpenCode devolve resposta vazia, confere 'models' para avisar se falta login/modelo configurado."""
    try:
        r = subprocess.run([exe, "models"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=8, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        lista = [l.strip() for l in (r.stdout or "").splitlines() if "/" in l]
        if r.returncode == 0 and lista and modelo and modelo not in lista:
            return f" (o modelo '{modelo}' não está disponível na sua conta OpenCode; disponíveis: {', '.join(lista[:3])})"
        if r.returncode == 0 and not lista:
            return " (nenhum modelo configurado no OpenCode: abra o OpenCode e conecte um provedor)"
    except Exception:
        pass
    return ""
