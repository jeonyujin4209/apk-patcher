# APK Patcher

Android APK decompilation and repackaging tool for security testing.

## Features

- APK decompilation using apktool
- APK repackaging with zipalign and signing
- Auto-download of required tools (apktool, Android Build Tools)
- Debug keystore generation
- Simple GUI interface

## Requirements

- Python 3.8+
- **JDK 8+** (Java Development Kit - required for keytool to generate signing keystore)
- Windows OS (for Android Build Tools)

> Note: JRE alone is not sufficient. You need JDK which includes `keytool.exe` for APK signing.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python patcher.py
```

### First Run Setup

1. Set JDK path: Click "Browse" next to "JDK (keytool)" and select your JDK's `bin` folder (e.g., `C:\Program Files\Java\jdk-21\bin`)
2. Click "Download All" to download apktool and build-tools (keystore will be auto-generated)

### Workflow

1. **Decompile**: Select APK file and click "Decompile"
2. **Modify**: Manually edit smali files in the decompiled folder
3. **Repackage**: Select the modified folder and click "Repackage & Sign"

## Tools

The following tools are automatically downloaded on first run:

| Tool | Version | Source |
|------|---------|--------|
| apktool | 2.9.3 | [iBotPeaches/Apktool](https://github.com/iBotPeaches/Apktool) |
| Android Build Tools | r34 | Google |

## Disclaimer

This tool is intended for authorized security testing, penetration testing, and educational purposes only. Users are responsible for ensuring they have proper authorization before modifying any APK files.

## License

MIT
