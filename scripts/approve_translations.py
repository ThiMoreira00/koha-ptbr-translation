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
    parser.add_argument("--catalog", default="pt-BR-staff-prog.po")
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Substitui o JSON aprovado em vez de mesclá-lo.",
    )
    args = parser.parse_args()

    stem = Path(args.catalog).stem
    suggestions_path = ROOT / "suggestions" / args.version / f"{stem}.json"
    translations_path = ROOT / "translations" / args.version / f"{stem}.json"

    suggestions = load_json(suggestions_path, "sugestões")

    if args.replace:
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
    if not args.replace:
        print(f"Novas:               {added}")
        print(f"Atualizadas:         {replaced}")
    print(f"Arquivo:             {translations_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
