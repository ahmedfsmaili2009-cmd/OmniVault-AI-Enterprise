#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OmniVault AI — Enterprise Endpoint DLP, Neural FIM & Anti-Tamper Watchdog (v3.9 Anti-Freeze & Groq AI Edition)
Module: forensic_engine.py
Purpose: Implements the Primary Digital Forensic Evidence Engine (100% default on all PCs,
         requiring zero camera hardware) and the strictly opt-in Secondary Webcam module
         (disabled by default: enable_webcam = False).
         v3.9 Critical Fix:
         - Eliminates the Win32 same-process `GetWindowTextLengthW` / `GetWindowTextW` synchronous
           cross-thread `SendMessage` deadlock when the foreground window is OmniVault's own GUI!
         - Adds a lock-free in-memory `collections.deque` cache for `load_recent_incidents()` so
           the GUI thread never blocks on disk I/O or lock contention.
"""

from __future__ import annotations

import collections
import datetime
import getpass
import hashlib
import json
import os
import platform
import secrets
import socket
import threading
import time
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional

from PIL import Image, ImageDraw, ImageGrab

from assets_manager import get_font, get_persistent_app_dir


_CACHED_HOST_IP: Optional[tuple[str, str]] = None
_CACHED_BASE_CANVAS: Optional[Image.Image] = None
_CACHED_RAW_SCREEN: Optional[Image.Image] = None
_CACHED_RAW_SCREEN_TS: float = 0.0


def get_exact_timestamp_with_tz() -> str:
    """
    Return exact millisecond/microsecond timestamp with local timezone offset:
    Format: YYYY-MM-DD HH:MM:SS.fff (UTC+HH:MM)
    """
    now = datetime.datetime.now().astimezone()
    ms = int(now.microsecond / 1000)
    tz_offset = now.strftime("%z")
    if len(tz_offset) == 5:
        tz_formatted = f"UTC{tz_offset[:3]}:{tz_offset[3:]}"
    else:
        tz_formatted = "UTC+00:00"
    return f"{now.strftime('%Y-%m-%d %H:%M:%S')}.{ms:03d} ({now.microsecond:06d}us {tz_formatted})"


def get_os_employee_username() -> str:
    """Retrieve the logged-in OS employee username reliably across Windows and POSIX."""
    for env_key in ("USERNAME", "USER", "LOGNAME"):
        val = os.environ.get(env_key)
        if val:
            return val
    try:
        return getpass.getuser()
    except Exception:
        return "unknown_user"


def get_hostname_and_local_ip() -> tuple[str, str]:
    """Retrieve machine hostname and primary local IPv4 address (cached for sub-ms speed)."""
    global _CACHED_HOST_IP
    if _CACHED_HOST_IP is not None:
        return _CACHED_HOST_IP

    try:
        hostname = socket.gethostname()
    except Exception:
        hostname = "unknown-host"

    local_ip = "127.0.0.1"
    try:
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "127.0.0.1"

    _CACHED_HOST_IP = (hostname, local_ip)
    return _CACHED_HOST_IP


def get_active_window_title() -> str:
    """
    Retrieve the current foreground window title on Windows without EVER deadlocking
    the Tkinter Main GUI Thread:
    1. Checks `GetWindowThreadProcessId` FIRST — if the foreground window belongs to
       our own process (`os.getpid()`), returns immediately without sending `WM_GETTEXT`!
    2. For external processes, uses `SendMessageTimeoutW(..., SMTO_ABORTIFHUNG, 4)` (4ms max)
       instead of blocking `GetWindowTextLengthW` / `GetWindowTextW`.
    """
    if platform.system().lower().startswith("win"):
        try:
            import ctypes
            user32 = ctypes.windll.user32
            user32.GetForegroundWindow.argtypes = []
            user32.GetForegroundWindow.restype = ctypes.c_void_p
            user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
            user32.GetWindowThreadProcessId.restype = ctypes.c_uint32
            user32.SendMessageTimeoutW.argtypes = [
                ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_wchar_p,
                ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_size_t)
            ]
            user32.SendMessageTimeoutW.restype = ctypes.c_ssize_t

            hwnd = user32.GetForegroundWindow()
            if hwnd:
                pid_val = ctypes.c_uint32(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid_val))
                if int(pid_val.value) == os.getpid():
                    return "OmniVault AI Command Center"

                WM_GETTEXT = 0x000D
                SMTO_ABORTIFHUNG = 0x0002
                buf = ctypes.create_unicode_buffer(256)
                res_len = ctypes.c_size_t(0)
                ok = user32.SendMessageTimeoutW(hwnd, WM_GETTEXT, 255, buf, SMTO_ABORTIFHUNG, 4, ctypes.byref(res_len))
                if ok and buf.value:
                    return buf.value.strip()
        except Exception:
            pass
    return "Desktop / Active Session Workspace"


def _get_base_forensic_canvas() -> Image.Image:
    """Return a pre-rendered 1920x1080 cyber-grid base canvas for ultra-fast (<15ms) cloning."""
    global _CACHED_BASE_CANVAS
    if _CACHED_BASE_CANVAS is not None:
        return _CACHED_BASE_CANVAS.copy()

    width, height = 1920, 1080
    canvas = Image.new("RGBA", (width, height), (11, 16, 28, 255))
    draw = ImageDraw.Draw(canvas)

    for x in range(0, width, 40):
        draw.line([(x, 0), (x, height)], fill=(20, 32, 56, 255), width=1)
    for y in range(0, height, 40):
        draw.line([(0, y), (width, y)], fill=(20, 32, 56, 255), width=1)

    draw.rounded_rectangle([120, 190, 1800, 890], radius=14, fill=(17, 24, 39, 255), outline=(0, 240, 255, 255), width=3)
    draw.rectangle([120, 190, 1800, 255], fill=(14, 34, 60, 255))

    _CACHED_BASE_CANVAS = canvas
    return canvas.copy()


class ForensicEngine:
    """
    Primary Digital Forensic Evidence Engine (v3.9 Anti-Freeze Edition).
    - 100% Camera-Free by default (`enable_webcam = False`).
    - Captures high-resolution desktop screenshots and stamps forensic metadata directly onto the image.
    - Maintains a fast in-memory ring buffer (`_memory_records`) so GUI telemetry reads take <0.001ms.
    """

    def __init__(self, base_dir: Optional[Path] = None):
        self.base_dir = get_persistent_app_dir(base_dir)
        self.forensics_dir = self.base_dir / "forensics"
        self.forensics_dir.mkdir(parents=True, exist_ok=True)
        self.audit_log_file = self.forensics_dir / "forensic_audit_log.jsonl"
        self._lock = threading.RLock()
        self._title_font = get_font(28, bold=True)
        self._mono_font = get_font(19, bold=False)
        self._hdr_font = get_font(22, bold=True)
        self._sub_font = get_font(18, bold=False)
        self._memory_records: Deque[Dict[str, Any]] = collections.deque(maxlen=120)
        self._preload_memory_records()

    def _preload_memory_records(self) -> None:
        if not self.audit_log_file.exists():
            return
        try:
            lines = self.audit_log_file.read_text(encoding="utf-8", errors="ignore").splitlines()
            for ln in lines[-120:]:
                if ln.strip():
                    self._memory_records.append(json.loads(ln))
        except Exception:
            pass

    def _grab_desktop_or_render_workspace(
        self,
        event_type: str,
        target_path: str,
        offending_process: str,
        timestamp_str: str,
        username: str,
        hostname: str,
        local_ip: str,
    ) -> Image.Image:
        global _CACHED_RAW_SCREEN, _CACHED_RAW_SCREEN_TS
        now_ts = time.time()
        if "_CACHED_RAW_SCREEN" in globals() and _CACHED_RAW_SCREEN is not None and (now_ts - _CACHED_RAW_SCREEN_TS) < 0.8:
            return _CACHED_RAW_SCREEN.copy()
        if os.environ.get("DISPLAY") or platform.system().lower().startswith("win"):
            try:
                img = ImageGrab.grab()
                if img and img.width >= 320 and img.height >= 240:
                    rgba = img.convert("RGBA")
                    _CACHED_RAW_SCREEN = rgba
                    _CACHED_RAW_SCREEN_TS = now_ts
                    return rgba.copy()
            except Exception:
                pass

        canvas = _get_base_forensic_canvas()
        draw = ImageDraw.Draw(canvas)
        draw.text(
            (150, 207),
            f"OMNIVAULT AI v3.9 — PRIMARY DIGITAL FORENSIC DESKTOP CAPTURE [{event_type}]",
            font=self._title_font,
            fill=(0, 240, 255, 255),
        )

        lines = [
            f"INCIDENT TIMESTAMP (EXACT) : {timestamp_str}",
            f"LOGGED-IN OS EMPLOYEE USER : {username}",
            f"ENDPOINT HOSTNAME & IP     : {hostname} ({local_ip})",
            f"OPERATING SYSTEM PLATFORM  : {platform.platform()}",
            f"OFFENDING PROCESS / ACTOR  : {offending_process}",
            f"TARGET PROTECTED RESOURCE  : {target_path}",
            f"GUARDIAN WATCHDOG PID      : {os.getpid()}",
        ]

        y_cursor = 290
        for ln in lines:
            draw.text((155, y_cursor), ln, font=self._mono_font, fill=(226, 232, 240, 255))
            y_cursor += 42

        return canvas

    def _stamp_forensic_watermark_banner(
        self,
        screenshot: Image.Image,
        incident_id: str,
        timestamp_str: str,
        username: str,
        hostname: str,
        local_ip: str,
        offending_process: str,
        window_title: str,
        target_path: str,
        action_taken: str,
        event_type: str,
    ) -> Image.Image:
        img = screenshot.convert("RGB")
        w, h = img.size
        odraw = ImageDraw.Draw(img)

        header_h = max(115, int(h * 0.11))
        footer_h = max(95, int(h * 0.09))

        odraw.rectangle([0, 0, w, header_h], fill=(9, 13, 22))
        odraw.line([(0, header_h - 3), (w, header_h - 3)], fill=(239, 68, 68), width=4)

        odraw.rectangle([0, h - footer_h, w, h], fill=(9, 13, 22))
        odraw.line([(0, h - footer_h), (w, h - footer_h)], fill=(0, 240, 255), width=3)

        line1 = f"OMNIVAULT AI v3.9 FORENSIC EVIDENCE [{incident_id}]  |  EVENT: {event_type}  |  TIME: {timestamp_str}"
        line2 = (
            f"EMPLOYEE OS USER: {username}  |  HOST: {hostname} ({local_ip})  |  "
            f"PROCESS: {offending_process}  |  WINDOW: {window_title[:55]}"
        )
        odraw.text((20, 16), line1, font=self._hdr_font, fill=(255, 90, 90))
        odraw.text((20, 16 + int(header_h * 0.45)), line2, font=self._sub_font, fill=(248, 250, 252))

        fline1 = f"TARGET PATH: {target_path}"
        fline2 = f"DEFENSE ACTION TAKEN: {action_taken}"
        odraw.text((20, h - footer_h + 14), fline1, font=self._sub_font, fill=(0, 240, 255))
        odraw.text((20, h - footer_h + 14 + int(footer_h * 0.44)), fline2, font=self._sub_font, fill=(16, 185, 129))

        return img

    def _capture_optional_webcam(self, file_prefix: str) -> Optional[str]:
        """Secondary Optional Webcam Module: ONLY called if enable_webcam is explicitly True."""
        result_holder: Dict[str, Optional[str]] = {"path": None}

        def _worker() -> None:
            try:
                import cv2  # type: ignore
                cap = cv2.VideoCapture(0)
                if cap is not None and cap.isOpened():
                    ret, frame = cap.read()
                    cap.release()
                    if ret and frame is not None:
                        out_path = self.forensics_dir / f"webcam_{file_prefix}.png"
                        cv2.imwrite(str(out_path), frame)
                        result_holder["path"] = str(out_path)
            except Exception:
                pass

        t = threading.Thread(target=_worker, daemon=True)
        t.start()
        t.join(timeout=1.5)
        return result_holder["path"]

    def capture_incident_evidence(
        self,
        event_type: str,
        target_path: str,
        offending_process: str,
        action_taken: str,
        extra_notes: str = "",
        enable_webcam: bool = False,
        active_window_override: Optional[str] = None,
    ) -> Dict[str, Any]:
        window_title = active_window_override or get_active_window_title()
        with self._lock:
            now_dt = datetime.datetime.now().astimezone()
            file_ts = now_dt.strftime("%Y%m%d_%H%M%S_%f")
            incident_id = f"OV-{now_dt.strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
            exact_timestamp = get_exact_timestamp_with_tz()
            username = get_os_employee_username()
            hostname, local_ip = get_hostname_and_local_ip()

            raw_screen = self._grab_desktop_or_render_workspace(
                event_type=event_type,
                target_path=target_path,
                offending_process=offending_process,
                timestamp_str=exact_timestamp,
                username=username,
                hostname=hostname,
                local_ip=local_ip,
            )

            watermarked = self._stamp_forensic_watermark_banner(
                screenshot=raw_screen,
                incident_id=incident_id,
                timestamp_str=exact_timestamp,
                username=username,
                hostname=hostname,
                local_ip=local_ip,
                offending_process=offending_process,
                window_title=window_title,
                target_path=target_path,
                action_taken=action_taken,
                event_type=event_type,
            )

            screenshot_filename = f"screen_evidence_{file_ts}.png"
            screenshot_path = self.forensics_dir / screenshot_filename
            watermarked.save(screenshot_path, format="PNG", compress_level=1)
            screenshot_sha256 = hashlib.sha256(screenshot_path.read_bytes()).hexdigest()

            webcam_path: Optional[str] = None
            if enable_webcam is True:
                webcam_path = self._capture_optional_webcam(file_ts)

            record: Dict[str, Any] = {
                "incident_id": incident_id,
                "timestamp": exact_timestamp,
                "timestamp_epoch": time.time(),
                "event_type": event_type,
                "os_username": username,
                "hostname": hostname,
                "local_ip": local_ip,
                "offending_process": offending_process,
                "active_window": window_title,
                "target_path": target_path,
                "action_taken": action_taken,
                "extra_notes": extra_notes,
                "screenshot_path": str(screenshot_path),
                "screenshot_sha256": screenshot_sha256,
                "webcam_path": webcam_path,
                "webcam_enabled": bool(enable_webcam),
            }

            self._memory_records.append(record)
            try:
                with self.audit_log_file.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(record, ensure_ascii=False) + "\n")
            except Exception:
                pass

            return record

    def load_recent_incidents(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Return recent incidents from the fast in-memory ring buffer (fallback to disk if empty)."""
        if self._memory_records:
            items = list(self._memory_records)
            return list(reversed(items[-limit:]))
        records: List[Dict[str, Any]] = []
        if not self.audit_log_file.exists():
            return records
        try:
            lines = self.audit_log_file.read_text(encoding="utf-8", errors="ignore").splitlines()
            for ln in reversed(lines[-limit:]):
                if ln.strip():
                    records.append(json.loads(ln))
        except Exception:
            pass
        return records
