# -*- coding: utf-8 -*-
import hashlib
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from core.paths import ANDROID_WORKSPACE, RESOURCE_ROOT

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

# Імпортуємо ваш генератор назв проєктів
try:
    from generators.name_generator import name_generator
except ImportError:
    name_generator = None

# Палітра оформлення та Java-шаблони додатків
from ai.app_design import pick_palette, hex_to_rgb
from generators.java_templates import build_template


class _LogList(list):
    """Список повідомлень збірки: кожен новий запис одразу передається в callback (живий журнал у вікні)."""

    def __init__(self, callback=None):
        super().__init__()
        self._callback = callback

    def append(self, item):
        super().append(item)
        if self._callback:
            try:
                self._callback(item)
            except Exception:
                pass


class APKGenerator:

    def __init__(self):
        # Спочатку шукаємо локальне портативне SDK всередині папки проєкту (build_system/sdk)
        local_sdk = RESOURCE_ROOT / "build_system" / "sdk"
        if local_sdk.exists():
            self.sdk_path = str(local_sdk)
        else:
            # Якщо локального немає, перевіряємо системний SDK.
            system_sdk = os.environ.get("ANDROID_SDK_ROOT") or os.environ.get("ANDROID_HOME")
            if system_sdk:
                self.sdk_path = system_sdk
            else:
                default_sdk = Path.home() / "AppData" / "Local" / "Android" / "Sdk"
                self.sdk_path = str(default_sdk) if default_sdk.exists() else ""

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
                "exception": "[ВИНЯТОК]: {err}",
                "icon_used": "[ІНФО] Іконку додано: {name}",
                "icon_default": "[ІНФО] Створено іконку за замовчуванням (літера «{letter}»)",
                "icon_warn": "[ПОПЕРЕДЖЕННЯ] Іконку пропущено: {err}",
                "qwen_error": "[ПОПЕРЕДЖЕННЯ] Помилка Qwen: {err}",
                "mobile_client_error": "[ПОПЕРЕДЖЕННЯ] Помилка мобільного клієнта: {err}",
                "fallback_template_used": "[ІНФО] Використовується резервний шаблон.",
                "icon_auto_created": "[ІНФО] Автоматичну іконку створено"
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
                "exception": "[EXCEPTION]: {err}",
                "icon_used": "[INFO] Icon added: {name}",
                "icon_default": "[INFO] Default icon created (letter \"{letter}\")",
                "icon_warn": "[WARNING] Icon skipped: {err}",
                "qwen_error": "[WARNING] Qwen error: {err}",
                "mobile_client_error": "[WARNING] Mobile client error: {err}",
                "fallback_template_used": "[INFO] Using the fallback template.",
                "icon_auto_created": "[INFO] An automatic icon was created"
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

    @staticmethod
    def _version_key(value: str) -> tuple:
        """Return a safe numeric version key for Android SDK directories."""
        import re

        numbers = tuple(
            int(part)
            for part in re.findall(r"\d+", value.replace("-", "."))
        )
        return (numbers, value)

    def _get_tool_path(self, tool_name):
        if self.sdk_path:
            build_tools_dir = Path(self.sdk_path) / "build-tools"
            if build_tools_dir.exists():
                versions = sorted(
                    [x for x in build_tools_dir.iterdir() if x.is_dir()],
                    key=lambda item: self._version_key(item.name),
                    reverse=True,
                )
                if versions:
                    for name in [tool_name, f"{tool_name}.exe", f"{tool_name}.bat"]:
                        p = versions[0] / name
                        if p.exists():
                            return str(p)
        return tool_name

    def _get_android_jar(self):
        if not self.sdk_path:
            return None
        platforms_dir = Path(self.sdk_path) / "platforms"
        if platforms_dir.exists():
            platforms = sorted(
                [x for x in platforms_dir.iterdir() if x.is_dir() and x.name.startswith("android-")],
                key=lambda item: self._version_key(item.name),
                reverse=True,
            )
            if platforms:
                android_jar = platforms[0] / "android.jar"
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

    # ------------------------------------------------------------------
    # НОВЕ: інтерактивний резервний шаблон (єдина зміна відносно вашого коду)
    # ------------------------------------------------------------------

    @staticmethod
    def _java_escape(text: str) -> str:
        """Екранує рядок для Java-літерала."""
        return (
            text.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\r", " ")
            .replace("\n", " ")
        )

    @staticmethod
    def _ascii_safe(code: str) -> str:
        """Перетворює всі не-ASCII символи на \\uXXXX (безпечно для javac на будь-якій ОС)."""
        out = []
        for ch in code:
            if ord(ch) < 128:
                out.append(ch)
            else:
                data = ch.encode("utf-16-be")
                for i in range(0, len(data), 2):
                    out.append("\\u%02x%02x" % (data[i], data[i + 1]))
        return "".join(out)

    def _compile_check(self, java_code: str, android_jar):
        """
        Пробна компіляція згенерованого коду (у тимчасовій папці).
        Повертає (True, "") якщо код компілюється, інакше (False, текст помилок javac).
        Якщо перевірити неможливо (немає android.jar або javac) — пропускаємо код далі,
        а основна збірка сама покаже проблему.
        """
        if not android_jar:
            return True, ""
        try:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                src = tmp_path / "MainActivity.java"
                src.write_text(self._ascii_safe(java_code), encoding="utf-8")
                out_dir = tmp_path / "out"
                out_dir.mkdir()
                cmd = ["javac", "-encoding", "UTF-8", "-Xlint:-options", "-source", "1.8", "-target", "1.8",
                       "-bootclasspath", android_jar, "-d", str(out_dir), str(src)]
                res = subprocess.run(cmd, capture_output=True, text=True,
                                     encoding="utf-8", errors="replace")
                if res.returncode != 0:
                    return False, self._clean_javac_output(res.stderr or res.stdout or "javac failed")
                return True, ""
        except Exception:
            return True, ""

    # ------------------------------------------------------------------
    # Назва додатка та іконка
    # ------------------------------------------------------------------

    @staticmethod
    def _clean_label(name):
        """Назва, яку побачить користувач на телефоні (до 30 символів, без керуючих символів)."""
        label = re.sub(r"[\x00-\x1f\x7f]", " ", name or "")
        return " ".join(label.split())[:30]

    @staticmethod
    def _xml_res_escape(label):
        """Екранування рядка для ресурсу Android (strings.xml): спецсимволи XML, апострофи, лапки, слеші."""
        s = label.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        s = s.replace("\\", "\\\\").replace("'", "\\'").replace('"', '\\"')
        if s[:1] in ("@", "?"):
            s = "\\" + s
        return s

    @staticmethod
    def _seed_for(name):
        """Те саме 'насіння' палітри, що й для назви проєкту (щоб перегляд у вікні збігався зі збіркою)."""
        seed = "".join([c if c.isalnum() else "_" for c in (name or "")])
        return seed if seed and not seed.startswith("_") else "AndroidApp"

    @staticmethod
    def _icon_kind(prompt):
        """Який символ намалювати на іконці — за змістом запиту."""
        p = (prompt or "").lower()
        rules = [
            ("calc", ("калькулятор", "calculator", "calc", "відсот", "процент", "кредит", "порахуй")),
            ("counter", ("лічильник", "счетчик", "счётчик", "counter", "клікер", "clicker")),
            ("clock", ("таймер", "секундомір", "годинник", "будильник", "timer", "clock", "stopwatch", "alarm")),
            ("money", ("валют", "курс", "гроші", "грошов", "бюджет", "витрат", "фінанс",
                       "money", "currency", "budget", "finance", "конвертер", "convert")),
            ("list", ("нотат", "список", "завдан", "todo", "to-do", "note", "list", "планувальник")),
            ("game", ("гра ", "ігр", "game", "quiz", "вікторин", "кубик", "dice")),
        ]
        for kind, words in rules:
            if any(w in p for w in words):
                return kind
        return "spark"

    @staticmethod
    def _default_icon_image(seed, prompt=""):
        """
        Автоматична іконка без літер: діагональний градієнт палітри проєкту + білий символ за змістом запиту
        (калькулятор, лічильник, діаграма, список, годинник, кубик або іскра), заокруглений квадрат із легкою тінню.
        Малюється з великого полотна 1024x1024 і потім зменшується — тож краї гладкі.
        """
        from PIL import Image, ImageDraw, ImageFilter

        palette = pick_palette(seed or "app")
        top, bottom = hex_to_rgb(palette["top"]), hex_to_rgb(palette["bottom"])
        mid = tuple((a + b) // 2 for a, b in zip(top, bottom))
        size = 1024
        resample = getattr(Image, "Resampling", Image)

        # діагональний градієнт
        gradient = Image.linear_gradient("L").resize((int(size * 1.5), int(size * 1.5)))
        gradient = gradient.rotate(45, resample=resample.BICUBIC)
        offset = (gradient.width - size) // 2
        gradient = gradient.crop((offset, offset, offset + size, offset + size))
        image = Image.composite(Image.new("RGB", (size, size), bottom),
                                Image.new("RGB", (size, size), top), gradient).convert("RGBA")

        # символ малюється на окремому прозорому шарі
        glyph = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(glyph)
        white = (255, 255, 255, 255)
        cut = mid + (255,)

        def rr(box, radius, fill):
            if hasattr(d, "rounded_rectangle"):
                d.rounded_rectangle(box, radius=radius, fill=fill)
            else:
                d.rectangle(box, fill=fill)

        kind = APKGenerator._icon_kind(prompt)
        if kind == "calc":
            rr((290, 220, 734, 804), 64, white)
            rr((336, 268, 688, 372), 26, cut)
            for x in (392, 512, 632):
                for y in (470, 590, 710):
                    d.ellipse((x - 38, y - 38, x + 38, y + 38), fill=cut)
        elif kind == "counter":
            d.ellipse((232, 232, 792, 792), fill=white)
            rr((472, 332, 552, 692), 30, cut)
            rr((332, 472, 692, 552), 30, cut)
        elif kind == "money":
            base = 780
            for x, h in ((318, 220), (457, 340), (596, 470)):
                rr((x, base - h, x + 118, base), 34, white)
        elif kind == "list":
            for i, y in enumerate((360, 512, 664)):
                d.ellipse((300, y - 36, 372, y + 36), fill=white)
                rr((420, y - 30, 730 - i * 70, y + 30), 30, white)
        elif kind == "clock":
            d.ellipse((222, 222, 802, 802), fill=white)
            d.line([(512, 512), (512, 340)], fill=cut, width=46)
            d.line([(512, 512), (650, 585)], fill=cut, width=46)
            for cx, cy in ((512, 340), (650, 585)):
                d.ellipse((cx - 23, cy - 23, cx + 23, cy + 23), fill=cut)
            d.ellipse((472, 472, 552, 552), fill=cut)
        elif kind == "game":
            rr((262, 262, 762, 762), 110, white)
            for x, y in ((392, 392), (632, 392), (512, 512), (392, 632), (632, 632)):
                d.ellipse((x - 46, y - 46, x + 46, y + 46), fill=cut)
        else:  # іскра
            d.polygon([(512, 200), (582, 442), (824, 512), (582, 582),
                       (512, 824), (442, 582), (200, 512), (442, 442)], fill=white)
            d.ellipse((716, 206, 796, 286), fill=white)
            d.ellipse((246, 742, 306, 802), fill=white)

        # м'яка тінь під символом
        shadow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        shadow.putalpha(glyph.getchannel("A").point(lambda v: int(v * 0.28)))
        shadow = shadow.filter(ImageFilter.GaussianBlur(22))
        shadow = Image.alpha_composite(Image.new("RGBA", (size, size), (0, 0, 0, 0)),
                                       shadow.transform(shadow.size, Image.AFFINE, (1, 0, 0, 0, 1, -18)))
        image = Image.alpha_composite(image, shadow)
        image = Image.alpha_composite(image, glyph)

        # заокруглений квадрат
        mask = Image.new("L", (size, size), 0)
        if hasattr(ImageDraw.Draw(mask), "rounded_rectangle"):
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=int(size * 0.225), fill=255)
        else:
            ImageDraw.Draw(mask).rectangle((0, 0, size - 1, size - 1), fill=255)
        image.putalpha(mask)
        return image

    def _prepare_icon(self, icon_path, seed_name, label, res_root, logs, lang, prompt=""):
        """
        Готує значки res/mipmap-*/ic_launcher.png для всіх щільностей екрана.
        icon_path — файл, який обрав користувач (PNG/JPG/WEBP/BMP/GIF/ICO); якщо не задано —
        створюється значок із першою літерою назви. Повертає True, якщо значок підготовлено.
        """
        for old in res_root.glob("mipmap-*"):
            shutil.rmtree(old, ignore_errors=True)

        source = None
        if icon_path:
            candidate = Path(str(icon_path))
            if candidate.is_file() and candidate.stat().st_size <= 20 * 1024 * 1024:
                source = candidate
            else:
                logs.append(self._get_text("icon_warn", lang, err=f"файл не знайдено або завеликий: {icon_path}"))

        try:
            from PIL import Image
        except ImportError:
            Image = None

        if Image is None:
            # Без Pillow змінити розмір не можемо: PNG кладемо як є, для інших форматів потрібен Pillow
            if source is not None and source.suffix.lower() == ".png":
                target = res_root / "mipmap-xxxhdpi"
                target.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target / "ic_launcher.png")
                logs.append(self._get_text("icon_used", lang, name=source.name))
                return True
            if source is not None:
                logs.append(self._get_text(
                    "icon_warn", lang, err="для JPG/WEBP та інших форматів потрібна бібліотека Pillow (pip install pillow)"))
            return False

        try:
            if source is not None:
                image = Image.open(source).convert("RGBA")
            else:
                image = self._default_icon_image(seed_name or label, prompt)
                if image is None:
                    return False

            width, height = image.size
            side = min(width, height)
            left, top = (width - side) // 2, (height - side) // 2
            image = image.crop((left, top, left + side, top + side))

            resample = getattr(Image, "Resampling", Image).LANCZOS
            for density, px in (("mdpi", 48), ("hdpi", 72), ("xhdpi", 96), ("xxhdpi", 144), ("xxxhdpi", 192)):
                target = res_root / f"mipmap-{density}"
                target.mkdir(parents=True, exist_ok=True)
                image.resize((px, px), resample).save(target / "ic_launcher.png", "PNG")

            if source is not None:
                logs.append(self._get_text("icon_used", lang, name=source.name))
            else:
                logs.append(self._get_text("icon_auto_created", lang))
            return True
        except Exception as e:
            logs.append(self._get_text("icon_warn", lang, err=str(e)))
            for old in res_root.glob("mipmap-*"):
                shutil.rmtree(old, ignore_errors=True)
            return False

    @staticmethod
    def _clean_javac_output(text: str) -> str:
        """Лишає в повідомленні javac лише помилки: без попереджень і без довгих тимчасових шляхів."""
        lines = []
        for line in (text or "").splitlines():
            if line.startswith(("warning:", "Note:")) or re.match(r"^\d+ warnings?$", line.strip()):
                continue
            lines.append(re.sub(r"^.*?MainActivity\.java:", "MainActivity.java:", line))
        cleaned = "\n".join(lines).strip()
        return cleaned or (text or "javac failed")

    @staticmethod
    def _strip_fences(code: str) -> str:
        """Прибирає markdown-обгортку ```java ... ``` з відповіді моделі."""
        if not code:
            return code
        m = re.search(r"```(?:java)?\s*\n(.*?)```", code, re.DOTALL | re.IGNORECASE)
        return m.group(1).strip() if m else code.strip()

    @staticmethod
    def _make_package_name(project_name: str) -> str:
        """
        Унікальне ім'я пакета для кожного проєкту (Android розрізняє додатки саме за ним).
        Той самий проєкт завжди дає те саме ім'я (тож оновлення працює),
        різні проєкти — різні імена (тож можна встановити скільки завгодно додатків).
        """
        # Лише ASCII: кирилиця в імені пакета Android неприпустима
        slug = re.sub(r"[^a-z0-9]", "", project_name.lower().encode("ascii", "ignore").decode("ascii"))
        if not slug or slug[0].isdigit():
            slug = "app" + slug
        slug = slug[:20]
        digest = hashlib.sha256(project_name.encode("utf-8")).hexdigest()[:6]
        return f"com.novacode.{slug}{digest}"

    @staticmethod
    def _apply_package(java_code: str, package_name: str) -> str:
        """Підставляє потрібний пакет у Java-код, згенерований моделлю."""
        code = java_code.replace("com.novacode.app", package_name)
        pattern = r"^\s*package\s+[\w.]+\s*;"
        if re.search(pattern, code, re.MULTILINE):
            return re.sub(pattern, f"package {package_name};", code, count=1, flags=re.MULTILINE)
        return f"package {package_name};\n\n" + code

    def _build_fallback_java(self, prompt: str, project_name: str, package_name: str = "com.novacode.app") -> str:
        """Резервний шаблон MainActivity.java: калькулятор, калькулятор відсотків, лічильник або загальний екран."""
        p = (prompt or "").lower()
        if any(k in p for k in ("відсот", "процент", "складн", "interest", "compound", "депозит", "deposit")):
            kind = "interest"
        elif any(k in p for k in ("калькулятор", "calculator", "calc", "порахуй", "арифметик")):
            kind = "calc"
        elif any(k in p for k in ("лічильник", "счетчик", "счётчик", "counter", "клікер", "clicker")):
            kind = "counter"
        else:
            kind = "plain"

        code = build_template(
            kind,
            project_name,
            package_name,
            self._java_escape(project_name),
            self._java_escape((prompt or "")[:60]),
        )
        return self._ascii_safe(code)


    # ------------------------------------------------------------------
    # Основна збірка — БЕЗ ЗМІН відносно вашого робочого коду
    # (крім одного рядка: виклик self._build_fallback_java)
    # ------------------------------------------------------------------

    def generate_apk_project(self, data: dict) -> dict:
        prompt = data.get("prompt", "Створи мобільний додаток")
        raw_name = data.get("project_name", "")

        # Якщо назва не введена користувачем або є стандартною — генеруємо через name_generator
        if not raw_name or raw_name in ["MyAndroidApp", "СтвориApp", "AndroidApp", "App"]:
            if name_generator and hasattr(name_generator, "generate_from_prompt"):
                raw_name = name_generator.generate_from_prompt(prompt)
            else:
                raw_name = "SmartApp"

        project_name = "".join([c if c.isalnum() else "_" for c in raw_name])
        if not project_name or project_name.startswith("_"):
            project_name = "AndroidApp"

        lang = data.get("language")
        if not lang and lang_manager:
            lang = getattr(lang_manager, "current_lang", "uk")
        if not lang:
            lang = "uk"

        base_dir = ANDROID_WORKSPACE / project_name
        package_name = self._make_package_name(project_name)
        package_path = Path(*package_name.split("."))
        src_dir = base_dir / "src" / package_path
        res_dir = base_dir / "res" / "values"
        build_dir = base_dir / "build"
        classes_dir = build_dir / "classes"

        shutil.rmtree(classes_dir, ignore_errors=True)
        for stale_flat in build_dir.glob("*.flat"):
            try:
                stale_flat.unlink()
            except OSError:
                pass
        logs = _LogList(data.get("log_callback"))

        for d in [src_dir, res_dir, classes_dir]:
            d.mkdir(parents=True, exist_ok=True)

        # Назва на телефоні — така, як її ввів користувач (project_name лише для папок і файлів)
        app_label = self._clean_label(raw_name) or project_name
        label_xml = self._xml_res_escape(app_label)

        strings_xml = f"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">{label_xml}</string>
</resources>
"""
        strings_path = res_dir / "strings.xml"
        strings_path.write_text(strings_xml, encoding="utf-8")

        # Іконка: обрана користувачем або автоматична (літера назви на кольоровому тлі)
        icon_ok = self._prepare_icon(data.get("icon_path"), project_name, app_label,
                                     base_dir / "res", logs, lang, prompt=prompt)
        icon_attr = '\n        android:icon="@mipmap/ic_launcher"' if icon_ok else ""

        manifest_content = f"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{package_name}">
    <uses-sdk android:minSdkVersion="21" android:targetSdkVersion="34" />
    <application
        android:label="@string/app_name"{icon_attr}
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

        # Генеруємо Java-код. Порядок:
        #   1) локальна Qwen2.5-Coder через mobile_model: пише код, ми компілюємо,
        #      а помилки компіляції повертаємо моделі на виправлення;
        #   2) стара версія клієнта без generate_verified (одна спроба + перевірка компіляції);
        #   3) резервний шаблон.
        android_jar_pre = self._get_android_jar()
        java_code = None

        if mobile_model is not None and hasattr(mobile_model, "generate_verified"):
            try:
                java_code = mobile_model.generate_verified(
                    prompt,
                    project_name,
                    package_name,
                    check=lambda code: self._compile_check(code, android_jar_pre),
                    max_attempts=4,
                    log=logs.append,
                )
            except Exception as ex:
                logs.append(self._get_text("qwen_error", lang, err=ex))
                java_code = None
        elif mobile_model and hasattr(mobile_model, "generate_java_code"):
            try:
                candidate = mobile_model.generate_java_code(prompt, project_name)
                if candidate:
                    candidate = self._apply_package(self._strip_fences(candidate), package_name)
                    ok, _ = self._compile_check(candidate, android_jar_pre)
                    if ok:
                        java_code = candidate
            except Exception as ex:
                logs.append(self._get_text("mobile_client_error", lang, err=ex))

        if java_code:
            # \uXXXX-екранування кирилиці: javac на Windows не залежить від кодування
            java_code = self._ascii_safe(self._apply_package(java_code, package_name))
        else:
            logs.append(self._get_text("fallback_template_used", lang))
            java_code = self._build_fallback_java(prompt, project_name, package_name)

        java_file = src_dir / "MainActivity.java"
        java_file.write_text(java_code, encoding="utf-8")

        raw_apk_path = build_dir / f"{project_name}_raw.apk"
        aligned_apk_path = build_dir / f"{project_name}_aligned.apk"
        apk_output_path = build_dir / f"{project_name}.apk"
        for stale_apk in (raw_apk_path, aligned_apk_path, apk_output_path):
            try:
                stale_apk.unlink()
            except OSError:
                pass

        signed_success = False
        try:
            android_jar = self._get_android_jar()
            aapt2_exe = self._get_tool_path("aapt2")

            # Крок 1: Компіляція та створення справжнього APK через aapt2 link
            logs.append(self._get_text("start_aapt2", lang))
            if aapt2_exe and Path(aapt2_exe).exists():
                subprocess.run([
                    aapt2_exe, "compile", "--legacy", "-o", str(build_dir), str(strings_path)
                ], capture_output=True, text=True)

                if icon_ok:
                    icon_failed = False
                    for icon_png in sorted((base_dir / "res").glob("mipmap-*/*.png")):
                        res_icon = subprocess.run([
                            aapt2_exe, "compile", "-o", str(build_dir), str(icon_png)
                        ], capture_output=True, text=True)
                        if res_icon.returncode != 0:
                            icon_failed = True
                            logs.append(self._get_text("icon_warn", lang, err=res_icon.stderr))
                    if icon_failed:
                        # Без значка додаток все одно збереться: прибираємо його з маніфесту
                        manifest_path.write_text(manifest_content.replace(icon_attr, ""), encoding="utf-8")
                        for icon_flat in build_dir.glob("mipmap-*.flat"):
                            icon_flat.unlink()
                        icon_ok = False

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
                # Беремо ВСІ .class (MainActivity$1.class тощо), інакше додаток впаде на запуску
                class_files = [str(p) for p in sorted(classes_dir.rglob("*.class"))]
                d8_extra = ["--min-api", "21"]
                if android_jar:
                    d8_extra.extend(["--lib", android_jar])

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
                        *class_files, *d8_extra, "--output", str(build_dir)
                    ]
                else:
                    d8_exe = self._get_tool_path("d8")
                    cmd_d8 = [d8_exe if d8_exe else "d8", *class_files, *d8_extra, "--output", str(build_dir)]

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

                        if not signed_success:
                            logs.append(
                                "[ПОМИЛКА] APK не вдалося підписати. Перевірте Java/JDK та apksigner."
                            )
                        elif apk_output_path.exists():
                            logs.append(self._get_text("apk_success", lang))

        except Exception as e:
            logs.append(self._get_text("exception", lang, err=str(e)))

        return {
            "path": str(base_dir),
            "apk_path": str(apk_output_path),
            "package_name": package_name,
            "success": apk_output_path.exists(),
            "app_label": app_label,
            "icon_used": icon_ok,
            "java_path": str(java_file),
            "source_code": java_code,
            "logs": "\n".join(logs),
        }


apk_generator = APKGenerator()