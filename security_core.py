#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OmniVault AI — Enterprise Endpoint DLP, Neural FIM & Anti-Tamper Watchdog (v3.0 Zero-Bypass)
Module: security_core.py
Purpose: Implements PBKDF2-HMAC-SHA256 (600,000 iterations + cryptographic random salt)
         Master Admin Password + Duress Panic Password authentication, AES-256 (Fernet)
         encrypted config.json with anti-replay sequence counters & shadow self-healing,
         True In-Place Cryptographic Vault Lockdown State (`is_vault_locked` / `set_vault_locked`),
         Immediate Cross-Process Daemon Key Sealing (fixing the v2.0 first-launch key mismatch),
         PyInstaller `--onefile` persistent path resolution, 3-strike Brute-Force Audit Trap,
         Self-Tamper Source Protection, and OS Auto-Startup.
"""

from __future__ import annotations

import base64
import copy
import getpass
import hashlib
import hmac
import json
import os
import platform
import secrets
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from assets_manager import get_persistent_app_dir
from config_and_i18n import DEFAULT_CONFIG


PBKDF2_ITERATIONS = 600_000
BRUTE_FORCE_THRESHOLD = 3
LOCKED_FILE_MAGIC_HEADER = b"OMNIVAULT_LOCKED_AES256_V3::"


def derive_fernet_key(password: str, salt: bytes, iterations: int = PBKDF2_ITERATIONS) -> bytes:
    """Derive a 32-byte URL-safe base64 key for AES-256/Fernet using PBKDF2-HMAC-SHA256."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    raw_key = kdf.derive(password.encode("utf-8"))
    return base64.urlsafe_b64encode(raw_key)


def compute_password_verifier(password: str, verifier_salt: bytes, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Compute a separate PBKDF2-HMAC-SHA256 verifier digest."""
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        verifier_salt,
        iterations,
        dklen=32,
    )
    return dk.hex()


class SecurityCore:
    """
    Central security authority for OmniVault AI v3.0 (Zero-Bypass Edition).
    Guarantees:
    1. Persistent directory resolution even when compiled with PyInstaller `--onefile`.
    2. Immediate cross-process daemon key sealing so `main` and `watchdog_guard` ALWAYS share
       the exact same AES-256 key from millisecond zero.
    3. Coordinated `vault_locked` state so emergency in-place encryption and FIM self-healing
       work together instead of fighting each other.
    """

    def __init__(
        self,
        base_dir: Optional[Path] = None,
        forensic_incident_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        self.base_dir = get_persistent_app_dir(base_dir)

        self.auth_file = self.base_dir / ".omnivault_auth.json"
        self.config_file = self.base_dir / "config.json"
        self.shadow_dir = self.base_dir / ".omnivault_shadow"
        self.shadow_dir.mkdir(parents=True, exist_ok=True)
        self.daemon_seal_file = self.shadow_dir / ".daemon_vault_seal.json"
        self.vault_lock_state_file = self.shadow_dir / ".vault_lock_state.enc"
        self.config_backup_file = self.shadow_dir / ".config_sealed.bak"
        self.clean_exit_file = self.shadow_dir / ".omnivault_clean_exit.sig"

        self.forensic_callback = forensic_incident_callback
        self._lock = threading.RLock()

        self.admin_unlocked: bool = False
        self._vault_locked_cached: bool = False
        self.failed_attempts: int = 0
        self._expected_sequence: int = 0
        self._used_nonces: Set[str] = set()
        self._config_cache: Dict[str, Any] = copy.deepcopy(DEFAULT_CONFIG)

        self._vault_key_bytes: bytes = b""
        self._vault_fernet: Optional[Fernet] = None

        self._self_files_backup: Dict[str, bytes] = {}
        self._self_files_hashes: Dict[str, str] = {}

        self._ensure_or_load_daemon_vault_key()
        self._load_existing_state()

    def _get_machine_binding_secret(self) -> str:
        host = socket.gethostname()
        user = getpass.getuser()
        plat = platform.platform()
        return f"OmniVaultAI::{host}::{user}::{plat}::DaemonSeal_v3"

    def _ensure_or_load_daemon_vault_key(self) -> None:
        """
        Ensure a persistent machine-sealed AES-256 vault key exists on disk immediately,
        even before `initialize_master_password` is called, so companion processes never
        generate conflicting random keys.
        """
        with self._lock:
            if self.auth_file.exists():
                try:
                    auth_data = json.loads(self.auth_file.read_text(encoding="utf-8"))
                    daemon_salt = bytes.fromhex(auth_data["daemon_salt"])
                    daemon_key = derive_fernet_key(self._get_machine_binding_secret(), daemon_salt, iterations=120_000)
                    daemon_fernet = Fernet(daemon_key)
                    self._vault_key_bytes = daemon_fernet.decrypt(auth_data["sealed_vault_key"].encode("utf-8"))
                    self._vault_fernet = Fernet(self._vault_key_bytes)
                    return
                except Exception:
                    pass

            if self.daemon_seal_file.exists():
                try:
                    seal_data = json.loads(self.daemon_seal_file.read_text(encoding="utf-8"))
                    daemon_salt = bytes.fromhex(seal_data["daemon_salt"])
                    daemon_key = derive_fernet_key(self._get_machine_binding_secret(), daemon_salt, iterations=120_000)
                    daemon_fernet = Fernet(daemon_key)
                    self._vault_key_bytes = daemon_fernet.decrypt(seal_data["sealed_vault_key"].encode("utf-8"))
                    self._vault_fernet = Fernet(self._vault_key_bytes)
                    return
                except Exception:
                    pass

            # Create and persist new daemon-sealed vault key
            new_key = Fernet.generate_key()
            daemon_salt = secrets.token_bytes(32)
            daemon_key = derive_fernet_key(self._get_machine_binding_secret(), daemon_salt, iterations=120_000)
            daemon_fernet = Fernet(daemon_key)
            seal_payload = {
                "daemon_salt": daemon_salt.hex(),
                "sealed_vault_key": daemon_fernet.encrypt(new_key).decode("utf-8"),
                "created_at": time.time(),
            }
            try:
                self.daemon_seal_file.write_text(json.dumps(seal_payload, indent=2), encoding="utf-8")
            except Exception:
                pass
            self._vault_key_bytes = new_key
            self._vault_fernet = Fernet(new_key)

    def is_initialized(self) -> bool:
        return self.auth_file.exists()

    def _load_existing_state(self) -> None:
        if not self.auth_file.exists():
            return
        try:
            auth_data = json.loads(self.auth_file.read_text(encoding="utf-8"))
            self._expected_sequence = int(auth_data.get("sequence_id", 0))
            daemon_salt = bytes.fromhex(auth_data["daemon_salt"])
            daemon_key = derive_fernet_key(self._get_machine_binding_secret(), daemon_salt, iterations=120_000)
            daemon_fernet = Fernet(daemon_key)
            encrypted_vault_key = auth_data["sealed_vault_key"].encode("utf-8")
            self._vault_key_bytes = daemon_fernet.decrypt(encrypted_vault_key)
            self._vault_fernet = Fernet(self._vault_key_bytes)
            self.load_config()
        except Exception:
            pass

    def is_vault_locked(self, fast_cache: bool = False) -> bool:
        """Return True if the protected files are currently in Emergency AES-256 In-Place Lockdown."""
        if fast_cache:
            return self._vault_locked_cached
        with self._lock:
            if not self.vault_lock_state_file.exists():
                self._vault_locked_cached = False
                return False
            try:
                raw = self.decrypt_bytes(self.vault_lock_state_file.read_bytes())
                state = json.loads(raw.decode("utf-8"))
                val = bool(state.get("vault_locked", False))
                self._vault_locked_cached = val
                return val
            except Exception:
                self._vault_locked_cached = False
                return False

    def set_vault_locked(self, locked: bool, reason: str = "") -> None:
        """Persistently set or clear the Emergency AES-256 In-Place Vault Lockdown state."""
        self._vault_locked_cached = bool(locked)
        with self._lock:
            try:
                if not locked:
                    if self.vault_lock_state_file.exists():
                        self.vault_lock_state_file.unlink()
                    return
                payload = {
                    "vault_locked": True,
                    "reason": reason,
                    "timestamp": time.time(),
                    "pid": os.getpid(),
                }
                enc = self.encrypt_bytes(json.dumps(payload).encode("utf-8"))
                self.vault_lock_state_file.write_bytes(enc)
            except Exception:
                pass

    def initialize_master_password(self, master_password: str, duress_password: Optional[str] = None) -> bool:
        """
        First-launch initialization:
        Hashes the Master Password using PBKDF2-HMAC-SHA256 (600,000 iterations + random salt),
        derives the AES-256 Fernet key, and encrypts config.json.
        """
        if not master_password or len(master_password) < 6:
            raise ValueError("Master Admin Password must be at least 6 characters.")

        with self._lock:
            kdf_salt = secrets.token_bytes(32)
            verifier_salt = secrets.token_bytes(32)
            daemon_salt = secrets.token_bytes(32)

            master_fernet_key = derive_fernet_key(master_password, kdf_salt, PBKDF2_ITERATIONS)
            master_fernet = Fernet(master_fernet_key)

            vault_key = self._vault_key_bytes or Fernet.generate_key()
            self._vault_key_bytes = vault_key
            self._vault_fernet = Fernet(vault_key)

            daemon_key = derive_fernet_key(self._get_machine_binding_secret(), daemon_salt, iterations=120_000)
            daemon_fernet = Fernet(daemon_key)

            verifier_hash = compute_password_verifier(master_password, verifier_salt, PBKDF2_ITERATIONS)
            duress_verifier = (
                compute_password_verifier(duress_password, verifier_salt, PBKDF2_ITERATIONS)
                if duress_password and len(duress_password) >= 6
                else ""
            )
            self._expected_sequence = max(1, self._expected_sequence)

            auth_metadata = {
                "kdf_algorithm": "PBKDF2-HMAC-SHA256",
                "iterations": PBKDF2_ITERATIONS,
                "kdf_salt": kdf_salt.hex(),
                "verifier_salt": verifier_salt.hex(),
                "password_verifier": verifier_hash,
                "duress_verifier": duress_verifier,
                "master_sealed_vault_key": master_fernet.encrypt(vault_key).decode("utf-8"),
                "daemon_salt": daemon_salt.hex(),
                "sealed_vault_key": daemon_fernet.encrypt(vault_key).decode("utf-8"),
                "sequence_id": self._expected_sequence,
                "created_at": time.time(),
            }
            auth_hmac = hmac.new(
                vault_key,
                json.dumps(auth_metadata, sort_keys=True).encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            auth_metadata["integrity_hmac"] = auth_hmac

            self.auth_file.write_text(json.dumps(auth_metadata, indent=2), encoding="utf-8")
            self.admin_unlocked = False
            self.failed_attempts = 0
            self._config_cache["protection_active"] = True

            self.save_config(self._config_cache)
            self.snapshot_self_files()
            return True

    def verify_master_password(self, candidate_password: str, action_context: str = "Admin Auth") -> bool:
        """
        Verify Master Admin Password using constant-time comparison.
        If Duress Password is entered, triggers silent panic lock & alert.
        If wrong 3 times in a row, immediately fires the Brute-Force Audit Trap!
        """
        with self._lock:
            if not self.auth_file.exists():
                return False

            try:
                auth_data = json.loads(self.auth_file.read_text(encoding="utf-8"))
                verifier_salt = bytes.fromhex(auth_data["verifier_salt"])
                expected_verifier = auth_data["password_verifier"]
                duress_verifier = auth_data.get("duress_verifier", "")
                iterations = int(auth_data.get("iterations", PBKDF2_ITERATIONS))
            except Exception as exc:
                self._trigger_security_incident(
                    event_type="AUTH_FILE_TAMPERED",
                    target_path=str(self.auth_file),
                    action_taken="Rejected login & flagged tampered auth store",
                    details=f"Auth store corrupted or tampered: {exc}",
                )
                return False

            if not isinstance(candidate_password, str) or not candidate_password:
                candidate_hash = ""
            else:
                candidate_hash = compute_password_verifier(candidate_password, verifier_salt, iterations)

            # Check Duress / Panic Password
            if candidate_hash and duress_verifier and hmac.compare_digest(candidate_hash, duress_verifier):
                from watchdog_guard import emergency_lock_watched_files
                emergency_lock_watched_files(self.base_dir, self)
                self._trigger_security_incident(
                    event_type="DURESS_PANIC_PASSWORD_TRIGGERED",
                    target_path=str(self.base_dir),
                    action_taken="Activated Silent Duress In-Place AES-256 Lockdown & Dispatched SOS Alert",
                    details=f"🚨 CRITICAL SOS: Admin entered Duress Panic Password during '{action_context}'!",
                )
                return False

            if candidate_hash and hmac.compare_digest(candidate_hash, expected_verifier):
                try:
                    kdf_salt = bytes.fromhex(auth_data["kdf_salt"])
                    master_key = derive_fernet_key(candidate_password, kdf_salt, iterations)
                    master_fernet = Fernet(master_key)
                    unsealed_key = master_fernet.decrypt(auth_data["master_sealed_vault_key"].encode("utf-8"))
                    self._vault_key_bytes = unsealed_key
                    self._vault_fernet = Fernet(unsealed_key)
                except Exception:
                    pass

                self.failed_attempts = 0
                self.admin_unlocked = True
                return True

            self.failed_attempts += 1
            self.admin_unlocked = False

            if self.failed_attempts >= BRUTE_FORCE_THRESHOLD:
                from watchdog_guard import emergency_lock_watched_files
                emergency_lock_watched_files(self.base_dir, self)
                self._trigger_security_incident(
                    event_type="ADMIN_PASSWORD_BRUTE_FORCE",
                    target_path=str(self.auth_file),
                    action_taken="Locked Admin Gate + Encrypted Vault Files In-Place + Captured Forensic Evidence",
                    details=f"🚨 CRITICAL: Brute-force attempt on OmniVault Admin Password! ({self.failed_attempts} consecutive failed attempts during {action_context})",
                )
            return False

    def lock_admin_session(self) -> None:
        with self._lock:
            self.admin_unlocked = False

    def generate_admin_action_token(self, action_name: str, password: Optional[str] = None) -> Optional[str]:
        with self._lock:
            if password is not None:
                if not self.verify_master_password(password, action_context=action_name):
                    return None
            elif not self.admin_unlocked:
                return None

            nonce = secrets.token_hex(16)
            ts = f"{time.time():.6f}"
            payload = f"{action_name}|{ts}|{nonce}"
            sig = hmac.new(self._vault_key_bytes, payload.encode("utf-8"), hashlib.sha256).hexdigest()
            return f"{payload}|{sig}"

    def verify_admin_action_token(self, token: str, expected_action: str, max_age_seconds: float = 30.0) -> bool:
        with self._lock:
            if not token or not self._vault_key_bytes:
                return False
            parts = token.split("|")
            if len(parts) != 4:
                return False
            action_name, ts_str, nonce, sig = parts
            if action_name != expected_action:
                return False
            if nonce in self._used_nonces:
                self._trigger_security_incident(
                    event_type="AUTH_TOKEN_REPLAY_ATTACK",
                    target_path="SecurityCore::TokenVerifier",
                    action_taken="Blocked replayed authentication token",
                    details=f"Replay attack detected for action '{expected_action}' with reused nonce {nonce}",
                )
                return False
            try:
                ts = float(ts_str)
            except ValueError:
                return False
            if abs(time.time() - ts) > max_age_seconds:
                return False

            payload = f"{action_name}|{ts_str}|{nonce}"
            expected_sig = hmac.new(self._vault_key_bytes, payload.encode("utf-8"), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig, expected_sig):
                return False

            self._used_nonces.add(nonce)
            return True

    def save_config(self, config_dict: Dict[str, Any]) -> bool:
        with self._lock:
            assert self._vault_fernet is not None
            self._expected_sequence += 1
            self._config_cache = copy.deepcopy(config_dict)

            envelope_payload = {
                "sequence_id": self._expected_sequence,
                "timestamp": time.time(),
                "nonce": secrets.token_hex(16),
                "config": self._config_cache,
            }
            plaintext_bytes = json.dumps(envelope_payload, sort_keys=True).encode("utf-8")
            ciphertext_token = self._vault_fernet.encrypt(plaintext_bytes).decode("utf-8")

            outer_hmac = hmac.new(
                self._vault_key_bytes,
                f"{self._expected_sequence}:{ciphertext_token}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()

            disk_wrapper = {
                "omnivault_encrypted_config": True,
                "cipher": "AES-256-Fernet-PBKDF2-SHA256",
                "sequence_id": self._expected_sequence,
                "ciphertext": ciphertext_token,
                "hmac_sha256": outer_hmac,
            }
            serialized = json.dumps(disk_wrapper, indent=2)
            self.config_file.write_text(serialized, encoding="utf-8")
            self.config_backup_file.write_bytes(self._vault_fernet.encrypt(serialized.encode("utf-8")))

            if self.auth_file.exists():
                try:
                    auth_data = json.loads(self.auth_file.read_text(encoding="utf-8"))
                    auth_data.pop("integrity_hmac", None)
                    auth_data["sequence_id"] = self._expected_sequence
                    auth_hmac = hmac.new(
                        self._vault_key_bytes,
                        json.dumps(auth_data, sort_keys=True).encode("utf-8"),
                        hashlib.sha256,
                    ).hexdigest()
                    auth_data["integrity_hmac"] = auth_hmac
                    self.auth_file.write_text(json.dumps(auth_data, indent=2), encoding="utf-8")
                except Exception:
                    pass
            return True

    def load_config(self) -> Dict[str, Any]:
        with self._lock:
            assert self._vault_fernet is not None
            if not self.config_file.exists() and self._expected_sequence == 0:
                return copy.deepcopy(self._config_cache)

            try:
                if not self.config_file.exists():
                    raise FileNotFoundError("config.json was deleted")

                raw_text = self.config_file.read_text(encoding="utf-8")
                wrapper = json.loads(raw_text)

                seq_id = int(wrapper.get("sequence_id", -1))
                ciphertext = wrapper.get("ciphertext", "")
                provided_hmac = wrapper.get("hmac_sha256", "")

                expected_hmac = hmac.new(
                    self._vault_key_bytes,
                    f"{seq_id}:{ciphertext}".encode("utf-8"),
                    hashlib.sha256,
                ).hexdigest()

                if not hmac.compare_digest(provided_hmac, expected_hmac):
                    raise ValueError("HMAC integrity check failed on config.json")

                decrypted_bytes = self._vault_fernet.decrypt(ciphertext.encode("utf-8"))
                inner = json.loads(decrypted_bytes.decode("utf-8"))

                inner_seq = int(inner.get("sequence_id", -2))
                if inner_seq != seq_id or seq_id < self._expected_sequence:
                    raise ValueError(
                        f"Config replay or sequence rollback detected (got {seq_id}, expected >= {self._expected_sequence})"
                    )

                self._expected_sequence = seq_id
                loaded_cfg = inner.get("config", {})
                merged = copy.deepcopy(DEFAULT_CONFIG)
                merged.update(loaded_cfg)
                if not (merged.get("groq_api_key") or "").strip():
                    merged["groq_api_key"] = DEFAULT_CONFIG.get("groq_api_key", "")
                    if merged.get("ai_provider") == "deterministic":
                        merged["ai_provider"] = "groq"
                deprecated_models = {"llama-3.3-70b-versatile", "llama-3.1-8b-instant", "gemma2-9b-it", "mixtral-8x7b-32768", "llama3-70b-8192", "llama3-8b-8192"}
                if (merged.get("groq_model") or "").strip() in deprecated_models:
                    merged["groq_model"] = "openai/gpt-oss-120b"
                if merged.get("version") != DEFAULT_CONFIG.get("version"):
                    merged["language"] = "en"
                    merged["version"] = DEFAULT_CONFIG.get("version", "4.0.0-Enterprise-Standard")
                self._config_cache = merged
                return copy.deepcopy(self._config_cache)

            except Exception as tamper_err:
                healed = False
                if self.config_backup_file.exists():
                    try:
                        restored_raw = self._vault_fernet.decrypt(self.config_backup_file.read_bytes()).decode("utf-8")
                        self.config_file.write_text(restored_raw, encoding="utf-8")
                        healed = True
                    except Exception:
                        pass
                if not healed:
                    try:
                        self.save_config(self._config_cache)
                        healed = True
                    except Exception:
                        pass

                self._trigger_security_incident(
                    event_type="CONFIG_TAMPER_OR_REPLAY_DETECTED",
                    target_path=str(self.config_file),
                    action_taken="Rejected tampered config & self-healed AES-256 config.json",
                    details=f"Unauthorized tampering or replay attack on config.json blocked: {tamper_err}",
                )
                return copy.deepcopy(self._config_cache)

    def encrypt_bytes(self, data: bytes) -> bytes:
        with self._lock:
            assert self._vault_fernet is not None
            return self._vault_fernet.encrypt(data)

    def decrypt_bytes(self, token: bytes) -> bytes:
        with self._lock:
            assert self._vault_fernet is not None
            return self._vault_fernet.decrypt(token)

    def write_clean_exit_lease(self, password: Optional[str] = None) -> bool:
        with self._lock:
            assert self._vault_fernet is not None
            if password is not None:
                if not self.verify_master_password(password, action_context="Application Exit"):
                    return False
            elif not self.admin_unlocked:
                return False

            lease = {
                "authorized_by": getpass.getuser(),
                "timestamp": time.time(),
                "pid": os.getpid(),
            }
            encrypted_lease = self._vault_fernet.encrypt(json.dumps(lease).encode("utf-8"))
            self.clean_exit_file.write_bytes(encrypted_lease)
            return True

    def verify_clean_exit_lease(self, max_age_seconds: float = 15.0) -> bool:
        with self._lock:
            assert self._vault_fernet is not None
            if not self.clean_exit_file.exists():
                return False
            try:
                raw = self._vault_fernet.decrypt(self.clean_exit_file.read_bytes())
                data = json.loads(raw.decode("utf-8"))
                age = abs(time.time() - float(data.get("timestamp", 0)))
                return age <= max_age_seconds
            except Exception:
                return False

    def clear_clean_exit_lease(self) -> None:
        try:
            if self.clean_exit_file.exists():
                self.clean_exit_file.unlink()
        except Exception:
            pass

    def snapshot_self_files(self) -> None:
        with self._lock:
            assert self._vault_fernet is not None
            core_modules = [
                "assets_manager.py",
                "config_and_i18n.py",
                "security_core.py",
                "watchdog_guard.py",
                "fim_dlp_engine.py",
                "forensic_engine.py",
                "ai_and_notifiers.py",
                "main.py",
            ]
            for mod_name in core_modules:
                mod_path = self.base_dir / mod_name
                if mod_path.exists() and mod_path.is_file():
                    try:
                        raw = mod_path.read_bytes()
                        digest = hashlib.sha256(raw).hexdigest()
                        self._self_files_hashes[str(mod_path)] = digest
                        self._self_files_backup[str(mod_path)] = self._vault_fernet.encrypt(raw)
                    except Exception:
                        continue

    def verify_and_heal_self_files(self) -> List[str]:
        healed_files: List[str] = []
        with self._lock:
            assert self._vault_fernet is not None
            if not self._self_files_hashes:
                return healed_files

            for path_str, expected_hash in list(self._self_files_hashes.items()):
                p = Path(path_str)
                tampered = False
                if not p.exists():
                    tampered = True
                else:
                    try:
                        current_hash = hashlib.sha256(p.read_bytes()).hexdigest()
                        if current_hash != expected_hash:
                            tampered = True
                    except Exception:
                        tampered = True

                if tampered and path_str in self._self_files_backup:
                    try:
                        original_bytes = self._vault_fernet.decrypt(self._self_files_backup[path_str])
                        p.parent.mkdir(parents=True, exist_ok=True)
                        p.write_bytes(original_bytes)
                        healed_files.append(path_str)
                        self._trigger_security_incident(
                            event_type="SELF_TAMPER_SOURCE_RESTORED",
                            target_path=path_str,
                            action_taken="Instant Self-Healing of OmniVault Core Module",
                            details=f"Unauthorized attempt to modify or delete OmniVault AI core file '{p.name}' detected and neutralized.",
                        )
                    except Exception:
                        continue
        return healed_files

    def register_os_startup(self, app_entry_path: Optional[Path] = None) -> Dict[str, Any]:
        if getattr(sys, "frozen", False) and hasattr(sys, "executable"):
            target_script = Path(sys.executable).resolve()
        else:
            target_script = Path(app_entry_path).resolve() if app_entry_path else (self.base_dir / "main.py").resolve()
        python_exe = sys.executable or "python"
        status = {"platform": platform.system(), "registered": False, "methods": []}

        if platform.system().lower().startswith("win"):
            try:
                import winreg  # type: ignore
                cmd = f'"{python_exe}" "{target_script}" --stealth'
                if str(target_script).lower().endswith(".exe"):
                    cmd = f'"{target_script}" --stealth'
                key = winreg.OpenKey(
                    winreg.HKEY_CURRENT_USER,
                    r"Software\Microsoft\Windows\CurrentVersion\Run",
                    0,
                    winreg.KEY_SET_VALUE,
                )
                winreg.SetValueEx(key, "OmniVaultAI_EndpointGuard", 0, winreg.REG_SZ, cmd)
                winreg.CloseKey(key)
                status["registered"] = True
                status["methods"].append("HKCU_Registry_Run")
            except Exception:
                pass

            try:
                appdata = os.environ.get("APPDATA", "")
                if appdata:
                    startup_dir = Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
                    if startup_dir.exists():
                        launcher = startup_dir / "OmniVault_AI_Startup.cmd"
                        if str(target_script).lower().endswith(".exe"):
                            cmd_line = f'@echo off\r\nstart "" /B "{target_script}" --stealth\r\n'
                        else:
                            cmd_line = f'@echo off\r\nstart "" /B "{python_exe}" "{target_script}" --stealth\r\n'
                        launcher.write_text(cmd_line, encoding="utf-8")
                        status["registered"] = True
                        status["methods"].append(str(launcher))
            except Exception:
                pass
        else:
            desktop_content = (
                "[Desktop Entry]\n"
                "Type=Application\n"
                "Name=OmniVault AI Endpoint Guard\n"
                "Comment=Autonomous Endpoint DLP, FIM & Anti-Tamper Watchdog\n"
                f'Exec="{python_exe}" "{target_script}" --stealth\n'
                "Terminal=false\n"
                "X-GNOME-Autostart-enabled=true\n"
            )
            try:
                autostart_dir = Path.home() / ".config" / "autostart"
                autostart_dir.mkdir(parents=True, exist_ok=True)
                desktop_file = autostart_dir / "omnivault_ai.desktop"
                desktop_file.write_text(desktop_content, encoding="utf-8")
                status["registered"] = True
                status["methods"].append(str(desktop_file))
            except Exception:
                fallback_autostart = self.shadow_dir / "omnivault_ai.desktop"
                fallback_autostart.write_text(desktop_content, encoding="utf-8")
                status["registered"] = True
                status["methods"].append(str(fallback_autostart))

        return status

    def _trigger_security_incident(
        self,
        event_type: str,
        target_path: str,
        action_taken: str,
        details: str,
    ) -> None:
        incident = {
            "event_type": event_type,
            "target_path": target_path,
            "offending_process": f"{Path(sys.argv[0]).name if sys.argv else 'python'} (PID={os.getpid()})",
            "action_taken": action_taken,
            "details": details,
            "timestamp_epoch": time.time(),
        }
        if self.forensic_callback:
            try:
                self.forensic_callback(incident)
            except Exception:
                pass
