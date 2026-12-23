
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
    parser.add_argument("--version", default="26.11")
    parser.add_argument("--catalog", help="Arquivo PO ou caminho para o catálogo.")
    parser.add_argument("--translations", help="Arquivo JSON de traduções aprovadas.")
    parser.add_argument("--output", help="Arquivo PO de saída.")
    parser.add_argument(
        "--all", action="store_true", help="Aplica os JSON aprovados a todos os catálogos da versão."
    )
    args = parser.parse_args()

    if args.all and any((args.catalog, args.translations, args.output)):
        parser.error("--all não pode ser combinado com --catalog, --translations ou --output.")

    if args.all:
        catalog_paths = sorted((ROOT / "catalogs" / args.version).glob("*.po"))
        if not catalog_paths:
            raise FileNotFoundError(f"Nenhum catálogo encontrado em catalogs/{args.version}.")
        results = []
        for catalog_path in catalog_paths:
            translations_path = ROOT / "translations" / args.version / f"{catalog_path.stem}.json"
            if not translations_path.is_file():
                print(f"[IGNORADO] Sem traduções aprovadas: {translations_path.relative_to(ROOT)}")
                continue
            output_path = ROOT / "build" / args.version / catalog_path.name
            results.append(apply_translations(catalog_path, translations_path, output_path))
        print(f"\nCatálogos aplicados: {len(results)}")
        return

    catalog_name = args.catalog or "pt-BR-staff-prog.po"
    catalog_arg = Path(catalog_name)
    catalog_path = catalog_arg if catalog_arg.is_absolute() else ROOT / catalog_arg
    if not catalog_path.is_file() and not catalog_arg.is_absolute():
        catalog_path = ROOT / "catalogs" / args.version / catalog_arg

    output_arg = Path(args.output) if args.output else None
    stem = catalog_path.stem
    if not args.catalog and output_arg:
        stem = output_arg.stem
        catalog_path = ROOT / "catalogs" / args.version / f"{stem}.po"
    translations_arg = Path(args.translations) if args.translations else None
    translations_path = (
        translations_arg if translations_arg and translations_arg.is_absolute()
        else ROOT / translations_arg if translations_arg
        else ROOT / "translations" / args.version / f"{stem}.json"
    )
    output_path = (
        output_arg if output_arg and output_arg.is_absolute()
        else ROOT / output_arg if output_arg
        else ROOT / "build" / args.version / f"{catalog_path.stem}.po"
    )

    apply_translations(catalog_path, translations_path, output_path)


def apply_translations(catalog_path: Path, translations_path: Path, output_path: Path) -> int:
    if not catalog_path.is_file():
        raise FileNotFoundError(f"Catálogo não encontrado: {catalog_path}")
    if not translations_path.is_file():
        raise FileNotFoundError(f"Arquivo de traduções não encontrado: {translations_path}")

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
    return applied


if __name__ == "__main__":
    main()
