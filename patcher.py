#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
APK Patcher
- APK 디컴파일 및 재패키징 도구
- 보안 테스트/취약점 점검 목적
"""

import os
import sys
import subprocess
import threading
import shutil
import urllib.request
import zipfile
import json
from pathlib import Path

import customtkinter as ctk
from tkinter import filedialog, messagebox

# 테마 설정
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class APKPatcher(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("APK Patcher")
        self.geometry("850x600")
        self.resizable(True, True)

        # 경로 설정 - exe 실행 위치 기준
        if getattr(sys, 'frozen', False):
            self.app_dir = Path(sys.executable).parent
        else:
            self.app_dir = Path(__file__).parent

        # 설정 파일 경로
        self.config_path = self.app_dir / "config.json"

        # 도구 경로 - 기본값
        self.apktool_dir = self.app_dir / "apktool"
        self.build_tools_dir = self.app_dir / "build-tools"
        self.apktool_path = self.apktool_dir / "apktool.jar"
        self.keystore_path = self.app_dir / "debug.keystore"
        self.jdk_path = None  # JDK bin 폴더 경로

        # 저장된 설정 불러오기
        self.load_config()

        # 상태 변수
        self.apk_path = ctk.StringVar()
        self.decompiled_dir = ctk.StringVar()
        self.output_dir = ctk.StringVar()

        self.create_widgets()
        self.check_tools()

    def create_widgets(self):
        # 제목
        title_label = ctk.CTkLabel(
            self,
            text="APK Patcher",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=(10, 5))

        subtitle_label = ctk.CTkLabel(
            self,
            text="Security Testing Tool - Decompile & Repackage",
            font=ctk.CTkFont(size=12),
            text_color="gray"
        )
        subtitle_label.pack(pady=(0, 10))

        # 메인 컨테이너 (좌: 컨트롤, 우: 로그)
        main_container = ctk.CTkFrame(self, fg_color="transparent")
        main_container.pack(fill="both", expand=True, padx=10, pady=5)

        # === 왼쪽 패널 (컨트롤) ===
        left_panel = ctk.CTkFrame(main_container)
        left_panel.pack(side="left", fill="both", expand=True, padx=(0, 5))

        # === 디컴파일 섹션 ===
        decompile_frame = ctk.CTkFrame(left_panel)
        decompile_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(
            decompile_frame,
            text="Decompile APK",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=10, pady=(10, 5))

        # APK 선택
        apk_row = ctk.CTkFrame(decompile_frame, fg_color="transparent")
        apk_row.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(apk_row, text="APK File:", width=70).pack(side="left")
        ctk.CTkEntry(apk_row, textvariable=self.apk_path, width=280).pack(side="left", padx=5)
        ctk.CTkButton(apk_row, text="Browse", width=70, command=self.browse_apk).pack(side="left")

        # 디컴파일 버튼
        ctk.CTkButton(
            decompile_frame,
            text="Decompile",
            command=self.decompile_apk,
            width=150,
            height=35
        ).pack(pady=10)

        # === 안내 섹션 ===
        info_frame = ctk.CTkFrame(left_panel, fg_color="#2b2b2b")
        info_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(
            info_frame,
            text="Modify decompiled files manually\n(smali, resources, etc.)",
            font=ctk.CTkFont(size=12),
            text_color="#ffcc00"
        ).pack(pady=8)

        # === 재패키징 섹션 ===
        repackage_frame = ctk.CTkFrame(left_panel)
        repackage_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(
            repackage_frame,
            text="Repackage & Sign",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=10, pady=(10, 5))

        # 폴더 선택
        folder_row = ctk.CTkFrame(repackage_frame, fg_color="transparent")
        folder_row.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(folder_row, text="Source Dir:", width=70).pack(side="left")
        ctk.CTkEntry(folder_row, textvariable=self.decompiled_dir, width=280).pack(side="left", padx=5)
        ctk.CTkButton(folder_row, text="Browse", width=70, command=self.browse_folder).pack(side="left")

        # 출력 경로
        output_row = ctk.CTkFrame(repackage_frame, fg_color="transparent")
        output_row.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(output_row, text="Output Dir:", width=70).pack(side="left")
        ctk.CTkEntry(output_row, textvariable=self.output_dir, width=280).pack(side="left", padx=5)
        ctk.CTkButton(output_row, text="Browse", width=70, command=self.browse_output).pack(side="left")

        # 재패키징 버튼
        ctk.CTkButton(
            repackage_frame,
            text="Repackage & Sign",
            command=self.repackage_apk,
            width=150,
            height=35,
            fg_color="#28a745"
        ).pack(pady=10)

        # === 도구 설치 섹션 ===
        tools_frame = ctk.CTkFrame(left_panel)
        tools_frame.pack(fill="x", padx=10, pady=5)

        ctk.CTkLabel(
            tools_frame,
            text="Required Tools",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=10, pady=(10, 5))

        # apktool 정보
        apktool_row = ctk.CTkFrame(tools_frame, fg_color="transparent")
        apktool_row.pack(fill="x", padx=10, pady=2)

        self.apktool_status = ctk.CTkLabel(apktool_row, text="⬜", width=20)
        self.apktool_status.pack(side="left")
        ctk.CTkLabel(apktool_row, text="apktool.jar", width=80, anchor="w").pack(side="left")
        ctk.CTkButton(
            apktool_row, text="Browse", width=60,
            command=self.browse_apktool,
            fg_color="#555555"
        ).pack(side="left", padx=2)
        ctk.CTkButton(
            apktool_row, text="Download", width=70,
            command=lambda: self.download_tool("apktool"),
            fg_color="#6c757d"
        ).pack(side="right", padx=2)

        # build-tools 정보
        buildtools_row = ctk.CTkFrame(tools_frame, fg_color="transparent")
        buildtools_row.pack(fill="x", padx=10, pady=2)

        self.buildtools_status = ctk.CTkLabel(buildtools_row, text="⬜", width=20)
        self.buildtools_status.pack(side="left")
        ctk.CTkLabel(buildtools_row, text="build-tools", width=80, anchor="w").pack(side="left")
        ctk.CTkButton(
            buildtools_row, text="Browse", width=60,
            command=self.browse_build_tools,
            fg_color="#555555"
        ).pack(side="left", padx=2)
        ctk.CTkButton(
            buildtools_row, text="Download", width=70,
            command=lambda: self.download_tool("build-tools"),
            fg_color="#6c757d"
        ).pack(side="right", padx=2)

        # JDK 정보
        jdk_row = ctk.CTkFrame(tools_frame, fg_color="transparent")
        jdk_row.pack(fill="x", padx=10, pady=2)

        self.jdk_status = ctk.CTkLabel(jdk_row, text="⬜", width=20)
        self.jdk_status.pack(side="left")
        ctk.CTkLabel(jdk_row, text="JDK (keytool)", width=80, anchor="w").pack(side="left")
        ctk.CTkButton(
            jdk_row, text="Browse", width=60,
            command=self.browse_jdk,
            fg_color="#555555"
        ).pack(side="left", padx=2)

        # 전체 설치 버튼
        ctk.CTkButton(
            tools_frame,
            text="Download All",
            command=self.install_tools,
            width=120,
            fg_color="#17a2b8"
        ).pack(pady=10)

        # === 오른쪽 패널 (로그) ===
        right_panel = ctk.CTkFrame(main_container, width=250)
        right_panel.pack(side="right", fill="both", padx=(5, 0))
        right_panel.pack_propagate(False)

        ctk.CTkLabel(
            right_panel,
            text="Log",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(anchor="w", padx=10, pady=(10, 5))

        self.log_text = ctk.CTkTextbox(right_panel, width=230)
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def log(self, message):
        """로그 출력"""
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.update()

    def load_config(self):
        """저장된 설정 불러오기"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)

                if 'apktool_path' in config and config['apktool_path']:
                    path = Path(config['apktool_path'])
                    if path.exists():
                        self.apktool_path = path
                        self.apktool_dir = path.parent

                if 'build_tools_dir' in config and config['build_tools_dir']:
                    path = Path(config['build_tools_dir'])
                    if path.exists():
                        self.build_tools_dir = path

                if 'keystore_path' in config and config['keystore_path']:
                    path = Path(config['keystore_path'])
                    if path.exists():
                        self.keystore_path = path

                if 'jdk_path' in config and config['jdk_path']:
                    path = Path(config['jdk_path'])
                    if path.exists() and (path / "keytool.exe").exists():
                        self.jdk_path = path
                    elif path.exists() and (path / "bin" / "keytool.exe").exists():
                        self.jdk_path = path / "bin"
        except Exception:
            pass  # 설정 파일 오류시 기본값 사용

    def save_config(self):
        """설정 저장"""
        try:
            config = {
                'apktool_path': str(self.apktool_path) if self.apktool_path.exists() else '',
                'build_tools_dir': str(self.build_tools_dir) if self.build_tools_dir.exists() else '',
                'keystore_path': str(self.keystore_path) if self.keystore_path.exists() else '',
                'jdk_path': str(self.jdk_path) if self.jdk_path and self.jdk_path.exists() else ''
            }
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
        except Exception:
            pass  # 저장 실패시 무시

    def browse_apk(self):
        """APK 파일 선택"""
        path = filedialog.askopenfilename(
            title="Select APK",
            filetypes=[("APK files", "*.apk"), ("All files", "*.*")]
        )
        if path:
            self.apk_path.set(path)
            # 기본 출력 경로 설정
            apk_name = Path(path).stem
            self.decompiled_dir.set(str(Path(path).parent / f"{apk_name}_src"))
            self.output_dir.set(str(Path(path).parent))

    def browse_folder(self):
        """디컴파일된 폴더 선택"""
        path = filedialog.askdirectory(title="Select Decompiled Folder")
        if path:
            self.decompiled_dir.set(path)

    def browse_output(self):
        """출력 폴더 선택"""
        path = filedialog.askdirectory(title="Select Output Directory")
        if path:
            self.output_dir.set(path)

    def browse_apktool(self):
        """apktool.jar 경로 직접 지정"""
        path = filedialog.askopenfilename(
            title="Select apktool.jar",
            filetypes=[("JAR files", "*.jar"), ("All files", "*.*")]
        )
        if path:
            self.apktool_path = Path(path)
            self.apktool_dir = self.apktool_path.parent
            self.log(f"[OK] apktool set: {path}")
            self.check_tools()

    def browse_build_tools(self):
        """build-tools 폴더 직접 지정"""
        path = filedialog.askdirectory(title="Select build-tools folder (contains zipalign.exe)")
        if path:
            path = Path(path)
            # zipalign.exe 존재 확인
            if (path / "zipalign.exe").exists():
                self.build_tools_dir = path
                self.log(f"[OK] build-tools set: {path}")
                self.check_tools()
            else:
                self.log(f"[ERROR] zipalign.exe not found in: {path}")

    def browse_jdk(self):
        """JDK 폴더 직접 지정 (루트 또는 bin 폴더)"""
        path = filedialog.askdirectory(title="Select JDK folder (e.g., jdk-25 or jdk-25/bin)")
        if path:
            path = Path(path)
            # keytool.exe 직접 존재 확인 (bin 폴더 선택한 경우)
            if (path / "keytool.exe").exists():
                self.jdk_path = path
                self.log(f"[OK] JDK set: {path}")
                self.check_tools()
            # bin 하위 폴더에서 확인 (루트 폴더 선택한 경우)
            elif (path / "bin" / "keytool.exe").exists():
                self.jdk_path = path / "bin"
                self.log(f"[OK] JDK set: {self.jdk_path}")
                self.check_tools()
            else:
                self.log(f"[ERROR] keytool.exe not found in: {path}")

    def check_tools(self):
        """도구 설치 확인 및 상태 업데이트"""
        missing = []

        # apktool 체크
        if self.apktool_path.exists():
            self.apktool_status.configure(text="✅")
        else:
            self.apktool_status.configure(text="❌")
            missing.append("apktool")

        # build-tools 체크
        if self.build_tools_dir.exists() and (self.build_tools_dir / "zipalign.exe").exists():
            self.buildtools_status.configure(text="✅")
        else:
            self.buildtools_status.configure(text="❌")
            missing.append("build-tools")

        # JDK 체크 (keytool)
        if self.jdk_path and self.jdk_path.exists() and (self.jdk_path / "keytool.exe").exists():
            self.jdk_status.configure(text="✅")
        else:
            self.jdk_status.configure(text="❌")
            missing.append("JDK")

        # Java 체크
        if not self.check_java():
            missing.append("Java (install manually)")

        if missing:
            self.log(f"[WARNING] Missing: {', '.join(missing)}")
        else:
            self.log("[OK] All tools ready.")

        # 설정 저장 (도구 경로가 유효하면)
        self.save_config()

    def check_java(self):
        """Java 설치 확인"""
        try:
            result = subprocess.run(
                ["java", "-version"],
                capture_output=True,
                text=True
            )
            return result.returncode == 0
        except:
            return False

    def download_tool(self, tool_name):
        """개별 도구 다운로드"""
        threading.Thread(target=self._download_tool_thread, args=(tool_name,), daemon=True).start()

    def _download_tool_thread(self, tool_name):
        """개별 도구 다운로드 (백그라운드)"""
        try:
            if tool_name == "apktool":
                self._download_apktool()
            elif tool_name == "build-tools":
                self._download_build_tools()

            self.check_tools()
        except Exception as e:
            self.log(f"[ERROR] Download failed: {e}")

    def install_tools(self):
        """모든 도구 설치"""
        threading.Thread(target=self._install_tools_thread, daemon=True).start()

    def _install_tools_thread(self):
        """도구 설치 (백그라운드)"""
        try:
            self._download_apktool()
            self._download_build_tools()
            self._create_keystore_if_needed()
            self.check_tools()
            self.log("[OK] All tools installed successfully!")
        except Exception as e:
            self.log(f"[ERROR] Install failed: {e}")

    def _download_apktool(self):
        """apktool 다운로드"""
        if self.apktool_path.exists():
            self.log("[OK] apktool already exists.")
            return

        self.log("[*] Downloading apktool v2.9.3...")
        self.log("    License: Apache 2.0")
        self.log("    Source: github.com/iBotPeaches/Apktool")

        self.apktool_dir.mkdir(exist_ok=True)
        apktool_url = "https://github.com/iBotPeaches/Apktool/releases/download/v2.9.3/apktool_2.9.3.jar"
        urllib.request.urlretrieve(apktool_url, self.apktool_path)
        self.log("[OK] apktool downloaded.")

    def _download_build_tools(self):
        """Android Build Tools 다운로드"""
        if self.build_tools_dir.exists() and (self.build_tools_dir / "zipalign.exe").exists():
            self.log("[OK] build-tools already exists.")
            return

        self.log("[*] Downloading Android Build Tools r34...")
        self.log("    License: Google Android SDK License")
        self.log("    Source: dl.google.com")

        build_tools_url = "https://dl.google.com/android/repository/build-tools_r34-windows.zip"
        zip_path = self.app_dir / "build-tools.zip"

        urllib.request.urlretrieve(build_tools_url, zip_path)

        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(self.app_dir)

        # 폴더 이름 변경 (android-14 -> build-tools)
        extracted_dir = self.app_dir / "android-14"
        if extracted_dir.exists():
            if self.build_tools_dir.exists():
                shutil.rmtree(self.build_tools_dir)
            extracted_dir.rename(self.build_tools_dir)

        zip_path.unlink()
        self.log("[OK] build-tools downloaded.")

    def _create_keystore_if_needed(self):
        """디버그 키스토어 생성"""
        if self.keystore_path.exists():
            self.log("[OK] Keystore already exists.")
            return

        if not self.jdk_path or not (self.jdk_path / "keytool.exe").exists():
            self.log("[WARNING] JDK not set. Cannot create keystore.")
            self.log("    Please set JDK path first (Browse JDK button)")
            return

        self.log("[*] Creating debug keystore...")
        keytool_path = self.jdk_path / "keytool.exe"
        keytool_cmd = [
            str(keytool_path), "-genkey", "-v",
            "-keystore", str(self.keystore_path),
            "-alias", "debug",
            "-keyalg", "RSA",
            "-keysize", "2048",
            "-validity", "10000",
            "-storepass", "android",
            "-keypass", "android",
            "-dname", "CN=Debug, OU=Debug, O=Debug, L=Debug, ST=Debug, C=US"
        ]
        result = subprocess.run(keytool_cmd, capture_output=True, text=True)
        if result.returncode == 0:
            self.log("[OK] Keystore created.")
        else:
            self.log(f"[ERROR] Keystore creation failed: {result.stderr}")

    def decompile_apk(self):
        """APK 디컴파일"""
        apk = self.apk_path.get()
        output = self.decompiled_dir.get()

        if not apk:
            messagebox.showerror("Error", "Please select an APK file.")
            return

        if not self.apktool_path.exists():
            messagebox.showerror("Error", "apktool not found. Install tools first.")
            return

        threading.Thread(
            target=self._decompile_thread,
            args=(apk, output),
            daemon=True
        ).start()

    def _decompile_thread(self, apk, output):
        """디컴파일 (백그라운드)"""
        try:
            self.log(f"[*] Decompiling: {apk}")

            cmd = [
                "java", "-jar", str(self.apktool_path),
                "d", apk,
                "-o", output,
                "-f"
            ]

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8',
                errors='replace'
            )

            for line in process.stdout:
                self.log(line.strip())

            process.wait()

            if process.returncode == 0:
                self.log(f"[OK] Decompiled to: {output}")
                self.log("")
                self.log(">>> Now modify the smali files as needed <<<")
                self.log("")
            else:
                self.log("[ERROR] Decompile failed.")

        except Exception as e:
            self.log(f"[ERROR] {e}")

    def repackage_apk(self):
        """APK 재패키징"""
        src_dir = self.decompiled_dir.get()
        output_dir = self.output_dir.get()

        if not src_dir or not Path(src_dir).exists():
            messagebox.showerror("Error", "Please select a valid source directory.")
            return

        if not output_dir:
            messagebox.showerror("Error", "Please select an output directory.")
            return

        threading.Thread(
            target=self._repackage_thread,
            args=(src_dir, output_dir),
            daemon=True
        ).start()

    def _repackage_thread(self, src_dir, output_dir):
        """재패키징 (백그라운드)"""
        try:
            src_path = Path(src_dir)
            output_path = Path(output_dir)

            apk_name = src_path.name.replace("_src", "")
            temp_apk = output_path / f"{apk_name}_temp.apk"
            aligned_apk = output_path / f"{apk_name}_aligned.apk"
            final_apk = output_path / f"{apk_name}_patched.apk"

            # 1. 빌드
            self.log(f"[*] Building APK...")
            build_cmd = [
                "java", "-jar", str(self.apktool_path),
                "b", src_dir,
                "-o", str(temp_apk),
                "-f"
            ]

            process = subprocess.Popen(
                build_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding='utf-8',
                errors='replace'
            )

            for line in process.stdout:
                self.log(line.strip())

            process.wait()

            if process.returncode != 0:
                self.log("[ERROR] Build failed.")
                return

            # 2. zipalign
            self.log("[*] Running zipalign...")
            zipalign = self.build_tools_dir / "zipalign.exe"

            if not zipalign.exists():
                # Linux/Mac
                zipalign = self.build_tools_dir / "zipalign"

            if zipalign.exists():
                align_cmd = [
                    str(zipalign),
                    "-p", "-f", "4",
                    str(temp_apk),
                    str(aligned_apk)
                ]
                subprocess.run(align_cmd, capture_output=True)
                self.log("[OK] zipalign complete.")
            else:
                self.log("[WARNING] zipalign not found, skipping...")
                aligned_apk = temp_apk

            # 3. 서명
            self.log("[*] Signing APK...")
            apksigner = self.build_tools_dir / "lib" / "apksigner.jar"

            # keystore가 없으면 생성 시도
            if not self.keystore_path.exists():
                self._create_keystore_if_needed()

            if apksigner.exists() and self.keystore_path.exists():
                sign_cmd = [
                    "java", "-jar", str(apksigner),
                    "sign",
                    "--ks", str(self.keystore_path),
                    "--ks-pass", "pass:android",
                    "--key-pass", "pass:android",
                    "--ks-key-alias", "debug",
                    "--v1-signing-enabled", "true",
                    "--v2-signing-enabled", "true",
                    "--out", str(final_apk),
                    str(aligned_apk)
                ]
                result = subprocess.run(sign_cmd, capture_output=True, text=True)

                if result.returncode == 0:
                    self.log("[OK] Signing complete.")
                else:
                    self.log(f"[WARNING] Signing issue: {result.stderr}")
            elif not apksigner.exists():
                self.log("[WARNING] apksigner not found, skipping signing...")
                final_apk = aligned_apk
            else:
                self.log("[WARNING] Keystore not found. Set JDK path first.")
                final_apk = aligned_apk

            # 4. 정리
            if temp_apk.exists() and temp_apk != final_apk:
                temp_apk.unlink()
            if aligned_apk.exists() and aligned_apk != final_apk:
                aligned_apk.unlink()

            self.log("")
            self.log(f"[SUCCESS] Output: {final_apk}")
            self.log("")

        except Exception as e:
            self.log(f"[ERROR] {e}")


def main():
    app = APKPatcher()
    app.mainloop()


if __name__ == "__main__":
    main()
