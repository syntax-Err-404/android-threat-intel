# Android Threat Intelligence Tool

A Python-based cybersecurity project built entirely on Android using Termux.

## About
- Android-based threat intelligence automation tool using Python and VirusTotal API

## Features
- VirusTotal API integration
- Hash-based malware analysis
- MITRE ATT&CK technique mapping
- Incident-style reporting

## Technologies
- Python
- Termux (Android)
- VirusTotal API
- MITRE ATT&CK Framework

## Usage
```bash
python threat_lookup.py <SHA256_HASH>

## Automation Script
The project includes a reusable shell script (`run_scan.sh`) that enables
scheduled or triggered execution of batch threat intelligence scans.

## Automation
Supports scheduled batch scanning using Termux services.

## Output
- JSON (machine-readable)
- SOC-style console summaries

## Why This Project Matters

This project demonstrates:
- Practical threat intelligence workflows
- API integration and error handling
- Security tooling built outside traditional desktops
- Understanding of malware analysis concepts
- Automation mindset for SOC and blue-team
