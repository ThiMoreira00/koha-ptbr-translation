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
    parser.add_argument(
        "--source",
        choices=("auto", "catalog", "build"),
        default="auto",
        help="Origem automática (build com fallback para catalog), catalog ou build.",
    )
    args = parser.parse_args()

    catalogs_dir = ROOT / "catalogs" / args.version
    build_dir = ROOT / "build" / args.version

    if args.catalog:
        catalog_names = [args.catalog]
    else:
        catalog_names = [path.name for path in sorted(catalogs_dir.glob("*.po"))]

    catalogs = []
    for catalog_name in catalog_names:
        catalog_path = catalogs_dir / catalog_name
        build_path = build_dir / catalog_name

        if args.source == "build":
            source_path = build_path
        elif args.source == "catalog":
            source_path = catalog_path
        elif build_path.exists():
            source_path = build_path
        else:
            source_path = catalog_path

        catalogs.append(source_path)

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
