# OmniVault-AI-Enterprise

Modular Python endpoint monitoring prototype combining real-time File Integrity Monitoring (FIM), local shadow-copy rollback, mutual watchdog supervision, and AI-assisted event triage.

**Portfolio & Live Showcase:** [ahmed-smail.me](https://ahmed-smail.me)

---

## Overview

`OmniVault-AI-Enterprise` places sensitive directories under active local observation. When anomalous modification, ransomware-style entropy shifts, or suspect behavior occurs on watched assets, the monitoring loop triggers automated in-place locking, shadow-copy recovery, forensic event logging, and optional Groq Cloud LLM incident summarization.

---

## Key Features

- **4-Tab Command Center GUI:** Built around Dashboard radar telemetry, Protected Vault drag-and-drop list, Groq AI Copilot Q&A, and Settings / Defense Controls (`main.py`).
- **Real-Time FIM & DLP Engine (`fim_dlp_engine.py`):** Continuously monitors designated paths and isolates unauthorized changes.
- **Cryptographic Locking & Core (`security_core.py`):** In-place authenticated encryption and key-derivation primitives (`PBKDF2-HMAC-SHA256`, `AES-GCM` / `Fernet`) using dedicated file magic headers.
- **Mutual Watchdog Supervision (`watchdog_guard.py`):** Tracks process heartbeat continuity across watcher threads/subprocesses.
- **Forensic Audit & Self-Test Suite (`forensic_engine.py`, `redteam_audit_and_pentest.py`):** Structured local event capture alongside automated defense validation scripts.

---

## Architecture & Module Breakdown

| Module | Responsibility |
| :--- | :--- |
| `main.py` | CustomTkinter command center interface and thread-safe `_ui_queue` coordinator |
| `fim_dlp_engine.py` | Real-time File Integrity Monitoring, behavioral heuristics, and DLP enforcement |
| `security_core.py` | Cryptographic locking (`LOCKED_FILE_MAGIC_HEADER`), hashing, and key management |
| `forensic_engine.py` | Structured incident telemetry capture and local shadow/recovery ledger |
| `watchdog_guard.py` | `MutualWatchdogController` process health and anti-tamper heartbeat loop |
| `ai_and_notifiers.py` | `NotificationOrchestrator` and Groq API log analysis integration |
| `config_and_i18n.py` | Configuration state, defense shield toggles, and string localization |
| `redteam_audit_and_pentest.py` | Automated local defense verification and attack-simulation checks |

---

## Dependencies & Setup

Inspect `requirements.txt` and configure your environment (note: `main.py` expects an environment/asset setup via local runtime modules):

```bash
git clone https://github.com/ahmedfsmaili2009-cmd/OmniVault-AI-Enterprise.git
cd OmniVault-AI-Enterprise
pip install -r requirements.txt
```

*Requires a user-supplied Groq API key inside application settings for optional cloud LLM log summaries.*

---

## Academic Verification

- **IBM Ethical Hacking & Incident Response:** [View Official Certificate](./Certificates/IBM_Ethical_Hacking_Capstone.pdf)
- **Vanderbilt University — Prompt Engineering for ChatGPT:** [View Official Certificate](./Certificates/Vanderbilt_Prompt_Engineering.pdf)
- **Full Portfolio Context:** [https://ahmed-smail.me](https://ahmed-smail.me)
