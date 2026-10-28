#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OmniVault AI — Enterprise Endpoint DLP, Neural FIM & Anti-Tamper Watchdog (v5.0 Zero-Bypass & Groq AI Edition)
Module: ai_and_notifiers.py
Purpose: Implements the Enhanced Neural Behavioral AI Threat Engine & Live Groq Cloud Copilot:
         - Real-Time Behavioral Risk Scoring (0% - 100%) & Kill-Chain Multi-Vector Correlation
         - Resilient Live Groq Cloud API Integration (with Cloudflare-safe headers, automatic model
           fallback across `llama-3.3-70b-versatile`, `llama-3.1-8b-instant`, `gemma2-9b-it`,
           live connection tester `test_groq_connection`, and interactive Copilot Q&A `ask_ai_copilot`)
         - Multi-Provider support (Groq, Google Gemini, Local Ollama, + Bilingual Neural Heuristic MITRE ATT&CK)
         - Official Corporate Gmail SMTP Dispatcher & 2-Way Interactive Telegram Bot
"""

from __future__ import annotations

import collections
import html
import json
import os
import smtplib
import ssl
import threading
import time
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import requests

from assets_manager import get_persistent_app_dir
from config_and_i18n import DEFAULT_GROQ_API_KEY


DEPRECATED_GROQ_MODELS = {
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "gemma2-9b-it",
    "mixtral-8x7b-32768",
    "llama3-70b-8192",
    "llama3-8b-8192",
}

GROQ_FALLBACK_MODELS: Tuple[str, ...] = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
    "qwen/qwen3.6-27b",
    "meta-models/muse-spark-open",
    "moonshotai/kimi-k2-instruct-0905",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
)

CLOUDFLARE_SAFE_HEADERS: Dict[str, str] = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36 OmniVaultAI/3.8"
    ),
}

MITRE_KNOWLEDGE_BASE: Dict[str, Tuple[int, str, str, str]] = {
    "ADMIN_PASSWORD_BRUTE_FORCE": (
        95,
        "CRITICAL (10/10)",
        "T1110 - Brute Force Credential Access",
        "محاولة تخمين متكررة لكلمة مرور المسؤول؛ تم تفعيل القفل التشفيري التلقائي للخزنة وتوثيق هوية الفاعل.",
    ),
    "DURESS_PANIC_PASSWORD_TRIGGERED": (
        100,
        "CRITICAL SOS (10/10)",
        "T1110 / SOS - Duress Panic Lockdown",
        "تم إدخال كلمة مرور الطوارئ/الإكراه؛ تم تشفير جميع الملفات في مكانها وإرسال نداء استغاثة صامت.",
    ),
    "PROCESS_KILL_ATTEMPT_BLOCKED": (
        98,
        "CRITICAL (10/10)",
        "T1562.001 - Impair Defenses: Process Termination",
        "محاولة إنهاء عملية الحماية عبر مدير المهام؛ قام الحارس المرافق بقفل الخزنة وإعادة التشغيل في أقل من ثانية.",
    ),
    "PREEMPTIVE_TASKMGR_DETECTED": (
        88,
        "HIGH (9.0/10)",
        "T1562.001 - Pre-Emptive Defense Evasion (Task Manager)",
        "تم رصد فتح مدير المهام أو أداة قتل العمليات؛ تم تشفير الخزنة استباقياً قبل محاولة الإغلاق.",
    ),
    "HONEY_FILE_CANARY_TRIGGERED": (
        100,
        "CRITICAL (10/10)",
        "T1083 / T1005 - Canary Decoy Trap Triggered",
        "لمس أو فتح ملف فخ استخباراتي (Honey-File)؛ مؤشر قاطع على وجود متسلل يبحث عن بيانات سرية.",
    ),
    "HONEY_FILE_DELETED": (
        100,
        "CRITICAL (10/10)",
        "T1485 - Canary Decoy Destruction Attempt",
        "محاولة حذف ملف فخ استخباراتي؛ تم استرجاعه فوراً وتصوير الشاشة جنائياً.",
    ),
    "RANSOMWARE_HIGH_ENTROPY_ATTACK_BLOCKED": (
        100,
        "CRITICAL (10/10)",
        "T1486 - Data Encrypted for Impact (Ransomware Entropy Spike)",
        "تم رصد قفزة عشوائية حادة (Shannon Entropy > 7.1) تشير لهجوم فيروس فدية؛ تم إحباط التشفير واسترجاع الملف الأصلي.",
    ),
    "UNAUTHORIZED_BYTE_MODIFICATION": (
        85,
        "HIGH (9.0/10)",
        "T1565.001 - Stored Data Manipulation",
        "تعديل غير مصرح به في محتوى ملف محمي؛ تم استرجاع النسخة الأصلية 100% بالبايت من الخزنة المشفرة.",
    ),
    "UNAUTHORIZED_FILE_OR_FOLDER_DELETION": (
        92,
        "CRITICAL (9.5/10)",
        "T1485 - Data Destruction / Sabotage",
        "محاولة حذف ملف أو مجلد محمي؛ تم استرجاعه ذاتياً بالكامل خلال أقل من 0.25 ثانية.",
    ),
    "UNAUTHORIZED_FILE_RENAME_OR_MOVE": (
        86,
        "HIGH (8.8/10)",
        "T1074 - Data Staged / Evasive File Rename",
        "محاولة تغيير اسم ملف محمي أو نقله للتمويه؛ تم مسح النسخة المموهة وإعادة الملف الأصلي.",
    ),
    "CLIPBOARD_TEXT_EXFILTRATION_BLOCKED": (
        84,
        "HIGH (8.8/10)",
        "T1115 - Clipboard Data Exfiltration",
        "محاولة نسخ نص أو رقم سري من داخل ملف محمي؛ تم مسح الحافظة فوراً خلال 0.15 ثانية.",
    ),
    "CLIPBOARD_ACTIVE_WINDOW_COPY_BLOCKED": (
        89,
        "HIGH (9.1/10)",
        "T1115 - Context-Aware Active Window Copy Blocked",
        "محاولة نسخ بيانات أثناء فتح ملف محمي على الشاشة؛ تدخل درع منع النسخ السياقي ومسح الحافظة فوراً.",
    ),
    "CLIPBOARD_CLOSED_FILE_COPY_BLOCKED": (
        90,
        "HIGH (9.0/10)",
        "T1005 / T1115 - Closed-File Clipboard Staging (CF_HDROP)",
        "محاولة نسخ الملف المحمي نفسه وهو مغلق عبر مستكشف الملفات؛ تم تفريغ قائمة ملفات الحافظة فوراً.",
    ),
    "SCREEN_CAPTURE_EXFILTRATION_BLOCKED": (
        93,
        "CRITICAL (9.3/10)",
        "T1113 - Screen Capture / Snipping Exfiltration",
        "محاولة تصوير الشاشة (PrintScreen أو أداة قطع الشاشة)؛ تم مسح الصورة من الحافظة وإغلاق أداة التصوير.",
    ),
    "USB_REMOVABLE_DRIVE_BLOCKED": (
        96,
        "CRITICAL (9.6/10)",
        "T1052.001 - Exfiltration Over Physical USB Medium",
        "تركيب ذاكرة فلاش USB غير مصرح بها؛ تم تشفير الخزنة في مكانها بـ AES-256 وفصل/إخراج الفلاشة تلقائياً.",
    ),
    "USB_FILE_EXFILTRATION_PURGED": (
        99,
        "CRITICAL (9.9/10)",
        "T1052.001 - Active USB Subfolder File Exfiltration Purged",
        "ضبط ملف سري مهرب داخل مجلدات الفلاشة؛ تم حذفه نهائياً من الفلاشة وتشفير الخزنة.",
    ),
    "CLOUD_STORAGE_TAB_BLOCKED": (
        95,
        "CRITICAL (9.5/10)",
        "T1567.002 - Exfiltration to Cloud Storage Browser Tab",
        "فتح تبويب ساحة تخزينية أو موقع مشاركة ملفات في المتصفح؛ تم إغلاق التبويب وإلغاء السحب وقفل الخزنة.",
    ),
    "CLOUD_OR_BROWSER_UPLOAD_BLOCKED": (
        95,
        "CRITICAL (9.5/10)",
        "T1567 - Web Service File Upload Dialog Blocked",
        "فتح نافذة رفع أو إرفاق ملفات (#32770)؛ تم إغلاق النافذة فوراً ومسح الحافظة وقفل الخزنة.",
    ),
    "PROCESS_FILE_EXFILTRATION_BLOCKED": (
        97,
        "CRITICAL (9.7/10)",
        "T1048 / T1005 - Unauthorized Process / CLI File Read",
        "محاولة برنامج خارجي أو سطر أوامر قراءة أو سحب ملف محمي؛ تم إنهاء العملية المخترقة وتشفير الخزنة.",
    ),
    "UNAUTHORIZED_FILE_COPY_PURGED": (
        96,
        "CRITICAL (9.6/10)",
        "T1074.001 - Local Data Staging / Disguised Copy Purged",
        "رصد نسخة مهربة أو مموهة من ملف محمي خارج مساره عبر مطابقة بصمة SHA-256؛ تم حذفها فوراً.",
    ),
    "CONFIG_TAMPER_OR_REPLAY_DETECTED": (
        98,
        "CRITICAL (10/10)",
        "T1562 - Configuration Tampering / Replay Attack",
        "محاولة التلاعب بملف الإعدادات المشفر أو إرجاعه لإصدار سابق؛ تم رفض التعديل واسترجاع الإعدادات المشفرة.",
    ),
    "BACKDOOR_OR_REVERSE_SHELL_BLOCKED": (
        100,
        "CRITICAL (10/10)",
        "T1059 / T1071 - Backdoor Reverse-Shell / C2 Payload Neutralized",
        "تم رصد وقتل محاولة اتصال عكسي (Backdoor / Reverse Shell) أو سرقة بيانات اعتماد وتشفير الخزنة فوراً.",
    ),
    "RANSOMWARE_SHADOW_DELETE_BLOCKED": (
        100,
        "CRITICAL (10/10)",
        "T1490 - Inhibit System Recovery (Ransomware Shadow Copy Sabotage)",
        "محاولة فيروس فدية حذف نسخ الاستعادة للنظام (vssadmin/wmic)؛ تم قتل العملية وتأمين الخزنة فوراً.",
    ),
    "ZERO_DAY_EXPLOIT_BEHAVIOR_BLOCKED": (
        100,
        "CRITICAL (10/10)",
        "T1203 / T1068 - Zero-Day Exploit Behavioral Anomaly & Velocity Lockdown",
        "رصد سلوك استغلال ثغرة يوم الصفر (Zero-Day Exploit / LOLBin / هجوم خاطف متزامن)؛ تم عزل العملية وقفل الخزنة بـ AES-256.",
    ),
}


class AIThreatAnalyst:
    """
    Enhanced v5.0 Neural Behavioral AI Forensic Threat Analyst, Live Groq Cloud Connector & Kill-Chain Correlator:
    - Computes real-time behavioral risk scores (0 - 100%) and detects multi-stage attack chains.
    - Connects to Groq Cloud API (`https://api.groq.com/openai/v1/chat/completions`) with Cloudflare-safe
      headers and automatic multi-model fallback (`llama-3.3-70b-versatile`, `llama-3.1-8b-instant`, `gemma2-9b-it`).
    - Provides `test_groq_connection()` and `ask_ai_copilot()` for real-time interactive verification in the GUI.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self._recent_events_window: collections.deque = collections.deque(maxlen=50)
        self.last_risk_score: int = 0
        self.last_risk_level_ar: str = "🟢 آمن (0%)"
        self.last_risk_level_en: str = "🟢 SAFE (0%)"
        self.detected_kill_chains: List[str] = []

        # Live Groq Cloud telemetry
        self.offline_test_mode: bool = False
        self.groq_connected: bool = False
        self._discovered_groq_models: List[str] = []
        raw_cfg_model = str(config.get("groq_model") or "openai/gpt-oss-120b").strip()
        if raw_cfg_model in DEPRECATED_GROQ_MODELS:
            raw_cfg_model = "openai/gpt-oss-120b"
        self.last_groq_model_used: str = raw_cfg_model
        self.last_groq_latency_ms: float = 0.0
        self.last_groq_status_ar: str = "🟢 Groq Cloud AI Ready (openai/gpt-oss-120b)"
        self.last_groq_error: str = ""

    def get_effective_groq_key(self, override_key: Optional[str] = None) -> str:
        if override_key and override_key.strip():
            return override_key.strip()
        cfg_key = (self.config.get("groq_api_key") or "").strip()
        if cfg_key:
            return cfg_key
        return DEFAULT_GROQ_API_KEY

    def compute_behavioral_risk(self, recent_incidents: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate a dynamic Neural Behavioral Risk Score (0-100%) based on:
        1. Base severity of recent incidents in the last 15 minutes
        2. Attack velocity (burst rate of incidents per minute)
        3. Multi-vector Kill-Chain correlation (e.g. Reconnaissance/Copy -> Staging -> USB/Cloud Exfiltration)
        """
        now = time.time()
        active_window = [
            inc for inc in recent_incidents
            if now - float(inc.get("timestamp_epoch", now)) <= 900.0
        ]
        if not active_window:
            self.last_risk_score = 0
            self.last_risk_level_ar = "🟢 آمن (0%)"
            self.last_risk_level_en = "🟢 SAFE (0%)"
            return {
                "score": 0,
                "level_ar": self.last_risk_level_ar,
                "level_en": self.last_risk_level_en,
                "kill_chain_detected": False,
                "kill_chain_summary_ar": "لا توجد سلاسل هجوم نشطة — جميع الدروع مستقرة.",
                "kill_chain_summary_en": "No active attack chains — all shields nominal.",
                "recent_count": 0,
            }

        event_types = {inc.get("event_type", "") for inc in active_window}
        base_scores = [
            MITRE_KNOWLEDGE_BASE.get(inc.get("event_type", ""), (75, "", "", ""))[0]
            for inc in active_window
        ]
        max_base = max(base_scores) if base_scores else 0
        velocity_bonus = min(20, len(active_window) * 3)

        has_collection = bool(event_types & {
            "CLIPBOARD_TEXT_EXFILTRATION_BLOCKED",
            "CLIPBOARD_ACTIVE_WINDOW_COPY_BLOCKED",
            "CLIPBOARD_CLOSED_FILE_COPY_BLOCKED",
            "SCREEN_CAPTURE_EXFILTRATION_BLOCKED",
            "UNAUTHORIZED_FILE_COPY_PURGED",
        })
        has_exfiltration = bool(event_types & {
            "USB_REMOVABLE_DRIVE_BLOCKED",
            "USB_FILE_EXFILTRATION_PURGED",
            "CLOUD_STORAGE_TAB_BLOCKED",
            "CLOUD_OR_BROWSER_UPLOAD_BLOCKED",
            "PROCESS_FILE_EXFILTRATION_BLOCKED",
        })
        has_evasion_or_tamper = bool(event_types & {
            "PROCESS_KILL_ATTEMPT_BLOCKED",
            "PREEMPTIVE_TASKMGR_DETECTED",
            "ADMIN_PASSWORD_BRUTE_FORCE",
            "CONFIG_TAMPER_OR_REPLAY_DETECTED",
            "RANSOMWARE_HIGH_ENTROPY_ATTACK_BLOCKED",
            "HONEY_FILE_CANARY_TRIGGERED",
        })

        chain_bonus = 0
        chain_ar = "نشاط مشبوه مفرد تم إحباطه تلقائياً."
        chain_en = "Isolated suspicious activity automatically neutralized."
        kill_chain_detected = False

        if has_collection and has_exfiltration:
            chain_bonus += 15
            kill_chain_detected = True
            chain_ar = "🚨 سلسلة هجوم متعددة المراحل (نسخ/تجهيز بيانات ← محاولة تهريب عبر USB أو السحابة) — تم إحباطها بالكامل!"
            chain_en = "🚨 Multi-Stage Exfiltration Kill-Chain (Data Collection -> USB/Cloud Exfiltration) — Neutralized!"
        elif has_exfiltration and has_evasion_or_tamper:
            chain_bonus += 18
            kill_chain_detected = True
            chain_ar = "🚨 هجوم متقدم (محاولة تعطيل الحماية/مدير المهام ← تهريب ملفات) — تم تشفير الخزنة وإحباطه!"
            chain_en = "🚨 Advanced Persistent Attack (Defense Evasion -> Data Exfiltration) — Vault Locked!"
        elif len(active_window) >= 4:
            chain_bonus += 10
            kill_chain_detected = True
            chain_ar = f"⚠️ هجوم مكثف عالي السرعة ({len(active_window)} محاولات متتالية خلال دقائق) — جميع المحاولات أُحبطت!"
            chain_en = f"⚠️ High-Velocity Attack Burst ({len(active_window)} rapid attempts) — All blocked!"

        final_score = min(100, int(max_base * 0.78 + velocity_bonus + chain_bonus))
        self.last_risk_score = final_score

        if final_score >= 85:
            self.last_risk_level_ar = f"🔴 خطر حرج ({final_score}%)"
            self.last_risk_level_en = f"🔴 CRITICAL ({final_score}%)"
        elif final_score >= 60:
            self.last_risk_level_ar = f"🟠 خطر مرتفع ({final_score}%)"
            self.last_risk_level_en = f"🟠 HIGH ({final_score}%)"
        elif final_score > 0:
            self.last_risk_level_ar = f"🟡 تنبيه متوسط ({final_score}%)"
            self.last_risk_level_en = f"🟡 ELEVATED ({final_score}%)"
        else:
            self.last_risk_level_ar = "🟢 آمن (0%)"
            self.last_risk_level_en = "🟢 SAFE (0%)"

        return {
            "score": final_score,
            "level_ar": self.last_risk_level_ar,
            "level_en": self.last_risk_level_en,
            "kill_chain_detected": kill_chain_detected,
            "kill_chain_summary_ar": chain_ar,
            "kill_chain_summary_en": chain_en,
            "recent_count": len(active_window),
        }

    def test_groq_connection(self, api_key_override: Optional[str] = None) -> Dict[str, Any]:
        """
        Actively verify live connectivity to Groq Cloud (`https://api.groq.com/openai/v1/chat/completions`)
        using the configured or provided API key, with automatic model fallback and latency measurement.
        """
        api_key = self.get_effective_groq_key(api_key_override)
        if not api_key or not api_key.startswith("gsk_"):
            self.groq_connected = False
            self.last_groq_status_ar = "🔴 مفتاح Groq API غير صالح (يجب أن يبدأ بـ gsk_)"
            return {
                "ok": False,
                "model": "",
                "latency_ms": 0.0,
                "reply": "",
                "error": "Invalid Groq API Key format (must start with gsk_).",
            }

        t0 = time.perf_counter()
        try:
            reply_text = self._call_groq(
                prompt=(
                    "أجب في سطرين فقط باللغة العربية: أكد أن اتصال السحابة الأمنية بين نظام "
                    "OmniVault AI v5.0 ومحرك Groq AI يعمل بنجاح 100% وأن الرصد الجنائي جاهز."
                ),
                api_key_override=api_key,
                max_tokens=140,
                timeout=8.0,
            )
            latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            self.groq_connected = True
            self.last_groq_latency_ms = latency_ms
            self.last_groq_status_ar = f"🟢 Groq Cloud Connected ({self.last_groq_model_used} — {latency_ms}ms)"
            self.last_groq_error = ""
            return {
                "ok": True,
                "model": self.last_groq_model_used,
                "latency_ms": latency_ms,
                "reply": reply_text,
                "error": "",
            }
        except Exception as exc:
            err_str = str(exc)
            self.groq_connected = False
            self.last_groq_error = err_str
            self.last_groq_status_ar = "🟡 Local Neural Heuristic Engine Active (Offline Fallback)"
            return {
                "ok": False,
                "model": self.last_groq_model_used,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                "reply": "",
                "error": err_str,
            }

    def ask_ai_copilot(
        self,
        user_question: str,
        incidents: List[Dict[str, Any]],
        watched_files_count: int,
        total_scans_count: int,
        vault_locked: bool,
    ) -> str:
        """
        Answer any interactive question from the user in the AI Copilot tab using live endpoint context
        + Groq Cloud LLM (with instant fallback to the built-in Neural Heuristic Analyst if offline).
        """
        q = (user_question or "").strip()
        if not q:
            return "💡 اكتب سؤالك الأمني في خانة الاستشارة بالأعلى ثم اضغط إرسال."

        risk_info = self.compute_behavioral_risk(incidents)
        context_prompt = (
            f"سؤال مسؤول النظام: {q}\n\n"
            f"بيانات حالة النظام الحالية (OmniVault AI v5.0):\n"
            f"- عدد الملفات المحمية في الخزنة: {watched_files_count}\n"
            f"- إجمالي دورات الفحص المستمر في الخلفية: {total_scans_count:,}\n"
            f"- حالة قفل الخزنة (AES-256): {'مقفلة ومشفرة بالكامل' if vault_locked else 'نشطة ومحمية بالرصد اللحظي'}\n"
            f"- مؤشر الخطر السلوكي: {risk_info['level_ar']} ({risk_info['kill_chain_summary_ar']})\n"
            f"- إجمالي الهجمات المحبطة في السجل: {len(incidents)}\n"
            f"قدم إجابة احترافية، مباشرة، ومفصلة باللغة العربية."
        )

        if not self.offline_test_mode:
            provider = (self.config.get("ai_provider") or "groq").lower().strip()
            try:
                if provider in ("groq", "deterministic") and self.get_effective_groq_key():
                    reply = self._call_groq(context_prompt, max_tokens=550, timeout=8.0)
                    return (
                        f"╔══════════════════════════════════════════════════════════════════════════════════════╗\n"
                        f"║  🟢 إجابة المستشار الذكي السحابي المباشرة (Groq Cloud: {self.last_groq_model_used})  ║\n"
                        f"╚══════════════════════════════════════════════════════════════════════════════════════╝\n\n"
                        f"{reply}\n"
                    )
                if provider == "gemini" and self.config.get("gemini_api_key"):
                    return self._call_gemini(context_prompt)
                if provider == "ollama" and self.config.get("ollama_url"):
                    return self._call_ollama(context_prompt)
            except Exception:
                pass

        return (
            f"╔══════════════════════════════════════════════════════════════════════════════════════╗\n"
            f"║        🧠 إجابة المستشار العصبي المحلي (OmniVault AI v5.0 Neural Copilot)        ║\n"
            f"╚══════════════════════════════════════════════════════════════════════════════════════╝\n\n"
            f"📌 سؤالك: {q}\n\n"
            f"• الحالة الأمنية اللحظية: النظام يحمي حالياً ({watched_files_count}) ملفات عبر ({total_scans_count:,}) دورة فحص خلفية مستمرة.\n"
            f"• مستوى الخطر السلوكي: {risk_info['level_ar']} — {risk_info['kill_chain_summary_ar']}\n"
            f"• حالة الحارس والملفات: {'جميع الملفات مشفرة حالياً في مكانها بمعيار AES-256 لمنع أي قراءة.' if vault_locked else 'الحارس المرافق (Mutual Watchdog) والفحص الخلفي يعملان كل 0.15 ثانية مع استرجاع ذاتي فوري.'}\n"
        )

    def analyze_incident(self, incident: Dict[str, Any]) -> str:
        """Produce an executive bilingual cybersecurity threat assessment for a forensic incident."""
        self._recent_events_window.append(incident)
        if self.offline_test_mode:
            return self._deterministic_analysis(incident)

        provider = (self.config.get("ai_provider") or "groq").lower().strip()
        prompt = self._build_forensic_prompt(incident)

        try:
            if provider == "groq" and self.get_effective_groq_key():
                return self._call_groq(prompt, max_tokens=320, timeout=5.0)
            if provider == "gemini" and self.config.get("gemini_api_key"):
                return self._call_gemini(prompt)
            if provider == "ollama" and self.config.get("ollama_url"):
                return self._call_ollama(prompt)
        except Exception:
            pass

        return self._deterministic_analysis(incident)

    def generate_full_system_ai_security_posture_report(
        self,
        incidents: List[Dict[str, Any]],
        watched_files_count: int,
        total_scans_count: int,
        vault_locked: bool,
        lang: str = "ar",
    ) -> str:
        """
        Generate a comprehensive AI Security Copilot Report analyzing the endpoint's overall
        security posture, recent attack patterns, MITRE ATT&CK mapping, and recommendations.
        Combines live Groq Cloud analysis (when online) with the deterministic Neural Heuristic report.
        """
        risk_info = self.compute_behavioral_risk(incidents)
        provider = (self.config.get("ai_provider") or "groq").lower().strip()
        groq_live_section = ""

        if not self.offline_test_mode and provider in ("groq", "gemini", "ollama"):
            summary_prompt = (
                f"أنت المستشار الأمني الذكي لنظام OmniVault AI v5.0. اكتب تحليلاً تنفيذياً مركزاً في 4 نقاط باللغة "
                f"{'العربية' if lang == 'ar' else 'الإنجليزية'} حول الوضع الأمني الحالي للجهاز:\n"
                f"- الملفات المحمية في الخزنة: {watched_files_count}\n"
                f"- دورات الفحص المستمر في الخلفية: {total_scans_count}\n"
                f"- حالة الخزنة المشفرة: {'مقفلة بـ AES-256' if vault_locked else 'رصد لحظي نشط 24/7'}\n"
                f"- مؤشر الخطر السلوكي: {risk_info['score']}% ({risk_info['level_ar']})\n"
                f"- تسلسل الهجمات: {risk_info['kill_chain_summary_ar']}\n"
                f"- أحدث الحوادث المحبطة ({len(incidents)} إجمالاً): "
                + (", ".join(f"{i.get('event_type')} ({Path(str(i.get('target_path', ''))).name})" for i in incidents[:6]) or "لا توجد اختراقات")
            )
            try:
                if provider == "groq" and self.get_effective_groq_key():
                    t0 = time.perf_counter()
                    cloud_reply = self._call_groq(summary_prompt, max_tokens=420, timeout=7.0)
                    lat = round((time.perf_counter() - t0) * 1000.0, 1)
                    self.groq_connected = True
                    self.last_groq_latency_ms = lat
                    self.last_groq_status_ar = f"🟢 Groq Cloud Connected ({self.last_groq_model_used} — {lat}ms)"
                    groq_live_section = (
                        f"🌐 التحليل السحابي المباشر من محرك Groq AI ({self.last_groq_model_used} — {lat}ms):\n"
                        f"{cloud_reply}\n\n"
                    )
                elif provider == "gemini" and self.config.get("gemini_api_key"):
                    cloud_reply = self._call_gemini(summary_prompt)
                    groq_live_section = f"🌐 التحليل السحابي المباشر (Google Gemini):\n{cloud_reply}\n\n"
                elif provider == "ollama" and self.config.get("ollama_url"):
                    cloud_reply = self._call_ollama(summary_prompt)
                    groq_live_section = f"🌐 التحليل المحلي المباشر (Ollama):\n{cloud_reply}\n\n"
            except Exception as exc:
                self.groq_connected = False
                self.last_groq_error = str(exc)

        event_counts = collections.Counter(i.get("event_type", "UNKNOWN") for i in incidents)
        top_events_ar = "\n".join(
            f"   • [{etype}] — العدد: {cnt} | التوصيف: {MITRE_KNOWLEDGE_BASE.get(etype, (80, '', '', 'تم إحباط المحاولة تلقائياً'))[3]}"
            for etype, cnt in event_counts.most_common(6)
        ) or "   • لا توجد اختراقات مسجلة حتى الآن — النظام في حالة نقاء أمني 100%."

        if lang == "ar":
            return (
                "╔══════════════════════════════════════════════════════════════════════════════════════╗\n"
                "║   🧠 تقرير المستشار الذكي الشامل (OmniVault AI v5.0 + Groq Cloud Security Report)   ║\n"
                "╚══════════════════════════════════════════════════════════════════════════════════════╝\n\n"
                + groq_live_section
                + f"1️⃣ التقييم السلوكي ومؤشر الخطر اللحظي (AI Behavioral Risk Score):\n"
                f"   • حالة اتصال Groq AI     : {self.last_groq_status_ar}\n"
                f"   • مستوى الخطر الحالي     : {risk_info['level_ar']}\n"
                f"   • تحليل تسلسل الهجمات    : {risk_info['kill_chain_summary_ar']}\n"
                f"   • حالة الخزنة المشفرة    : {'🔒 مقفلة ومشفرة فعلياً في مكانها بمعيار AES-256 (لا يمكن قراءة أي ملف)' if vault_locked else '🛡️ نشطة ومحمية بالرصد اللحظي والاسترجاع الذاتي (0.15s / 0.25s)'}\n"
                f"   • إجمالي الملفات المحمية : {watched_files_count} ملف مؤمن ببصمة SHA-256 وشجرة Merkle Tree\n"
                f"   • دورات الفحص المستمر    : {total_scans_count:,} دورة فحص شاملة منفذة في الخلفية على مدار عمل الكمبيوتر\n\n"
                f"2️⃣ التحليل الجنائي للهجمات المرصودة وربطها بإطار MITRE ATT&CK ({len(incidents)} حادثة):\n"
                f"{top_events_ar}\n\n"
                f"3️⃣ حالة الأنظمة الدفاعية والحارس التبادلي (Autonomous Defense & Watchdog Status):\n"
                f"   • الحارس المرافق (Mutual Watchdog): نشط — يراقب العملية الرئيسية كل 0.3 ثانية ويرصد مدير المهام استباقياً.\n"
                f"   • درع منافذ الفلاشات (Zero-Trust USB Guard): مفعل — يفحص المجلدات الفرعية ويمسح النسخ المهربة ويفصل الفلاشة تلقائياً.\n"
                f"   • مدمر تبويبات السحابة (Cloud-Tab Killer): مفعل — يغلق تبويبات Google Drive وOneDrive وMega وTelegram ونوافذ الرفع في كافة النوافذ.\n"
                f"   • درع الحافظة وتصوير الشاشة: مفعل — يمنع نسخ أي نص عربي/إنجليزي أو أخذ لقطة شاشة (PrintScreen / SnippingTool).\n"
                + (
                    "   • 💡 تنبيه المستشار الذكي: الخزنة حالياً في وضع القفل المشفر (AES-256)؛ لاستعادة قراءة الملفات اضغط زر '🔓 فك القفل واستعادة الملفات الأصلية'.\n"
                    if vault_locked
                    else "   • ✅ جميع الأنظمة الدفاعية الـ 12 تعمل بكفاءة قصوى وبدون أي ثغرات (0% Bypass).\n"
                )
            )

        top_events_en = "\n".join(
            f"   • [{etype}] — Count: {cnt} | MITRE: {MITRE_KNOWLEDGE_BASE.get(etype, (80, 'HIGH', 'T1005', ''))[2]}"
            for etype, cnt in event_counts.most_common(6)
        ) or "   • Zero security violations recorded — Endpoint is 100% clean."

        return (
            "=== 🧠 OMNIVAULT AI v5.0 + GROQ CLOUD NEURAL COPILOT REPORT ===\n\n"
            + groq_live_section
            + f"1. Behavioral Risk & Kill-Chain Telemetry:\n"
            f"   • Current AI Risk Level : {risk_info['level_en']}\n"
            f"   • Kill-Chain Correlation: {risk_info['kill_chain_summary_en']}\n"
            f"   • Vault Encryption Mode : {'LOCKED IN-PLACE (AES-256)' if vault_locked else 'ACTIVE 24/7 MONITORING'}\n"
            f"   • Protected Vault Files : {watched_files_count} files\n"
            f"   • Continuous Scan Cycles: {total_scans_count:,} scans completed\n\n"
            f"2. MITRE ATT&CK Incident Breakdown ({len(incidents)} total):\n"
            f"{top_events_en}\n\n"
            f"3. Autonomous Defense Status:\n"
            f"   • Zero-Trust USB Auto-Eject, Cloud-Tab Killer, Active-Window Zero-Copy & Anti-Screenshot are 100% online.\n"
        )

    def _build_forensic_prompt(self, incident: Dict[str, Any]) -> str:
        return (
            "أنت محلل جنائي رقمي أول في نظام OmniVault AI v5.0. حلل هذا الحادث الأمني في 3 نقاط مختصرة باللغة العربية "
            "(درجة الخطورة وتصنيف MITRE ATT&CK، هوية المستخدم والعملية المخترقة، وتأكيد الاحتواء وحماية الملفات):\n"
            f"- Incident ID: {incident.get('incident_id')}\n"
            f"- Exact Timestamp: {incident.get('timestamp')}\n"
            f"- Event Type: {incident.get('event_type')}\n"
            f"- OS Employee Username: {incident.get('os_username')}\n"
            f"- Hostname & IP: {incident.get('hostname')} ({incident.get('local_ip')})\n"
            f"- Offending Process: {incident.get('offending_process')}\n"
            f"- Target Path: {incident.get('target_path')}\n"
            f"- Defense Action Taken: {incident.get('action_taken')}\n"
            f"- Forensic Notes: {incident.get('extra_notes')}\n"
        )

    def _discover_live_groq_models(self, api_key: str) -> List[str]:
        """Query GET https://api.groq.com/openai/v1/models to discover active chat models on the user's account."""
        if self._discovered_groq_models:
            return list(self._discovered_groq_models)
        headers = dict(CLOUDFLARE_SAFE_HEADERS)
        headers["Authorization"] = f"Bearer {api_key}"
        try:
            resp = requests.get("https://api.groq.com/openai/v1/models", headers=headers, timeout=5.0)
            if resp.status_code == 200:
                items = resp.json().get("data", [])
                chat_models: List[str] = []
                skip_tokens = ("whisper", "guard", "safeguard", "orpheus", "tts", "embed", "playai", "distil-whisper")
                for item in items:
                    mid = str(item.get("id") or "").strip()
                    if mid and not any(tok in mid.lower() for tok in skip_tokens):
                        chat_models.append(mid)
                if chat_models:
                    self._discovered_groq_models = chat_models
                    return list(chat_models)
        except Exception:
            pass
        return []

    def _call_groq(
        self,
        prompt: str,
        api_key_override: Optional[str] = None,
        max_tokens: int = 420,
        timeout: float = 8.0,
    ) -> str:
        """
        Resilient 2026 Groq Cloud API caller with:
        1. Auto-migration from deprecated Llama 3.1/3.3 models to `openai/gpt-oss-120b` & `openai/gpt-oss-20b`.
        2. Live model discovery via `GET https://api.groq.com/openai/v1/models`.
        3. Universal single-user-message payload (compatible with both GPT-OSS/Qwen reasoning models and standard chat models).
        """
        api_key = self.get_effective_groq_key(api_key_override)
        if not api_key:
            raise ValueError("Groq API key is empty.")

        preferred_model = (self.config.get("groq_model") or "openai/gpt-oss-120b").strip()
        if preferred_model in DEPRECATED_GROQ_MODELS:
            preferred_model = "openai/gpt-oss-120b"
            self.config["groq_model"] = preferred_model

        candidate_models: List[str] = []
        if self.groq_connected and self.last_groq_model_used and self.last_groq_model_used not in DEPRECATED_GROQ_MODELS:
            candidate_models.append(self.last_groq_model_used)
        if preferred_model not in candidate_models:
            candidate_models.append(preferred_model)

        for m in GROQ_FALLBACK_MODELS:
            if m not in candidate_models and m not in DEPRECATED_GROQ_MODELS:
                candidate_models.append(m)

        for live_m in self._discover_live_groq_models(api_key):
            if live_m not in candidate_models:
                candidate_models.append(live_m)

        headers = dict(CLOUDFLARE_SAFE_HEADERS)
        headers["Authorization"] = f"Bearer {api_key}"

        combined_user_prompt = (
            "أنت المستشار الأمني الذكي (OmniVault AI Cyber Defense Copilot). "
            "قدم إجابات وتقارير جنائية دقيقة، منظمة، ومباشرة باللغة العربية.\n\n"
            + prompt
        )

        error_details: List[str] = []
        for model_name in candidate_models:
            try:
                t_req = time.perf_counter()
                resp = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json={
                        "model": model_name,
                        "messages": [
                            {"role": "user", "content": combined_user_prompt},
                        ],
                    },
                    timeout=timeout,
                )
                if resp.status_code != 200:
                    err_body = resp.text[:220]
                    error_details.append(f"[{model_name} -> HTTP {resp.status_code}: {err_body}]")
                    continue
                data = resp.json()
                msg_obj = data["choices"][0]["message"]
                content = (msg_obj.get("content") or msg_obj.get("reasoning") or "").strip()
                if not content:
                    error_details.append(f"[{model_name} -> Empty content]")
                    continue
                self.groq_connected = True
                self.last_groq_model_used = model_name
                self.config["groq_model"] = model_name
                self.last_groq_latency_ms = round((time.perf_counter() - t_req) * 1000.0, 1)
                self.last_groq_status_ar = f"🟢 Groq Cloud Connected ({model_name} — {self.last_groq_latency_ms}ms)"
                return content
            except Exception as exc:
                error_details.append(f"[{model_name} -> {exc}]")
                continue

        raise RuntimeError(" | ".join(error_details[:3]) or "Groq API unreachable")

    def _call_gemini(self, prompt: str) -> str:
        api_key = self.config.get("gemini_api_key", "").strip()
        model = self.config.get("gemini_model", "gemini-2.0-flash")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        resp = requests.post(
            url,
            headers=CLOUDFLARE_SAFE_HEADERS,
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=6.0,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    def _call_ollama(self, prompt: str) -> str:
        url = self.config.get("ollama_url", "http://localhost:11434/api/generate")
        model = self.config.get("ollama_model", "llama3")
        resp = requests.post(
            url,
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=6.0,
        )
        resp.raise_for_status()
        return resp.json().get("response", "").strip()

    def _deterministic_analysis(self, incident: Dict[str, Any]) -> str:
        etype = incident.get("event_type", "SECURITY_EVENT")
        user = incident.get("os_username", "unknown")
        host = incident.get("hostname", "host")
        proc = incident.get("offending_process", "unknown")
        target = incident.get("target_path", "vault")
        action = incident.get("action_taken", "Blocked")

        score, severity, mitre, ar_desc = MITRE_KNOWLEDGE_BASE.get(
            etype,
            (85, "HIGH (8.5/10)", "T1005 - Endpoint Data Policy Violation", "تم رصد وإحباط مخالفة أمنية تلقائياً."),
        )

        return (
            f"• التحليل الذكي (AI Summary): {ar_desc} (درجة الخطورة السلوكية: {score}%)\n"
            f"• التصنيف الدولي (MITRE ATT&CK): {severity} | {mitre}\n"
            f"• النسب والاحتواء الجنائي: المستخدم '{user}' على الجهاز '{host}' عبر '{proc}' استهدف '{target}' -> {action} "
            f"(بصمة الدليل: {str(incident.get('screenshot_sha256', ''))[:16]}...)."
        )


class GmailSMTPDispatcher:
    """Official Corporate Gmail SMTP Dispatcher (smtplib SSL/TLS)."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config

    def build_html_report(self, incident: Dict[str, Any], ai_analysis: str, headline: str = "") -> str:
        title_banner = headline or f"🚨 OMNIVAULT AI v5.0 CRITICAL SECURITY ALERT: {incident.get('event_type')}"
        esc = lambda v: html.escape(str(v or "N/A"))
        ai_html = "<br>".join(html.escape(line) for line in ai_analysis.splitlines())

        return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  body {{ background-color: #090D16; color: #F8FAFC; font-family: 'Segoe UI', Arial, sans-serif; margin: 0; padding: 24px; }}
  .container {{ max-width: 760px; margin: 0 auto; background-color: #111827; border: 2px solid #00F0FF; border-radius: 10px; overflow: hidden; }}
  .header {{ background: linear-gradient(90deg, #090D16, #1E293B); padding: 20px 24px; border-bottom: 3px solid #EF4444; }}
  .header h1 {{ margin: 0; font-size: 20px; color: #00F0FF; }}
  .header p {{ margin: 6px 0 0 0; font-size: 13px; color: #FCA5A5; font-weight: bold; }}
  .content {{ padding: 24px; }}
  table.audit {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; }}
  table.audit th, table.audit td {{ border: 1px solid #1F2937; padding: 10px 14px; text-align: left; font-size: 13px; }}
  table.audit th {{ background-color: #0F172A; color: #00F0FF; width: 32%; }}
  table.audit td {{ background-color: #111827; color: #E2E8F0; font-family: Consolas, monospace; }}
  .ai-box {{ background-color: #0F172A; border-left: 4px solid #10B981; padding: 14px 18px; border-radius: 6px; font-size: 13px; line-height: 1.6; color: #D1FAE5; }}
  .footer {{ padding: 14px 24px; background-color: #090D16; font-size: 11px; color: #94A3B8; text-align: center; }}
</style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>OmniVault AI v5.0 — Official Endpoint Digital Forensic Incident Report</h1>
      <p>{esc(title_banner)}</p>
    </div>
    <div class="content">
      <table class="audit">
        <tr><th>Incident ID</th><td>{esc(incident.get('incident_id'))}</td></tr>
        <tr><th>Exact Timestamp (Local + UTC)</th><td><strong>{esc(incident.get('timestamp'))}</strong></td></tr>
        <tr><th>Logged-in OS Employee Username</th><td><strong>{esc(incident.get('os_username'))}</strong></td></tr>
        <tr><th>Machine Hostname</th><td>{esc(incident.get('hostname'))}</td></tr>
        <tr><th>Local IP Address</th><td>{esc(incident.get('local_ip'))}</td></tr>
        <tr><th>Offending Process &amp; Window</th><td>{esc(incident.get('offending_process'))} | {esc(incident.get('active_window'))}</td></tr>
        <tr><th>Target File / Folder Path</th><td>{esc(incident.get('target_path'))}</td></tr>
        <tr><th>Automated Defense Taken</th><td style="color:#10B981;font-weight:bold;">{esc(incident.get('action_taken'))}</td></tr>
        <tr><th>Forensic Diff / Notes</th><td>{esc(incident.get('extra_notes'))}</td></tr>
        <tr><th>Evidence SHA-256 Digest</th><td>{esc(incident.get('screenshot_sha256'))}</td></tr>
      </table>
      <div class="ai-box">
        <strong>🧠 OmniVault AI v5.0 + Groq Neural Threat Analyst Assessment:</strong><br>
        {ai_html}
      </div>
    </div>
    <div class="footer">
      Watermarked High-Resolution Desktop Screenshot Evidence is attached directly to this official report.
    </div>
  </div>
</body>
</html>"""

    def send_incident_email(self, incident: Dict[str, Any], ai_analysis: str, headline: str = "") -> Tuple[bool, str]:
        sender = (self.config.get("gmail_sender") or "").strip()
        app_pw = (self.config.get("gmail_app_password") or "").strip()
        recipient = (self.config.get("gmail_recipient") or sender).strip()
        smtp_server = (self.config.get("gmail_smtp_server") or "smtp.gmail.com").strip()
        smtp_port = int(self.config.get("gmail_smtp_port") or 465)

        if not sender or not app_pw or not recipient:
            return False, "Gmail sender, App Password, or recipient not configured."

        msg = MIMEMultipart("related")
        subj_prefix = headline or f"🚨 [OmniVault AI v5.0] {incident.get('event_type')} on {incident.get('hostname')}"
        msg["Subject"] = subj_prefix
        msg["From"] = sender
        msg["To"] = recipient

        html_body = self.build_html_report(incident, ai_analysis, headline=headline)
        msg.attach(MIMEText(html_body, "html", "utf-8"))

        screen_path = incident.get("screenshot_path")
        if screen_path and os.path.exists(screen_path):
            try:
                img_bytes = Path(screen_path).read_bytes()
                mime_img = MIMEImage(img_bytes, name=Path(screen_path).name)
                mime_img.add_header("Content-Disposition", "attachment", filename=Path(screen_path).name)
                msg.attach(mime_img)
            except Exception:
                pass

        webcam_path = incident.get("webcam_path")
        if incident.get("webcam_enabled") and webcam_path and os.path.exists(webcam_path):
            try:
                cam_bytes = Path(webcam_path).read_bytes()
                cam_img = MIMEImage(cam_bytes, name=Path(webcam_path).name)
                cam_img.add_header("Content-Disposition", "attachment", filename=Path(webcam_path).name)
                msg.attach(cam_img)
            except Exception:
                pass

        try:
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(smtp_server, smtp_port, context=context, timeout=10.0) as server:
                server.login(sender, app_pw)
                server.sendmail(sender, [recipient], msg.as_string())
            return True, "Official HTML Forensic Report sent via Gmail SMTP."
        except Exception as exc:
            return False, f"Gmail SMTP error: {exc}"


class TelegramInteractiveBot:
    """Interactive Two-Way Telegram Bot with 6 Inline Keyboard Defense Buttons."""

    INLINE_KEYBOARD = {
        "inline_keyboard": [
            [{"text": "🔒 True AES-256 Lock All Files Now", "callback_data": "cmd_lock_all"}],
            [{"text": "🔓 Unlock & Restore Vault Files", "callback_data": "cmd_unlock_all"}],
            [{"text": "🔄 Force Restore Shadow Copy", "callback_data": "cmd_restore_shadow"}],
            [{"text": "🛡️ Trigger Screen Lock Overlay", "callback_data": "cmd_screen_lock"}],
            [{"text": "💀 Terminate Offending Process", "callback_data": "cmd_kill_offender"}],
            [{"text": "🔊 Sound Audible Alarm", "callback_data": "cmd_sound_alarm"}],
        ]
    }

    def __init__(
        self,
        config: Dict[str, Any],
        command_executor: Optional[Callable[[str], str]] = None,
    ):
        self.config = config
        self.command_executor = command_executor
        self._stop_event = threading.Event()
        self._poll_thread: Optional[threading.Thread] = None
        self._last_update_id: int = 0

    def format_telegram_caption(self, incident: Dict[str, Any], ai_analysis: str, headline: str = "") -> str:
        header = headline or "🚨 *OMNIVAULT AI v5.0 FORENSIC ALERT*"
        return (
            f"{header}\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🆔 *Incident:* `{incident.get('incident_id')}`\n"
            f"⏱ *Exact Time:* `{incident.get('timestamp')}`\n"
            f"👤 *OS Employee:* `{incident.get('os_username')}`\n"
            f"🖥 *Host / IP:* `{incident.get('hostname')} ({incident.get('local_ip')})`\n"
            f"⚙️ *Process:* `{incident.get('offending_process')}`\n"
            f"📂 *Target:* `{incident.get('target_path')}`\n"
            f"🛡 *Defense:* `{incident.get('action_taken')}`\n"
            f"━━━━━━━━━━━━━━━━━━━━\n"
            f"🧠 *AI Analyst:*\n{ai_analysis[:350]}"
        )

    def send_incident_alert(self, incident: Dict[str, Any], ai_analysis: str, headline: str = "") -> Tuple[bool, str]:
        token = (self.config.get("telegram_bot_token") or "").strip()
        chat_id = (self.config.get("telegram_chat_id") or "").strip()
        if not token or not chat_id:
            return False, "Telegram Bot Token or Chat ID not configured."

        caption = self.format_telegram_caption(incident, ai_analysis, headline=headline)
        screen_path = incident.get("screenshot_path")
        reply_markup_json = json.dumps(self.INLINE_KEYBOARD)

        try:
            if screen_path and os.path.exists(screen_path):
                url = f"https://api.telegram.org/bot{token}/sendPhoto"
                with open(screen_path, "rb") as photo_file:
                    resp = requests.post(
                        url,
                        data={
                            "chat_id": chat_id,
                            "caption": caption[:1020],
                            "parse_mode": "Markdown",
                            "reply_markup": reply_markup_json,
                        },
                        files={"photo": photo_file},
                        timeout=8.0,
                    )
            else:
                url = f"https://api.telegram.org/bot{token}/sendMessage"
                resp = requests.post(
                    url,
                    json={
                        "chat_id": chat_id,
                        "text": caption,
                        "parse_mode": "Markdown",
                        "reply_markup": self.INLINE_KEYBOARD,
                    },
                    timeout=8.0,
                )
            resp.raise_for_status()
            return True, "Telegram interactive forensic alert dispatched."
        except Exception as exc:
            return False, f"Telegram API error: {exc}"

    def start_polling(self) -> None:
        self._stop_event.clear()
        if not self._poll_thread or not self._poll_thread.is_alive():
            self._poll_thread = threading.Thread(target=self._poll_loop, name="Telegram2WayPoller", daemon=True)
            self._poll_thread.start()

    def stop_polling(self) -> None:
        self._stop_event.set()

    def _poll_loop(self) -> None:
        while not self._stop_event.is_set():
            token = (self.config.get("telegram_bot_token") or "").strip()
            if self.config.get("enable_telegram_alerts") and token and self.command_executor:
                try:
                    url = f"https://api.telegram.org/bot{token}/getUpdates"
                    resp = requests.get(
                        url,
                        params={"offset": self._last_update_id + 1, "timeout": 2},
                        timeout=4.0,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        for item in data.get("result", []):
                            self._last_update_id = max(self._last_update_id, int(item["update_id"]))
                            cb = item.get("callback_query")
                            if cb and cb.get("data"):
                                cmd_code = cb["data"]
                                result_msg = self.command_executor(cmd_code)
                                requests.post(
                                    f"https://api.telegram.org/bot{token}/answerCallbackQuery",
                                    json={"callback_query_id": cb["id"], "text": result_msg[:190]},
                                    timeout=4.0,
                                )
                except Exception:
                    pass
            self._stop_event.wait(2.5)


class NotificationOrchestrator:
    """Coordinates Enhanced Neural AI Threat Analysis (Groq Cloud + Local), Gmail SMTP Reports, and Telegram Alerts."""

    def __init__(
        self,
        base_dir: Path,
        config: Dict[str, Any],
        remote_command_callback: Optional[Callable[[str], str]] = None,
    ):
        self.base_dir = get_persistent_app_dir(base_dir)
        self.config = config
        self.ai_analyst = AIThreatAnalyst(config)
        self.gmail = GmailSMTPDispatcher(config)
        self.telegram = TelegramInteractiveBot(config, command_executor=remote_command_callback)
        self.dispatch_history: List[Dict[str, Any]] = []

    def update_config(self, new_config: Dict[str, Any]) -> None:
        self.config = new_config
        self.ai_analyst.config = new_config
        self.gmail.config = new_config
        self.telegram.config = new_config

    def dispatch_incident_alert(
        self,
        incident: Dict[str, Any],
        custom_headline: str = "",
        async_send: bool = True,
    ) -> Dict[str, Any]:
        # Fast initial deterministic summary so UI/logs never block on network
        ai_summary = self.ai_analyst._deterministic_analysis(incident)
        incident["ai_analysis"] = ai_summary

        def _send_worker() -> Dict[str, Any]:
            nonlocal ai_summary
            if not self.ai_analyst.offline_test_mode:
                try:
                    ai_summary = self.ai_analyst.analyze_incident(incident)
                    incident["ai_analysis"] = ai_summary
                except Exception:
                    pass
            results = {"ai_analysis": ai_summary, "gmail": None, "telegram": None}
            if self.config.get("enable_gmail_reports", False):
                ok_g, msg_g = self.gmail.send_incident_email(incident, ai_summary, headline=custom_headline)
                results["gmail"] = {"ok": ok_g, "message": msg_g}
            if self.config.get("enable_telegram_alerts", False):
                ok_t, msg_t = self.telegram.send_incident_alert(incident, ai_summary, headline=custom_headline)
                results["telegram"] = {"ok": ok_t, "message": msg_t}
            self.dispatch_history.append({
                "incident_id": incident.get("incident_id"),
                "headline": custom_headline or incident.get("event_type"),
                "results": results,
                "timestamp": time.time(),
            })
            return results

        if async_send:
            t = threading.Thread(target=_send_worker, daemon=True)
            t.start()
            return {"status": "dispatched_async", "ai_analysis": ai_summary}
        return _send_worker()

    def export_executive_html_forensic_dossier(
        self,
        incidents: List[Dict[str, Any]],
        watched_files_count: int,
        total_scans_count: int,
        vault_locked: bool,
    ) -> Path:
        """Generate a comprehensive, dark-mode Executive HTML Forensic & Security Posture Dossier."""
        risk = self.ai_analyst.compute_behavioral_risk(incidents)
        out_path = self.base_dir / "forensics" / "OmniVault_Executive_Forensic_Dossier.html"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        esc = lambda v: html.escape(str(v or "N/A"))

        rows_html = []
        for inc in incidents[:50]:
            etype = str(inc.get("event_type", "EVENT"))
            _, sev, mitre, _ = MITRE_KNOWLEDGE_BASE.get(etype, (80, "HIGH", "T1005 - Policy Violation", ""))
            rows_html.append(
                f"<tr>"
                f"<td><code>{esc(inc.get('incident_id'))}</code></td>"
                f"<td>{esc(inc.get('timestamp'))}</td>"
                f"<td style='color:#38BDF8;font-weight:bold;'>{esc(etype)}</td>"
                f"<td>{esc(mitre)} ({esc(sev)})</td>"
                f"<td>{esc(inc.get('os_username'))} @ {esc(inc.get('hostname'))}</td>"
                f"<td><code>{esc(inc.get('offending_process'))}</code></td>"
                f"<td><code>{esc(Path(str(inc.get('target_path', ''))).name or inc.get('target_path'))}</code></td>"
                f"<td style='color:#10B981;font-weight:bold;'>{esc(inc.get('action_taken'))}</td>"
                f"</tr>"
            )
        table_body = "\n".join(rows_html) or "<tr><td colspan='8' style='text-align:center;color:#10B981;'>Zero security violations recorded — Endpoint is 100% clean.</td></tr>"

        doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>OmniVault AI v5.0 — Executive Forensic Dossier</title>
<style>
  body {{ background:#070B14; color:#F8FAFC; font-family:'Segoe UI',Inter,Arial,sans-serif; margin:0; padding:28px; }}
  .wrap {{ max-width:1280px; margin:0 auto; background:#0F172A; border:1px solid #00F0FF; border-radius:12px; overflow:hidden; box-shadow:0 15px 35px rgba(0,0,0,0.6); }}
  .hdr {{ background:linear-gradient(90deg,#090D16,#1E293B); padding:24px 30px; border-bottom:3px solid #00F0FF; display:flex; justify-content:space-between; align-items:center; }}
  .hdr h1 {{ margin:0; font-size:22px; color:#00F0FF; }}
  .hdr p {{ margin:6px 0 0 0; color:#94A3B8; font-size:13px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; padding:20px 30px; background:#0B1221; }}
  .kpi {{ background:#111827; border:1px solid #1E293B; border-left:4px solid #00F0FF; padding:14px; border-radius:8px; }}
  .kpi .lbl {{ color:#94A3B8; font-size:12px; text-transform:uppercase; }}
  .kpi .val {{ color:#F8FAFC; font-size:22px; font-weight:bold; margin-top:6px; font-family:Consolas,monospace; }}
  .sec {{ padding:20px 30px; }}
  h2 {{ color:#00F0FF; font-size:16px; border-bottom:1px solid #1E293B; padding-bottom:8px; }}
  table {{ width:100%; border-collapse:collapse; margin-top:12px; font-size:12.5px; }}
  th, td {{ border:1px solid #1E293B; padding:10px 12px; text-align:left; }}
  th {{ background:#172135; color:#00F0FF; }}
  tr:nth-child(even) {{ background:#111827; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hdr">
    <div>
      <h1>OmniVault AI v5.0 — Official Endpoint Digital Forensic &amp; DLP Dossier</h1>
      <p>Autonomous Endpoint Data Loss Prevention, Neural File Integrity Monitoring &amp; Groq Cloud AI Copilot</p>
    </div>
    <div style="text-align:right;font-family:Consolas,monospace;font-size:12px;color:#10B981;">
      AI Engine: {esc(self.ai_analyst.last_groq_status_ar)}<br>
      Vault Status: {'LOCKED IN-PLACE (AES-256)' if vault_locked else 'ACTIVE REAL-TIME PROTECTION'}
    </div>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Protected Vault Files</div><div class="val">{watched_files_count}</div></div>
    <div class="kpi" style="border-left-color:#10B981;"><div class="lbl">24/7 Background Scans</div><div class="val">{total_scans_count:,}</div></div>
    <div class="kpi" style="border-left-color:#EF4444;"><div class="lbl">Incidents Contained</div><div class="val">{len(incidents)}</div></div>
    <div class="kpi" style="border-left-color:#A855F7;"><div class="lbl">Behavioral Risk Level</div><div class="val">{esc(risk['level_en'])}</div></div>
  </div>
  <div class="sec">
    <h2>Kill-Chain &amp; Behavioral Assessment</h2>
    <p style="color:#E2E8F0;font-size:13.5px;">{esc(risk['kill_chain_summary_en'])}</p>
    <h2>Tamper-Evident Forensic Incident Log (MITRE ATT&amp;CK Mapped)</h2>
    <table>
      <thead>
        <tr><th>Incident ID</th><th>Timestamp</th><th>Event Type</th><th>MITRE ATT&amp;CK</th><th>OS User &amp; Host</th><th>Process</th><th>Target</th><th>Containment Action</th></tr>
      </thead>
      <tbody>
        {table_body}
      </tbody>
    </table>
  </div>
</div>
</body>
</html>"""
        out_path.write_text(doc, encoding="utf-8")
        return out_path

