# WP05 – XeLaTeX / latexmk Compiler

## Ziel

Kompiliere gerenderte `.tex`-Dateien zu PDF.

## Aufgaben für Codex

1. Erstelle `app/rendering/tex_compiler.py`.
2. Implementiere eine Klasse oder Funktion:
   - `compile_tex(tex_path: Path, output_dir: Path) -> Path`
3. Nutze primär `latexmk`:
   - `latexmk -xelatex -interaction=nonstopmode -halt-on-error`
4. Prüfe vor dem Aufruf, ob `latexmk` verfügbar ist.
5. Gib bei Fehlern eine aussagekräftige Exception aus.
6. Bewahre Log-Dateien im Build-Verzeichnis auf.
7. Keine Rechnung finalisieren, wenn PDF-Erzeugung scheitert.

## Vorgeschlagene Dateien

```text
app/rendering/tex_compiler.py
tests/test_tex_compiler.py
```

## Akzeptanzkriterien

- Compiler-Aufruf ist gekapselt.
- Fehlerausgaben enthalten:
  - Returncode
  - Pfad zur `.tex`
  - kurzer Auszug aus `.log` oder stderr
- Funktion hat keine UI-Abhängigkeit.
- Tests mocken den `subprocess.run`-Aufruf.
- Optionaler Integrationstest wird nur ausgeführt, wenn `latexmk` vorhanden ist.

## Hinweis

Nutze `shutil.which("latexmk")`, um Verfügbarkeit zu prüfen.
