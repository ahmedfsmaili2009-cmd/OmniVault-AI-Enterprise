# OmniVault AI Enterprise

## Overview & Primary Purpose
OmniVault AI Enterprise is a real-time endpoint data protection and surveillance system. Its primary function is to allow users to place highly sensitive files and directories under continuous, automated monitoring. Once data is secured within the system's watch-list, the underlying engine actively defends these specific assets against unauthorized access, tampering, data exfiltration, and modern cyber threats.

## Project Background
This project is the result of months of intensive, self-directed learning in cybersecurity, software development, and artificial intelligence. Instead of relying solely on theoretical courses, I focused on building a practical, enterprise-grade utility designed to actively defend against backdoors, ransomware, and zero-day exploits.

As I began preparing my university and scholarship applications, I realized the need to formally document these self-taught skills. Consequently, I executed a focused "documentation sprint," completing the final assessments for several recognized certifications to officially validate the practical knowledge I had already integrated into this repository.

## Core Features
* Real-Time File Surveillance: Enables users to designate specific sensitive files and folders for continuous, 24/7 monitoring and protection.
* Multi-Layer Threat Guard: Detects and terminates reverse-shells, C2 communications, and zero-day payloads in real-time before they can reach the monitored files.
* In-Place Cryptographic Lockdown: Encrypts protected files in place (AES-256) during an attack, ensuring no plaintext data is left exposed on the disk.
* AI Security Copilot: Uses large language models to autonomously analyze forensic logs, evaluate behavioral patterns, and generate security posture reports.
* Watchdog Controller: Employs a dual-process heartbeat architecture to prevent unauthorized termination of the security program.
* Automated Penetration Testing: Includes a 10-pass automated live penetration testing script to continuously audit the system's defenses.

## Academic Certifications
This system serves as the practical implementation of the concepts covered in the following official certifications:

1. IBM Ethical Hacking & Incident Response
   Validates the implementation of the anti-backdoor protocols, live attack simulators, and incident response mechanisms used in this project.
   [View IBM Certificate](./Certificates/IBM_Ethical_Hacking_Capstone.pdf)

2. Prompt Engineering for ChatGPT (Vanderbilt University)
   Validates the prompt architecture and AI integration used to analyze forensic telemetry and compute real-time threat risk scores.
   [View Vanderbilt Certificate](./Certificates/Vanderbilt_Prompt_Engineering.pdf)

## Technology Stack
* Language: Python 3 (Threading, Socket & Subprocess Management)
* Security: Cryptography library (Fernet, PBKDF2-HMAC-SHA256, AES-GCM)
* AI Integration: Groq API / LLM Prompting
* Interface: CustomTkinter