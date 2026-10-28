#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OmniVault AI — Enterprise Endpoint DLP, Neural FIM & Anti-Tamper Watchdog (v5.0 Standard English Edition)
Module: config_and_i18n.py
Purpose: Provides default application configuration for v5.0:
         - Standard English ('en') set as the default interface language
         - Pre-configured Groq Cloud AI integration (`openai/gpt-oss-120b` & `openai/gpt-oss-20b`)
         - Master Pause / Resume / Timed Snooze Monitoring & Smart Auto-Standby when Vault is empty
         - Safe Edit Re-Sealing, USB Hardware Whitelisting & HTML Forensic Dossier Export
"""

from __future__ import annotations

from typing import Any, Dict, List

DEFAULT_GROQ_API_KEY = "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"

DEFAULT_CONFIG: Dict[str, Any] = {
    "app_name": "OmniVault AI",
    "version": "5.0.0-Enterprise-Standard",
    "language": "en",  # Default to Standard English ('en'), switchable to Arabic ('ar') anytime
    "scan_interval_seconds": 0.25,      # Ultra-fast 0.25s real-time file integrity & hash hunter scan
    "clipboard_poll_seconds": 0.15,     # 0.15s real-time clipboard, USB, Cloud-Tab & Process handle blocker
    "watchdog_poll_seconds": 0.3,       # 0.3s mutual watchdog & Task Manager detector
    # CRITICAL ARCHITECTURAL RULE: Webcam is strictly optional and DISABLED BY DEFAULT
    "enable_webcam": False,
    "enable_privacy_blackout": False,
    # Core Security & v5.0 Zero-Bypass DLP Toggles
    "protection_active": True,
    "enable_self_healing": True,
    "enable_clipboard_guard": True,
    "enable_closed_file_copy_guard": True,
    "enable_active_window_zero_copy": True,         # Block ANY copy while a protected file is open
    "enable_anti_screenshot_guard": True,           # Block PrintScreen/CF_BITMAP & SnippingTool
    "enable_deceptive_clipboard_poisoning": False,  # Optional honey-token replacement
    "enable_ransomware_entropy_guard": True,
    "enable_backdoor_and_zeroday_guard": True,      # v5.0: Anti-Backdoor, Reverse-Shell, C2 & Zero-Day Exploit Guard        # Shannon Entropy ransomware guard
    "enable_usb_guard": True,                       # Zero-Trust USB Guard
    "enable_usb_auto_eject": True,                  # Force Win32 volume dismount & eject on unauthorized USB
    "enable_usb_deep_recursive_purge": True,        # Scan all USB subfolders via rglob & purge protected files
    "enable_cloud_upload_blocker": True,            # Close #32770 & upload/open/save-as dialogs
    "enable_browser_cloud_tab_blocker": True,       # Close Google Drive, OneDrive, Mega, Dropbox, Telegram tabs
    "enable_process_handle_exfil_guard": True,      # Block browsers/CLI/archivers reading protected files
    "enable_shadow_hash_hunter": True,              # Hunt & purge leaked copies in Desktop/Downloads/Temp/USB
    "lock_vault_on_threat": True,                   # True in-place AES-256 file encryption on USB/Cloud threat
    "enable_taskmgr_preemptive_guard": True,
    "enable_self_tamper_guard": True,
    "enable_auto_startup": True,
    "enable_audible_alarm": True,
    "enable_ai_behavioral_autopilot": True,
    # Protected Paths, Honey-Files & Whitelisted USB Volume Serials
    "protected_paths": [],
    "honey_files": [],
    "whitelisted_usb_serials": [],
    # Independent Notification Channel 1: Official Corporate Gmail SMTP
    "enable_gmail_reports": False,
    "gmail_sender": "",
    "gmail_app_password": "",
    "gmail_recipient": "",
    "gmail_smtp_server": "smtp.gmail.com",
    "gmail_smtp_port": 465,
    # Independent Notification Channel 2: Interactive Two-Way Telegram Bot
    "enable_telegram_alerts": False,
    "telegram_bot_token": "",
    "telegram_chat_id": "",
    # Multi-Provider AI Threat Analyst Configuration (Pre-configured with User's Groq API Key!)
    "ai_provider": "groq",  # Options: 'groq', 'gemini', 'ollama', 'deterministic'
    "groq_api_key": DEFAULT_GROQ_API_KEY,
    "groq_model": "openai/gpt-oss-120b",
    "gemini_api_key": "",
    "gemini_model": "gemini-2.0-flash",
    "ollama_url": "http://localhost:11434/api/generate",
    "ollama_model": "llama3",
}


I18N_DICTIONARY: Dict[str, Dict[str, str]] = {
    "en": {
        "app_title": "OmniVault AI v5.0 — Enterprise Endpoint DLP, Neural FIM & Groq AI Command Center",
        "subtitle": "Real-Time 0.15s DLP, Smart Standby Mode, Timed Snooze, Safe-Edit Sync & Groq Cloud Copilot",
        "nav_dashboard": "📡 Command Center & Live Radar",
        "nav_paths": "📂 Protected Vault & Safe Edit",
        "nav_dlp": "🛡️ 12 Zero-Bypass DLP Shields",
        "nav_ai_copilot": "🧠 Groq AI Security Copilot",
        "nav_forensics": "📸 Forensic Logs & HTML Report",
        "nav_settings": "⚙️ Groq API, Gmail & Settings",
        "nav_stealth": "👻 Minimize to System Tray",
        "nav_pause_resume": "⏸️ Pause / Resume Monitoring",
        "status_protected": "✅ ACTIVE MONITORING ENGAGED (24/7) — All 12 DLP, FIM & Watchdog Shields Are Protecting Your Vault",
        "status_standby_empty": "🟦 STANDBY MODE (VAULT EMPTY) — 0 Files Watched. Add Files in 'Protected Vault' to Activate Shields",
        "status_locked_vault": "🔒 EMERGENCY VAULT LOCKDOWN ACTIVE — All Protected Files Are AES-256 Encrypted In-Place!",
        "status_paused": "⏸️ MONITORING PAUSED BY ADMIN — All Shields Temporarily Suspended (App Remains Open in Standby)",
        "status_alert_prefix": "🚨 THREAT DETECTED & NEUTRALIZED: ",
        "admin_locked_badge": "🔒 PROTECTION: ACTIVE",
        "admin_unlocked_badge": "🟢 MONITORING: ACTIVE",
        "standby_empty_badge": "🟦 STANDBY (0 FILES)",
        "paused_badge": "⏸️ MONITORING: PAUSED",
        "vault_locked_badge": "🔐 VAULT: AES-256 LOCKED",
        "card_watched_files": "Protected Vault Files",
        "card_shadow_backups": "Background Scan Cycles",
        "card_incidents_blocked": "Threats Blocked & Logged",
        "card_watchdog_state": "AI Behavioral Risk Score",
        "watchdog_online": "ACTIVE (0.15s Win32)",
        "live_radar_header": "🔄 LIVE BACKGROUND RADAR — MONITORING VAULT INTEGRITY, CLIPBOARD, USB PORTS & BROWSER TABS",
        "live_ticker_prefix": "📡 24/7 LIVE SCANNER RUNNING",
        "drop_zone_title": "📥 DRAG & DROP FILES OR FOLDERS HERE TO PROTECT ANY FORMAT",
        "drop_zone_sub": "Protects .xlsx, .csv, .pdf, .docx, .txt, .db, .sql, .jpg, .png, .mp4, .zip, .py & nested folders",
        "btn_add_files": "+ Add Files (Any Format)",
        "btn_add_folder": "+ Add Entire Folder (Recursive)",
        "btn_quick_paste_path": "+ Protect Path Now",
        "btn_remove_selected": "🗑️ Remove Selected Path",
        "btn_clear_all_paths": "🧹 Clear All Paths (Standby Mode)",
        "btn_resync_edits": "🔄 Sync My Edits (Re-Seal Vault)",
        "btn_safe_edit_5m": "✏️ Safe Edit Mode (Pause 5m)",
        "btn_whitelist_usb": "🔌 Trust Connected USB Drive",
        "btn_export_html": "📄 Export Official HTML Forensic Report",
        "btn_deploy_honey": "🍯 Deploy Honey-File Canary Traps",
        "btn_force_scan": "🔍 Instant SHA-256 Integrity Scan",
        "btn_live_demo": "🧪 Run 8-Stage Live Attack Simulation (Modify, Delete, Copy, Screenshot, USB, Cloud Tab & Lock!)",
        "btn_open_forensics": "📂 Open Forensic Screenshots Folder",
        "btn_lock_all_now": "🔒 AES-256 Lock All Vault Files",
        "btn_unlock_all_now": "🔓 Unlock & Restore Vault Files",
        "btn_run_ai_audit": "🧠 Run Deep Groq AI & MITRE ATT&CK Audit",
        "btn_test_groq": "🔌 Test Live Groq API Connection",
        "lbl_Clipboard_Guard": "Clipboard Exfiltration Guard (Block copying protected text, numbers, cells & closed files)",
        "lbl_ActiveWin_Guard": "Active-Window Zero-Copy Shield (Block ANY copy while a protected file is open on screen)",
        "lbl_AntiScreen_Guard": "Anti-Screenshot & Snipping Blocker (Wipe PrintScreen bitmaps & close SnippingTool)",
        "lbl_Deceptive_Clip": "Deceptive Honey-Token Poisoning (Replace copied secrets with tracked decoy tokens)",
        "lbl_Ransomware_Guard": "Ransomware Shannon Entropy & Shadow-Copy Sabotage Guard",
        "lbl_BackdoorZeroDay_Guard": "Anti-Backdoor, Reverse-Shell C2 & Zero-Day Behavioral Exploit Shield",
        "lbl_USB_Guard": "Zero-Trust USB Guard (Lock Vault + Purge leaked files in USB subfolders + Auto-Eject USB)",
        "lbl_Cloud_Guard": "Browser Cloud-Tab & Upload Dialog Blocker (Close Google Drive/OneDrive/Mega/Telegram tabs)",
        "lbl_ProcessExfil_Guard": "Process & CLI Exfiltration Blocker (Block CMD/PowerShell/Archivers reading protected files)",
        "lbl_HashHunter_Guard": "Shadow Hash Hunter (Purge unauthorized copies in Desktop, Downloads & Documents by SHA-256)",
        "lbl_TaskMgr_Guard": "Pre-Emptive Task Manager / ProcessHacker / taskkill Shield",
        "lbl_SelfHeal_Guard": "Instant Shadow Vault Byte-for-Byte Self-Healing (<0.25s)",
        "lbl_AI_Autopilot": "AI Neural Behavioral Autopilot (Auto-Lock Vault on Multi-Stage Attack Chains)",
        "lbl_Webcam_OptIn": "Enable Secondary Webcam Snapshot (Optional — Disabled by Default)",
        "lbl_Gmail_Enable": "Enable Official Corporate Gmail SMTP Forensic Reports",
        "lbl_Telegram_Enable": "Enable Interactive 2-Way Telegram Bot Alerts",
        "btn_test_gmail": "📧 Send Test Email",
        "btn_test_telegram": "📲 Send Test Telegram Alert",
        "btn_save_settings": "💾 Save Encrypted Configuration",
        "lbl_language": "Interface Language:",
        "prompt_create_master_pw": "First Launch Setup: Create Master Admin Password",
        "prompt_enter_master_pw": "Security Gate: Enter Master Admin Password",
        "msg_pw_mismatch": "Passwords do not match or are shorter than 6 characters.",
        "msg_pw_incorrect": "Invalid Admin Password! Unauthorized attempt recorded in Forensics.",
        "msg_settings_saved": "Configuration encrypted with AES-256 (PBKDF2 600K) and saved successfully.",
        "msg_honey_deployed": "Honey-File Canary Traps deployed and indexed into the watch engine.",
    },
    "ar": {
        "app_title": "أومني فولت بالذكاء الاصطناعي v5.0 — مركز القيادة، الإيقاف المؤقت الذكي، وذكاء Groq السحابي",
        "subtitle": "رصد لحظي (0.15s)، وضع الاستعداد التلقائي، إيقاف مؤقت بضغطة زر، ومزامنة التعديلات الآمنة",
        "nav_dashboard": "📡 مركز القيادة والرادار الحي",
        "nav_paths": "📂 الخزنة والتعديل الآمن للملفات",
        "nav_dlp": "🛡️ دروع الحماية القصوى (12 درعاً)",
        "nav_ai_copilot": "🧠 المستشار الذكي (Groq AI)",
        "nav_forensics": "📸 السجل الجنائي وتقرير HTML",
        "nav_settings": "⚙️ إعدادات Groq وGmail واللغة",
        "nav_stealth": "👻 تصغير إلى شريط النظام",
        "nav_pause_resume": "⏸️ إيقاف مؤقت / استئناف المراقبة",
        "status_protected": "✅ المراقبة النشطة تعمل الآن (24/7) — جميع الدروع تحمي ملفاتك في الخلفية",
        "status_standby_empty": "🟦 وضع الاستعداد (الخزنة فارغة — 0 ملفات) — أضف ملفات في تبويب الخزنة لتفعيل الدروع تلقائياً",
        "status_locked_vault": "🔒 وضع القفل المشفر الطارئ مفعل الآن — جميع الملفات المحمية مشفرة فعلياً بـ AES-256!",
        "status_paused": "⏸️ المراقبة متوقفة مؤقتاً بواسطة المسؤول — جميع الدروع في وضع الراحة دون إغلاق البرنامج",
        "status_alert_prefix": "🚨 تم رصد وإحباط تهديد فوراً: ",
        "admin_locked_badge": "🔒 الحماية: مفعلة",
        "admin_unlocked_badge": "🟢 المراقبة: نشطة",
        "standby_empty_badge": "🟦 استعداد (0 ملفات)",
        "paused_badge": "⏸️ المراقبة: متوقفة مؤقتاً",
        "vault_locked_badge": "🔐 الخزنة: مقفلة بـ AES-256",
        "card_watched_files": "الملفات المحمية بالخزنة",
        "card_shadow_backups": "دورات الفحص في الخلفية",
        "card_incidents_blocked": "الهجمات المحبطة والموثقة",
        "card_watchdog_state": "مؤشر الخطر بالذكاء الاصطناعي",
        "watchdog_online": "نشط (0.15 ثانية)",
        "live_radar_header": "🔄 الرادار الخلفي المستمر — يفحص سلامة الملفات، الحافظة، منافذ USB، وتبويبات المتصفح",
        "live_ticker_prefix": "📡 الفحص المستمر جاري الآن 24/7",
        "drop_zone_title": "📥 اسحب وأفلت الملفات أو المجلدات هنا أو اضغط الأزرار بالأسفل لحمايتها فوراً",
        "drop_zone_sub": "يحمي جميع الصيغ (.txt, .docx, .xlsx, .pdf, .csv, .db, .jpg, .zip) ويمنع نسخها أو رفعها للسحابة أو نقلها للفلاشة",
        "btn_add_files": "+ إضافة ملفات لحمايتها (أي صيغة)",
        "btn_add_folder": "+ إضافة مجلد كامل مع محتوياته",
        "btn_quick_paste_path": "+ حماية المسار المكتوب",
        "btn_remove_selected": "🗑️ إزالة المسار المحدد",
        "btn_clear_all_paths": "🧹 تفريغ الخزنة بالكامل (وضع الاستعداد)",
        "btn_resync_edits": "🔄 اعتماد تعديلاتي على الملفات",
        "btn_safe_edit_5m": "✏️ وضع التعديل الآمن (إيقاف 5 دقائق)",
        "btn_whitelist_usb": "🔌 الوثوق بالفلاشة المتصلة حالياً",
        "btn_export_html": "📄 تصدير التقرير الجنائي الرسمي HTML",
        "btn_deploy_honey": "🍯 نشر ملفات الفخاخ الاستخباراتية (Honey-Files)",
        "btn_force_scan": "🔍 فحص واسترجاع فوري الآن",
        "btn_live_demo": "🧪 تشغيل محاكاة الهجوم الشامل (8 مراحل: تعديل، حذف، نسخ، تصوير، فلاشة، سحابة، وقفل!)",
        "btn_open_forensics": "📂 فتح مجلد صور الأدلة الجنائية",
        "btn_lock_all_now": "🔒 تشفير وقفل الملفات (AES-256)",
        "btn_unlock_all_now": "🔓 فك القفل واستعادة الملفات",
        "btn_run_ai_audit": "🧠 تشغيل التحليل الأمني عبر Groq AI",
        "btn_test_groq": "🔌 فحص اتصال Groq API الحي",
        "lbl_Clipboard_Guard": "مانع سرقة الحافظة الشامل (يمسح أي نص أو رقم أو ملف مغلق منسوخ خلال 0.15 ثانية)",
        "lbl_ActiveWin_Guard": "حظر النسخ السياقي الشامل (يمنع نسخ أي حرف طالما الملف المحمي مفتوح على الشاشة)",
        "lbl_AntiScreen_Guard": "درع منع تصوير الشاشة واللقطات (يمسح PrintScreen والصور المنسوخة ويغلق SnippingTool)",
        "lbl_Deceptive_Clip": "تسميم الحافظة ببيانات فخية مخادعة عند محاولة النسخ غير المصرح به",
        "lbl_Ransomware_Guard": "درع كشف فيروسات الفدية ومنع مسح النسخ الاحتياطية (Entropy & VSS Guard)",
        "lbl_BackdoorZeroDay_Guard": "درع صد الأبواب الخلفية (Backdoors) والاتصالات العكسية وهجمات يوم الصفر (Zero-Day)",
        "lbl_USB_Guard": "الدرع الجذري لمنافذ USB (قفل الخزنة + مسح المجلدات الفرعية بالفلاشة + إخراج الفلاشة تلقائياً)",
        "lbl_Cloud_Guard": "مدمر تبويبات السحابة ونوافذ الرفع (يغلق تبويبات Google Drive / OneDrive / Mega / Telegram)",
        "lbl_ProcessExfil_Guard": "مانع سحب الملفات عبر البرامج والأوامر (يمنع CMD و PowerShell وبرامج الضغط من قراءة الملفات)",
        "lbl_HashHunter_Guard": "صائد النسخ المسربة (Shadow Hash Hunter — يحذف أي نسخة مهربة بسطح المكتب أو التنزيلات)",
        "lbl_TaskMgr_Guard": "الدرع الاستباقي ضد مدير المهام (يرصد فتح Task Manager فوراً ويقفل الخزنة)",
        "lbl_SelfHeal_Guard": "الاسترجاع الذاتي الفوري للملفات المعدلة أو المحذوفة خلال 0.25 ثانية",
        "lbl_AI_Autopilot": "الطيار الآلي بالذكاء الاصطناعي السلوكي (يربط تسلسل الهجمات ويقفل الخزنة استباقياً)",
        "lbl_Webcam_OptIn": "تفعيل لقطة الكاميرا الثانوية عند الاختراق (اختياري — معطل افتراضياً)",
        "lbl_Gmail_Enable": "تفعيل إرسال التقارير الجنائية الرسمية عبر بريد Gmail",
        "lbl_Telegram_Enable": "تفعيل إرسال التنبيهات الفورية والتحكم عبر بوت تيليجرام",
        "btn_test_gmail": "📧 إرسال بريد اختباري الآن",
        "btn_test_telegram": "📲 إرسال تنبيه تيليجرام اختباري الآن",
        "btn_save_settings": "💾 حفظ وتشفير كافة الإعدادات",
        "lbl_language": "لغة الواجهة / Interface Language:",
        "prompt_create_master_pw": "إعداد كلمة المرور الرئيسية للمسؤول (أول تشغيل)",
        "prompt_enter_master_pw": "بوابة الحماية: أدخل كلمة مرور المسؤول",
        "msg_pw_mismatch": "كلمات المرور غير متطابقة أو أقل من 6 أحرف.",
        "msg_pw_incorrect": "كلمة مرور المسؤول غير صحيحة! تم توثيق المحاولة وتصوير الشاشة جنائياً.",
        "msg_settings_saved": "تم تشفير الإعدادات بمعيار AES-256 وحفظها بنجاح.",
        "msg_honey_deployed": "تم نشر ملفات الفخاخ الاستخباراتية وربطها بمحرك الرصد الفوري.",
    },
}


class I18nManager:
    """Thread-safe bilingual internationalization manager (defaults to Standard English 'en')."""

    def __init__(self, default_lang: str = "en"):
        self.current_lang = default_lang if default_lang in I18N_DICTIONARY else "en"
        self._listeners: List[Any] = []

    def set_language(self, lang_code: str) -> None:
        if lang_code in I18N_DICTIONARY:
            self.current_lang = lang_code
            for callback in list(self._listeners):
                try:
                    callback(self.current_lang)
                except Exception:
                    continue

    def get(self, key: str, default: str = "") -> str:
        lang_map = I18N_DICTIONARY.get(self.current_lang, I18N_DICTIONARY["en"])
        if key in lang_map:
            return lang_map[key]
        return I18N_DICTIONARY["en"].get(key, default or key)

    def register_listener(self, callback: Any) -> None:
        if callback not in self._listeners:
            self._listeners.append(callback)

    def is_rtl(self) -> bool:
        return self.current_lang == "ar"
