import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def item_key(item: dict) -> tuple[str, str]:
    return (item.get("msgctxt") or "", item.get("msgid") or "")


def load_json(path: Path, label: str) -> list:
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de {label} não encontrado: {path}")

    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"O arquivo de {label} deve conter uma lista JSON: {path}")

    for item in data:
        if not isinstance(item, dict):
            raise ValueError(f"Cada entrada de {label} deve ser um objeto JSON: {path}")
        if not isinstance(item.get("msgid"), str):
            raise ValueError(f"Cada entrada de {label} precisa de msgid: {path}")
        if not isinstance(item.get("msgstr"), str) or not item["msgstr"]:
            raise ValueError(f"Cada entrada de {label} precisa de msgstr: {item.get('msgid')}")

    return data


def main():
    parser = argparse.ArgumentParser(
        description="Aprova sugestões revisadas copiando-as para translations/."
    )
    parser.add_argument("--version", default="26.11")
    parser.add_argument("--catalog", help="Arquivo PO ou caminho para o catálogo.")
    parser.add_argument("--suggestions", help="Arquivo JSON de sugestões revisadas.")
    parser.add_argument("--output", help="Arquivo JSON de traduções aprovadas.")
    parser.add_argument("--all", action="store_true", help="Aprova todos os arquivos JSON de sugestões da versão.")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Substitui o JSON aprovado em vez de mesclá-lo.",
    )
    args = parser.parse_args()

    if args.all and any((args.catalog, args.suggestions, args.output)):
        parser.error("--all não pode ser combinado com --catalog, --suggestions ou --output.")

    if args.all:
        suggestions_paths = sorted((ROOT / "suggestions" / args.version).glob("*.json"))
        if not suggestions_paths:
            raise FileNotFoundError(f"Nenhum arquivo de sugestões encontrado em suggestions/{args.version}.")
        for suggestions_path in suggestions_paths:
            translations_path = ROOT / "translations" / args.version / suggestions_path.name
            approve_file(suggestions_path, translations_path, args.replace)
        return

    if args.suggestions:
        suggestions_arg = Path(args.suggestions)
        suggestions_path = suggestions_arg if suggestions_arg.is_absolute() else ROOT / suggestions_arg
    else:
        stem = Path(args.catalog or "pt-BR-staff-prog.po").stem
        suggestions_path = ROOT / "suggestions" / args.version / f"{stem}.json"

    output_arg = Path(args.output) if args.output else None
    output_stem = output_arg.stem if output_arg else suggestions_path.stem
    translations_path = (
        output_arg if output_arg and output_arg.is_absolute()
        else ROOT / output_arg if output_arg
        else ROOT / "translations" / args.version / f"{output_stem}.json"
    )
    approve_file(suggestions_path, translations_path, args.replace)


def approve_file(suggestions_path: Path, translations_path: Path, replace: bool) -> None:
    suggestions = load_json(suggestions_path, "sugestões")

    if replace:
        approved = suggestions
        replaced = len(suggestions)
        added = len(suggestions)
    else:
        approved_by_key = {}
        if translations_path.exists():
            approved_by_key = {
                item_key(item): item
                for item in load_json(translations_path, "traduções")
            }

        replaced = 0
        added = 0
        for suggestion in suggestions:
            key = item_key(suggestion)
            if key in approved_by_key:
                replaced += 1
            else:
                added += 1
            approved_by_key[key] = suggestion

        approved = list(approved_by_key.values())

    translations_path.parent.mkdir(parents=True, exist_ok=True)
    translations_path.write_text(
        json.dumps(approved, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Sugestões revisadas: {len(suggestions)}")
    print(f"Entradas aprovadas:  {len(approved)}")
    if not replace:
        print(f"Novas:               {added}")
        print(f"Atualizadas:         {replaced}")
    display_path = translations_path.relative_to(ROOT) if translations_path.is_relative_to(ROOT) else translations_path
    print(f"Arquivo:             {display_path}")


if __name__ == "__main__":
    main()
