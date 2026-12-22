
import argparse
import json
from datetime import datetime
from pathlib import Path

import polib


ROOT = Path(__file__).resolve().parent.parent

# Identificação do responsável pelas traduções
LAST_TRANSLATOR = "Thiago Moreira <thi.moreira@outlook.com.br>"


def main():
    parser = argparse.ArgumentParser(
        description="Aplica traduções complementares aos catálogos PO do Koha."
    )

    parser.add_argument(
        "--catalog",
        default="catalogs/26.11/pt-BR-staff-prog.po"
    )

    parser.add_argument(
        "--translations",
        default="translations/26.11/pt-BR-staff-prog.json"
    )

    parser.add_argument(
        "--output",
        default="build/26.11/pt-BR-staff-prog.po"
    )

    args = parser.parse_args()

    catalog_path = ROOT / args.catalog
    translations_path = ROOT / args.translations
    output_path = ROOT / args.output

    if not catalog_path.exists():
        raise FileNotFoundError(
            f"Catálogo não encontrado: {catalog_path}"
        )

    if not translations_path.exists():
        raise FileNotFoundError(
            f"Arquivo de traduções não encontrado: {translations_path}"
        )

    with translations_path.open("r", encoding="utf-8") as file:
        translations = json.load(file)

    if not isinstance(translations, list):
        raise ValueError(
            "O JSON deve conter uma lista de traduções."
        )

    po = polib.pofile(str(catalog_path), encoding="utf-8")

    # Atualiza os metadados do tradutor
    po.metadata["Last-Translator"] = LAST_TRANSLATOR
    po.metadata["PO-Revision-Date"] = datetime.now().astimezone().strftime(
        "%Y-%m-%d %H:%M%z"
    )

    applied = 0
    already_translated = 0
    ambiguous = 0
    not_found = 0
    skipped = 0

    for translation in translations:
        msgid = translation.get("msgid")
        msgstr = translation.get("msgstr")
        msgctxt = translation.get("msgctxt")

        if not isinstance(msgid, str) or not isinstance(msgstr, str):
            raise ValueError(
                "Cada entrada precisa ter msgid e msgstr válidos."
            )

        if not msgstr:
            raise ValueError(
                f"Tradução vazia para: {msgid}"
            )

        matches = [
            entry for entry in po
            if not entry.obsolete
            and entry.msgid == msgid
            and not entry.msgid_plural
            and (msgctxt is None or entry.msgctxt == msgctxt)
        ]

        if not matches:
            not_found += 1
            print(f"[NÃO ENCONTRADA] {msgid}")
            continue

        if len(matches) > 1:
            ambiguous += 1
            print(
                f"[AMBÍGUA] {msgid} — informe o contexto msgctxt."
            )
            continue

        entry = matches[0]

        if entry.msgstr:
            already_translated += 1
            print(f"[JÁ TRADUZIDA] {msgid}")
            continue

        if "fuzzy" in entry.flags:
            skipped += 1
            print(f"[IGNORADA: FUZZY] {msgid}")
            continue

        entry.msgstr = msgstr
        applied += 1

        print(f"[APLICADA] {msgid}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    po.save(str(output_path))

    print("\n===== RESUMO =====")
    print(f"Traduções aplicadas: {applied}")
    print(f"Já traduzidas:       {already_translated}")
    print(f"Ambíguas:            {ambiguous}")
    print(f"Não encontradas:     {not_found}")
    print(f"Ignoradas (fuzzy):   {skipped}")

    print(f"\nÚltimo tradutor: {LAST_TRANSLATOR}")
    print(f"Data da revisão: {po.metadata['PO-Revision-Date']}")
    print(f"\nArquivo gerado: {output_path}")


if __name__ == "__main__":
    main()
