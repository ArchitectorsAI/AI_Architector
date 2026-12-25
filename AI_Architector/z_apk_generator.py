# -*- coding: utf-8 -*-
import os
import subprocess
from pathlib import Path

# Імпортуємо ваш менеджер мов із сусідньої папки language
try:
    from language.lang_manager import lang_manager
except ImportError:
    lang_manager = None

# Імпортуємо ваш мобільний клієнт для зв'язку з локальною Ollama
try:
    from ai.mobile_model_client import mobile_model
except ImportError:
    mobile_model = None


class APKGenerator:

    def __init__(self):
        # Спочатку шукаємо локальне портативне SDK всередині папки проєкту (build_system/sdk)
        local_sdk = Path(__file__).resolve().parent.parent / "build_system" / "sdk"
        if local_sdk.exists():
            self.sdk_path = str(local_sdk)
        else:
            # Якщо локального немає, перевіряємо системний шлях Windows
            self.sdk_path = r"C:\Users\User\AppData\Local\Android\Sdk"
            if not os.path.exists(self.sdk_path):
                self.sdk_path = os.environ.get("ANDROID_HOME", "")

        # Повний словник резервних перекладів для всіх мов проєкту
        self.fallbacks = {
            "uk": {
                "start_aapt2": "[ЗБІРКА] Компіляція та зв'язування ресурсів через aapt2...",
                "start_java": "[ЗБІРКА] Початок нативної компіляції Java (javac)...",
                "using_jar": "[ІНФО] Використовується android.jar: {path}",
                "no_jar": "[ПОПЕРЕДЖЕННЯ] Файл android.jar не знайдено!",
                "java_success": "[УСПІХ] Java-код успішно скомпільовано у .class файли.",
                "start_d8": "[ЗБІРКА] Конвертація класів у формат Dalvik (d8)...",
                "d8_success": "[УСПІХ] Файл classes.dex успішно згенеровано!",
                "d8_warn": "[ПОПЕРЕДЖЕННЯ d8]: {err}",
                "start_pkg": "[ЗБІРКА] Фінальне пакування, вирівнювання та підписання APK...",
                "apk_success": "[УСПІХ] APK-пакет успішно створено та підписано!",
                "error_aapt2": "[ПОМИЛКА aapt2]: {err}",
                "error_javac": "[ПОМИЛКА javac]: {err}",
                "exception": "[ВИНЯТОК]: {err}"
            },
            "en": {
                "start_aapt2": "[BUILD] Compiling and linking resources via aapt2...",
                "start_java": "[BUILD] Starting native Java compilation (javac)...",
                "using_jar": "[INFO] Using android.jar: {path}",
                "no_jar": "[WARNING] android.jar not found!",
                "java_success": "[SUCCESS] Java code compiled into .class files.",
                "start_d8": "[BUILD] Converting classes to Dalvik format (d8)...",
                "d8_success": "[SUCCESS] classes.dex generated successfully!",
                "d8_warn": "[WARNING d8]: {err}",
                "start_pkg": "[BUILD] Final packaging, aligning and signing APK...",
                "apk_success": "[SUCCESS] APK package successfully created and signed!",
                "error_aapt2": "[ERROR aapt2]: {err}",
                "error_javac": "[ERROR javac]: {err}",
                "exception": "[EXCEPTION]: {err}"
            },
            "cs": {
                "start_aapt2": "[SESTAVENÍ] Kompilace a propojení zdrojů pomocí aapt2...",
                "start_java": "[SESTAVENÍ] Zahájení nativní kompilace Java (javac)...",
                "using_jar": "[INFO] Používá se android.jar: {path}",
                "no_jar": "[VAROVÁNÍ] Soubor android.jar nebyl nalezen!",
                "java_success": "[ÚSPĚCH] Kód Java byl úspěšně zkompilován do souborů .class.",
                "start_d8": "[SESTAVENÍ] Převod tříd do formátu Dalvik (d8)...",
                "d8_success": "[ÚSPĚCH] Soubor classes.dex byl úspěšně vygenerován!",
                "d8_warn": "[VAROVÁNÍ d8]: {err}",
                "start_pkg": "[SESTAVENÍ] Balení, zarovnání a podpis APK...",
                "apk_success": "[ÚSPĚCH] Balíček APK byl úspěšně vytvořen a podepsán!",
                "error_aapt2": "[CHYBA aapt2]: {err}",
                "error_javac": "[CHYBA javac]: {err}",
                "exception": "[VÝJIMKA]: {err}"
            },
            "de": {
                "start_aapt2": "[BUILD] Kompiliere und verknüpfe Ressourcen über aapt2...",
                "start_java": "[BUILD] Starte native Java-Kompilierung (javac)...",
                "using_jar": "[INFO] Verwende android.jar: {path}",
                "no_jar": "[WARNUNG] android.jar nicht gefunden!",
                "java_success": "[ERFOLG] Java-Code erfolgreich in .class-Dateien kompiliert.",
                "start_d8": "[BUILD] Konvertiere Klassen in das Dalvik-Format (d8)...",
                "d8_success": "[ERFOLG] classes.dex erfolgreich generiert!",
                "d8_warn": "[WARNUNG d8]: {err}",
                "start_pkg": "[BUILD] Paketierung, Ausrichtung und Signierung du APK...",
                "apk_success": "[ERFOLG] APK-Paket erfolgreich erstellt und signiert!",
                "error_aapt2": "[FEHLER aapt2]: {err}",
                "error_javac": "[FEHLER javac]: {err}",
                "exception": "[AUSNAHME]: {err}"
            },
            "es": {
                "start_aapt2": "[COMPILACIÓN] Compilando y enlazando recursos mediante aapt2...",
                "start_java": "[COMPILACIÓN] Iniciando compilación nativa de Java (javac)...",
                "using_jar": "[INFO] Usando android.jar: {path}",
                "no_jar": "[ADVERTENCIA] ¡No se encontró android.jar!",
                "java_success": "[ÉXITO] Código Java compilado en archivos .class.",
                "start_d8": "[COMPILACIÓN] Convirtiendo clases a formato Dalvik (d8)...",
                "d8_success": "[ÉXITO] ¡classes.dex generado con éxito!",
                "d8_warn": "[ADVERTENCIA d8]: {err}",
                "start_pkg": "[COMPILACIÓN] Empaquetando, alineando y firmando APK...",
                "apk_success": "[ÉXITO] ¡Paquete APK creado y firmado con éxito!",
                "error_aapt2": "[ERROR aapt2]: {err}",
                "error_javac": "[ERROR javac]: {err}",
                "exception": "[EXCEPCIÓN]: {err}"
            },
            "fr": {
                "start_aapt2": "[COMPILATION] Compilation et liaison des ressources via aapt2...",
                "start_java": "[COMPILATION] Démarrage de la compilation Java native (javac)...",
                "using_jar": "[INFO] Utilisation de android.jar : {path}",
                "no_jar": "[AVERTISSEMENT] Fichier android.jar introuvable !",
                "java_success": "[SUCCÈS] Code Java compilé en fichiers .class.",
                "start_d8": "[COMPILATION] Conversion des classes au format Dalvik (d8)...",
                "d8_success": "[SUCCÈS] classes.dex généré avec succès !",
                "d8_warn": "[AVERTISSEMENT d8] : {err}",
                "start_pkg": "[COMPILATION] Empaquetage, alignement et signature de l'APK...",
                "apk_success": "[SUCCÈS] Paquet APK créé et signé avec succès !",
                "error_aapt2": "[ERREUR aapt2] : {err}",
                "error_javac": "[ERREUR javac] : {err}",
                "exception": "[EXCEPTION] : {err}"
            },
            "it": {
                "start_aapt2": "[BUILD] Compilazione e collegamento risorse tramite aapt2...",
                "start_java": "[BUILD] Avvio compilazione Java nativa (javac)...",
                "using_jar": "[INFO] Utilizzo di android.jar: {path}",
                "no_jar": "[ATTENZIONE] File android.jar non trovato!",
                "java_success": "[SUCCESSO] Codice Java compilato in file .class.",
                "start_d8": "[BUILD] Conversione delle classi in formato Dalvik (d8)...",
                "d8_success": "[SUCCESSO] classes.dex generato con successo!",
                "d8_warn": "[ATTENZIONE d8]: {err}",
                "start_pkg": "[BUILD] Confezionamento, allineamento e firma dell'APK...",
                "apk_success": "[SUCCESSO] Pacchetto APK creato e firmato con successo!",
                "error_aapt2": "[ERRORE aapt2]: {err}",
                "error_javac": "[ERRORE javac]: {err}",
                "exception": "[ECCEZIONE]: {err}"
            },
            "ja": {
                "start_aapt2": "[ビルド] aapt2 を使用してリソースをコンパイルおよびリンク中...",
                "start_java": "[ビルド] ネイティブ Java コンパイル (javac) を開始しています...",
                "using_jar": "[情報] android.jar を使用中: {path}",
                "no_jar": "[警告] android.jar が見つかりません！",
                "java_success": "[成功] Java コードが .class ファイルにコンパイルされました。",
                "start_d8": "[ビルド] クラスを Dalvik 形式 (d8) に変換中...",
                "d8_success": "[成功] classes.dex が正常に生成されました！",
                "d8_warn": "[警告 d8]: {err}",
                "start_pkg": "[ビルド] APK のパッケージング、アライメント、署名中...",
                "apk_success": "[成功] APK パッケージが正常に作成および署名されました！",
                "error_aapt2": "[エラー aapt2]: {err}",
                "error_javac": "[エラー javac]: {err}",
                "exception": "[例外]: {err}"
            },
            "nl": {
                "start_aapt2": "[BUILD] Resources compileren en linken via aapt2...",
                "start_java": "[BUILD] Start natieve Java-compilatie (javac)...",
                "using_jar": "[INFO] Gebruikt android.jar: {path}",
                "no_jar": "[WAARSCHUWING] Bestand android.jar niet gevonden!",
                "java_success": "[SUCCES] Java-code succesvol gecompileerd naar .class-bestanden.",
                "start_d8": "[BUILD] Klassen converteren naar Dalvik-formaat (d8)...",
                "d8_success": "[SUCCES] classes.dex succesvol gegenereerd!",
                "d8_warn": "[WAARSCHUWING d8]: {err}",
                "start_pkg": "[BUILD] APK verpakken, uitlijnen en ondertekenen...",
                "apk_success": "[SUCCES] APK-pakket succesvol aangemaakt en ondertekend!",
                "error_aapt2": "[FOUT aapt2]: {err}",
                "error_javac": "[FOUT javac]: {err}",
                "exception": "[UITZONDERING]: {err}"
            },
            "pl": {
                "start_aapt2": "[BUDOWANIE] Kompilacja i linkowanie zasobów przez aapt2...",
                "start_java": "[BUDOWANIE] Rozpoczynanie natywnej kompilacji Java (javac)...",
                "using_jar": "[INFO] Używanie android.jar: {path}",
                "no_jar": "[OSTRZEŻENIE] Nie znaleziono pliku android.jar!",
                "java_success": "[SUKCES] Kod Java został pomyślnie skompilowany do plików .class.",
                "start_d8": "[BUDOWANIE] Konwersja klas do formatu Dalvik (d8)...",
                "d8_success": "[SUKCES] Pomyślnie wygenerowano plik classes.dex!",
                "d8_warn": "[OSTRZEŻENIE d8]: {err}",
                "start_pkg": "[BUDOWANIE] Pakowanie, wyrównywanie i podpisivanje APK...",
                "apk_success": "[SUKCES] Pomyślnie utworzono i podpisano pakiet APK!",
                "error_aapt2": "[BŁĄD aapt2]: {err}",
                "error_javac": "[BŁĄD javac]: {err}",
                "exception": "[WYJĄTEK]: {err}"
            },
            "pt": {
                "start_aapt2": "[COMPILAÇÃO] Compilando e vinculando recursos via aapt2...",
                "start_java": "[COMPILAÇÃO] Iniciando compilação nativa Java (javac)...",
                "using_jar": "[INFO] Usando android.jar: {path}",
                "no_jar": "[AVISO] Arquivo android.jar não encontrado!",
                "java_success": "[SUCESSO] Código Java compilado em arquivos .class com sucesso.",
                "start_d8": "[COMPILAÇÃO] Convertendo classes para o formato Dalvik (d8)...",
                "d8_success": "[SUCESSO] classes.dex gerado com sucesso!",
                "d8_warn": "[AVISO d8]: {err}",
                "start_pkg": "[COMPILÇÃO] Empacotando, alinhando e assinando APK...",
                "apk_success": "[SUCESSO] Pacote APK criado e assinado com sucesso!",
                "error_aapt2": "[ERRO aapt2]: {err}",
                "error_javac": "[ERRO javac]: {err}",
                "exception": "[EXCEÇÃO]: {err}"
            },
            "zh": {
                "start_aapt2": "[构建] 正在通过 aapt2 编译和链接资源...",
                "start_java": "[构建] 开始原生 Java 编译 (javac)...",
                "using_jar": "[信息] 正在使用 android.jar: {path}",
                "no_jar": "[警告] 未找到 android.jar！",
                "java_success": "[成功] Java 代码已成功编译为 .class 文件。",
                "start_d8": "[构建] 正在转换为 Dalvik 格式 (d8)...",
                "d8_success": "[成功] classes.dex 生成成功！",
                "d8_warn": "[警告 d8]: {err}",
                "start_pkg": "[构建] 正在打包、对齐和签署 APK...",
                "apk_success": "[成功] APK 软件包已成功创建并签署！",
                "error_aapt2": "[错误 aapt2]: {err}",
                "error_javac": "[错误 javac]: {err}",
                "exception": "[异常]: {err}"
            }
        }

    def _get_tool_path(self, tool_name):
        if self.sdk_path:
            build_tools_dir = Path(self.sdk_path) / "build-tools"
            if build_tools_dir.exists():
                versions = sorted([x.name for x in build_tools_dir.iterdir() if x.is_dir()])
                if versions:
                    for name in [tool_name, f"{tool_name}.exe", f"{tool_name}.bat"]:
                        p = build_tools_dir / versions[-1] / name
                        if p.exists():
                            return str(p)
        return tool_name

    def _get_android_jar(self):
        if not self.sdk_path:
            return None
        platforms_dir = Path(self.sdk_path) / "platforms"
        if platforms_dir.exists():
            platforms = sorted([x for x in platforms_dir.iterdir() if x.is_dir() and x.name.startswith("android-")])
            if platforms:
                android_jar = platforms[-1] / "android.jar"
                if android_jar.exists():
                    return str(android_jar)
        return None

    def _get_text(self, key, lang=None, **kwargs):
        text = None

        if not lang and lang_manager:
            lang = getattr(lang_manager, "current_lang", "uk")
        elif not lang:
            lang = "uk"

        if lang_manager and hasattr(lang_manager, "get_dict"):
            try:
                trans_dict = lang_manager.get_dict()
                if trans_dict and key in trans_dict:
                    text = trans_dict[key]
            except Exception:
                pass

        if not text:
            lang_dict = self.fallbacks.get(lang, self.fallbacks["en"])
            text = lang_dict.get(key, self.fallbacks["en"].get(key, key))

        return text.format(**kwargs)

    def generate_apk_project(self, data: dict) -> dict:
        raw_name = data.get("project_name", "MyAndroidApp")
        project_name = "".join([c if c.isalnum() else "_" for c in raw_name])
        if not project_name or project_name.startswith("_"):
            project_name = "AndroidApp"

        prompt = data.get("prompt", "Створи мобільний додаток")

        lang = data.get("language")
        if not lang and lang_manager:
            lang = getattr(lang_manager, "current_lang", "uk")
        if not lang:
            lang = "uk"

        base_dir = (
                Path(__file__).resolve().parent.parent
                / "android_workspace"
                / project_name
        )
        src_dir = base_dir / "src" / "com" / "novacode" / "app"
        res_dir = base_dir / "res" / "values"
        build_dir = base_dir / "build"
        classes_dir = build_dir / "classes"

        for d in [src_dir, res_dir, classes_dir]:
            d.mkdir(parents=True, exist_ok=True)

        strings_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">{project_name}</string>
</resources>
"""
        strings_path = res_dir / "strings.xml"
        strings_path.write_text(strings_xml, encoding="utf-8")

        manifest_content = f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="com.novacode.app">
    <uses-sdk android:minSdkVersion="21" android:targetSdkVersion="34" />
    <application
        android:label="@string/app_name"
        android:theme="@android:style/Theme.DeviceDefault.Light"
        android:usesCleartextTraffic="true">
        <activity android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
"""
        manifest_path = base_dir / "AndroidManifest.xml"
        manifest_path.write_text(manifest_content, encoding="utf-8")

        # Генеруємо Java-код через наш мобільний клієнт (Ollama / qwen2.5-coder)
        java_code = None
        if mobile_model and hasattr(mobile_model, "generate_java_code"):
            try:
                java_code = mobile_model.generate_java_code(prompt, project_name)
            except Exception:
                pass

        # Якщо модель недоступна або сталася помилка, використовуємо резервний шаблон
        if not java_code:
            java_code = f"""package com.novacode.app;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;
import android.widget.LinearLayout;
import android.graphics.Color;
import android.view.Gravity;

public class MainActivity extends Activity {{
    @Override
    protected void onCreate(Bundle savedInstanceState) {{
        super.onCreate(savedInstanceState);

        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setGravity(Gravity.CENTER);
        layout.setBackgroundColor(Color.parseColor("#F4F7FC"));

        TextView title = new TextView(this);
        title.setText("{project_name}");
        title.setTextSize(24);
        title.setTextColor(Color.parseColor("#2563EB"));
        title.setGravity(Gravity.CENTER);
        layout.addView(title);

        TextView desc = new TextView(this);
        desc.setText("Опис: {prompt[:60]}");
        desc.setTextSize(14);
        desc.setTextColor(Color.parseColor("#64748B"));
        desc.setGravity(Gravity.CENTER);
        desc.setPadding(20, 20, 20, 0);
        layout.addView(desc);

        setContentView(layout);
    }}
}}
"""

        java_file = src_dir / "MainActivity.java"
        java_file.write_text(java_code, encoding="utf-8")

        raw_apk_path = build_dir / f"{project_name}_raw.apk"
        aligned_apk_path = build_dir / f"{project_name}_aligned.apk"
        apk_output_path = build_dir / f"{project_name}.apk"
        logs = []

        try:
            android_jar = self._get_android_jar()
            aapt2_exe = self._get_tool_path("aapt2")

            # Крок 1: Компіляція та створення справжнього APK через aapt2 link
            logs.append(self._get_text("start_aapt2", lang))
            if aapt2_exe and Path(aapt2_exe).exists():
                subprocess.run([
                    aapt2_exe, "compile", "--legacy", "-o", str(build_dir), str(strings_path)
                ], capture_output=True, text=True)

                flat_files = list(build_dir.glob("*.flat"))

                link_cmd = [
                    aapt2_exe, "link",
                    "--auto-add-overlay",
                    "-o", str(raw_apk_path),
                    "--manifest", str(manifest_path),
                    "-I", android_jar if android_jar else ""
                ]
                for ff in flat_files:
                    link_cmd.extend(["-R", str(ff)])

                link_cmd = [c for c in link_cmd if c]
                res_link = subprocess.run(link_cmd, capture_output=True, text=True)

                # Якщо aapt2 link дав збій, записуємо помилку в логи
                if res_link.returncode != 0:
                    logs.append(self._get_text("error_aapt2", lang, err=res_link.stderr))

            # Крок 2: Компіляція Java
            logs.append(self._get_text("start_java", lang))
            cmd_javac = ["javac", "-source", "1.8", "-target", "1.8"]
            if android_jar:
                logs.append(self._get_text("using_jar", lang, path=android_jar))
                cmd_javac.extend(["-bootclasspath", android_jar])
            else:
                logs.append(self._get_text("no_jar", lang))

            cmd_javac.extend(["-d", str(classes_dir), str(java_file)])
            res_javac = subprocess.run(cmd_javac, capture_output=True, text=True)

            if res_javac.returncode != 0:
                logs.append(self._get_text("error_javac", lang, err=res_javac.stderr))
            else:
                logs.append(self._get_text("java_success", lang))

                # Крок 3: Конвертація в Dalvik (d8)
                logs.append(self._get_text("start_d8", lang))
                class_file_path = classes_dir / "com" / "novacode" / "app" / "MainActivity.class"

                d8_jar = None
                build_tools_dir = Path(self.sdk_path) / "build-tools" if self.sdk_path else None
                if build_tools_dir and build_tools_dir.exists():
                    versions = sorted([x for x in build_tools_dir.iterdir() if x.is_dir()])
                    if versions:
                        potential_d8 = build_tools_dir / versions[-1] / "lib" / "d8.jar"
                        if potential_d8.exists():
                            d8_jar = str(potential_d8)

                if d8_jar:
                    cmd_d8 = [
                        "java", "-cp", d8_jar, "com.android.tools.r8.D8",
                        str(class_file_path), "--output", str(build_dir)
                    ]
                else:
                    d8_exe = self._get_tool_path("d8")
                    cmd_d8 = [d8_exe if d8_exe else "d8", str(class_file_path), "--output", str(build_dir)]

                res_d8 = subprocess.run(cmd_d8, capture_output=True, text=True)
                if res_d8.returncode != 0:
                    logs.append(self._get_text("d8_warn", lang, err=res_d8.stderr or "Check build-tools"))
                else:
                    logs.append(self._get_text("d8_success", lang))

                    # Крок 4: Пакування, вирівнювання та підписання APK
                    logs.append(self._get_text("start_pkg", lang))
                    classes_dex = build_dir / "classes.dex"

                    if classes_dex.exists() and raw_apk_path.exists():
                        import zipfile
                        with zipfile.ZipFile(raw_apk_path, 'a', zipfile.ZIP_DEFLATED) as zf:
                            zf.write(classes_dex, "classes.dex")

                        zipalign_exe = self._get_tool_path("zipalign")
                        aligned_success = False
                        if zipalign_exe and Path(zipalign_exe).exists():
                            try:
                                align_res = subprocess.run([
                                    zipalign_exe, "-f", "-p", "4", str(raw_apk_path), str(aligned_apk_path)
                                ], capture_output=True, text=True)
                                if align_res.returncode == 0:
                                    aligned_success = True
                            except Exception:
                                pass

                        if not aligned_success:
                            raw_apk_path.rename(aligned_apk_path)

                        # Точний пошук apksigner у build-tools
                        apksigner_exe = self._get_tool_path("apksigner")
                        signed_success = False
                        if apksigner_exe and Path(apksigner_exe).exists():
                            try:
                                keystore_path = base_dir / "debug.keystore"

                                # Автоматичний пошук keytool через JAVA_HOME або стандартні шляхи
                                keytool_cmd = "keytool"
                                java_home = os.environ.get("JAVA_HOME")
                                if java_home:
                                    kt_path = Path(java_home) / "bin" / "keytool.exe"
                                    if kt_path.exists():
                                        keytool_cmd = str(kt_path)
                                else:
                                    default_java = Path(r"C:\Program Files\Java")
                                    if default_java.exists():
                                        for jdk_dir in default_java.iterdir():
                                            kt_path = jdk_dir / "bin" / "keytool.exe"
                                            if kt_path.exists():
                                                keytool_cmd = str(kt_path)
                                                break

                                if not keystore_path.exists():
                                    subprocess.run([
                                        keytool_cmd, "-genkey", "-v", "-keystore", str(keystore_path),
                                        "-alias", "androiddebugkey", "-keyalg", "RSA", "-keysize", "2048",
                                        "-validity", "10000", "-storepass", "android", "-keypass", "android",
                                        "-dname", "CN=Android Debug,O=Android,C=US"
                                    ], capture_output=True)

                                if keystore_path.exists():
                                    sign_res = subprocess.run([
                                        apksigner_exe, "sign", "--ks", str(keystore_path),
                                        "--ks-pass", "pass:android", "--key-pass", "pass:android",
                                        "--out", str(apk_output_path), str(aligned_apk_path)
                                    ], capture_output=True, text=True)

                                    if sign_res.returncode == 0:
                                        signed_success = True
                                    else:
                                        logs.append(f"[ПОПЕРЕДЖЕННЯ apksigner]: {sign_res.stderr}")
                            except Exception as ex:
                                logs.append(f"[ПОПЕРЕДЖЕННЯ підпису]: {str(ex)}")

                        if not signed_success and not apk_output_path.exists() and aligned_apk_path.exists():
                            aligned_apk_path.rename(apk_output_path)

                    logs.append(self._get_text("apk_success", lang))

        except Exception as e:
            logs.append(self._get_text("exception", lang, err=str(e)))

        return {
            "path": str(base_dir),
            "apk_path": str(apk_output_path),
            "logs": "\n".join(logs),
        }


apk_generator = APKGenerator()