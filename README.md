# Marschbuch PDF Imposition

Ein lokales Kommandozeilenprogramm, das jede Seite eines Marschbuch-PDFs
zweimal auf einem A4-Blatt anordnet.

## Voraussetzungen

- Python 3.10 oder neuer
- [uv](https://docs.astral.sh/uv/)

## Installation

```sh
uv sync
```

`uv sync` erstellt die virtuelle Umgebung, installiert die Laufzeitabhängigkeiten
und installiert Ruff aus der Entwicklungsgruppe.

## Verwendung

```sh
uv run marschbuch eingabe.pdf
```

Optional kannst du den Ausgabepfad und die Markierungen angeben:

```sh
uv run marschbuch eingabe.pdf --output ausgabe.pdf --marks crop
```

Weitere Optionen:

```sh
uv run marschbuch --help
```

## Ruff

```sh
uv run ruff check .
uv run ruff format --check .
```

Um Formatierungen anzuwenden:

```sh
uv run ruff format .
```
