import argparse
from pathlib import Path

import polib


ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser(
        description="Conta traduções presentes nos catálogos PO da versão selecionada."
    )
    parser.add_argument("--version", default="26.11")
    parser.add_argument("--catalog")
    args = parser.parse_args()

    catalogs_dir = ROOT / "catalogs" / args.version

    if args.catalog:
        catalogs = [catalogs_dir / args.catalog]
    else:
        catalogs = sorted(catalogs_dir.glob("*.po"))

    if not catalogs:
        raise FileNotFoundError(f"Nenhum catálogo encontrado em: {catalogs_dir}")

    print(f"Versão: {args.version}")

    grand_total = 0
    grand_translated = 0
    grand_missing = 0
    grand_fuzzy = 0

    for catalog_path in catalogs:
        if not catalog_path.exists():
            raise FileNotFoundError(f"Catálogo não encontrado: {catalog_path}")

        po = polib.pofile(str(catalog_path), encoding="utf-8")
        entries = [
            entry
            for entry in po
            if not entry.obsolete and not entry.msgid_plural
        ]

        translated = sum(bool(entry.msgstr) for entry in entries)
        missing = sum(not entry.msgstr for entry in entries)
        fuzzy = sum("fuzzy" in entry.flags for entry in entries)
        percent = translated / len(entries) * 100 if entries else 100

        grand_total += len(entries)
        grand_translated += translated
        grand_missing += missing
        grand_fuzzy += fuzzy

        print(
            f"{catalog_path.name}: "
            f"{translated}/{len(entries)} traduzidas ({percent:.2f}%); "
            f"faltam {missing}; fuzzy {fuzzy}"
        )

    percent = grand_translated / grand_total * 100 if grand_total else 100

    print("-" * 72)
    print(
        f"TOTAL: {grand_translated}/{grand_total} traduzidas ({percent:.2f}%); "
        f"faltam {grand_missing}; fuzzy {grand_fuzzy}"
    )


if __name__ == "__main__":
    main()
