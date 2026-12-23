
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    import polib
except ImportError:
    print("Dependência ausente. Instale com: py -m pip install polib", file=sys.stderr)
    raise SystemExit(1)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MODEL = "koha-translator"
DEFAULT_HOST = "http://localhost:11434"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gera sugestões de tradução usando o modelo personalizado do Ollama."
    )
    parser.add_argument("--version", default="26.11", help="Versão do Koha (padrão: 26.11).")
    parser.add_argument(
        "--catalog",
        help="Arquivo PO ou caminho para o catálogo (padrão: staff-prog da versão).",
    )
    parser.add_argument("--all", action="store_true", help="Gera sugestões para todos os catálogos da versão.")
    parser.add_argument("--output", help="Caminho do JSON de sugestões (somente para um catálogo).")
    parser.add_argument("--model", default=DEFAULT_MODEL, help=f"Modelo Ollama (padrão: {DEFAULT_MODEL}).")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Endereço do Ollama (padrão: {DEFAULT_HOST}).")
    parser.add_argument("--limit", type=int, default=0, help="Limita a quantidade de mensagens (0 = todas).")
    parser.add_argument("--force", action="store_true", help="Regenera sugestões já existentes.")
    parser.add_argument("--timeout", type=int, default=180, help="Tempo limite por mensagem, em segundos.")
    return parser.parse_args()


def translate_with_ollama(text: str, args: argparse.Namespace) -> str:
    """Envia somente a mensagem ao modelo; as instruções vêm do Modelfile."""
    payload = {
        "model": args.model,
        "messages": [
            {"role": "user", "content": text}
        ],
        "think": False,
        "stream": False,
    }

    request = Request(
        args.host.rstrip("/") + "/api/chat",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=args.timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama retornou HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(
            f"Não foi possível conectar ao Ollama em {args.host}. "
            "Verifique se o serviço está em execução."
        ) from exc
    except TimeoutError as exc:
        raise RuntimeError("A solicitação excedeu o tempo limite.") from exc

    message = result.get("message") or {}
    translated = (message.get("content") or "").strip()
    translated = re.sub(r"^\s*```(?:text)?\s*|\s*```\s*$", "", translated, flags=re.IGNORECASE).strip()

    if not translated:
        raise RuntimeError("O modelo retornou uma resposta vazia.")
    return translated


def main() -> int:
    args = parse_args()
    if args.all and (args.catalog or args.output):
        print("Não combine --all com --catalog ou --output.", file=sys.stderr)
        return 2

    if args.all:
        catalog_paths = sorted((ROOT / "catalogs" / args.version).glob("*.po"))
        if not catalog_paths:
            print(f"Nenhum catálogo encontrado em catalogs/{args.version}.", file=sys.stderr)
            return 1
    elif args.catalog:
        catalog_arg = Path(args.catalog)
        catalog_path = catalog_arg if catalog_arg.is_absolute() else ROOT / catalog_arg
        if not catalog_path.is_file() and not catalog_arg.is_absolute():
            catalog_path = ROOT / "catalogs" / args.version / catalog_arg
        catalog_paths = [catalog_path]
    else:
        catalog_paths = [ROOT / "catalogs" / args.version / "pt-BR-staff-prog.po"]

    failures = 0
    for catalog_path in catalog_paths:
        output_path = (
            Path(args.output) if args.output and Path(args.output).is_absolute()
            else ROOT / args.output if args.output
            else ROOT / "suggestions" / args.version / f"{catalog_path.stem}.json"
        )
        failures += process_catalog(catalog_path, output_path, args)
    return 0 if failures == 0 else 2


def process_catalog(catalog_path: Path, output_path: Path, args: argparse.Namespace) -> int:
    if not catalog_path.is_file():
        print(f"Catálogo não encontrado: {catalog_path}", file=sys.stderr)
        return 1

    try:
        catalog = polib.pofile(str(catalog_path), encoding="utf-8")
    except Exception as exc:
        print(f"Não foi possível ler o catálogo PO: {exc}", file=sys.stderr)
        return 1

    candidates = []
    fuzzy_count = 0
    plural_count = 0

    for entry in catalog:
        if entry.obsolete or not entry.msgid:
            continue
        if "fuzzy" in entry.flags:
            fuzzy_count += 1
            continue
        if entry.msgid_plural or entry.msgstr_plural:
            plural_count += 1
            continue
        if not entry.msgstr.strip():
            candidates.append(entry)

    if not candidates:
        print(f"\nCatálogo: {catalog_path.relative_to(ROOT) if catalog_path.is_relative_to(ROOT) else catalog_path}")
        print("Nenhuma mensagem vazia e elegível foi encontrada.")
        print(f"Fuzzy ignoradas: {fuzzy_count}; plurais ignoradas: {plural_count}.")
        return 0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    existing_items = []

    if output_path.exists():
        try:
            existing_items = json.loads(output_path.read_text(encoding="utf-8"))
            if not isinstance(existing_items, list):
                raise ValueError("O conteúdo deve ser uma lista JSON.")
        except (json.JSONDecodeError, ValueError) as exc:
            print(f"Arquivo de sugestões inválido ({output_path}): {exc}", file=sys.stderr)
            return 1

    def key(item: dict) -> tuple[str, str]:
        return (item.get("msgctxt") or "", item.get("msgid") or "")

    suggestions = {
        key(item): item
        for item in existing_items
        if isinstance(item, dict) and isinstance(item.get("msgid"), str)
    }

    pending = [
        entry for entry in candidates
        if args.force or (entry.msgctxt or "", entry.msgid) not in suggestions
    ]

    if args.limit > 0:
        pending = pending[:args.limit]

    if not pending:
        print(f"\nCatálogo: {catalog_path.relative_to(ROOT) if catalog_path.is_relative_to(ROOT) else catalog_path}")
        print("Todas as mensagens elegíveis já possuem sugestões.")
        print("Use --force para gerar novamente as sugestões existentes.")
        return 0

    print(f"\nCatálogo: {catalog_path.relative_to(ROOT) if catalog_path.is_relative_to(ROOT) else catalog_path}")
    print(f"Modelo: {args.model}")
    print(f"Mensagens a processar: {len(pending)}")
    print("As instruções de tradução serão fornecidas exclusivamente pelo Modelfile.\n")

    succeeded = 0
    failed = 0

    for index, entry in enumerate(pending, start=1):
        print(f"[{index}/{len(pending)}] {entry.msgid.replace(chr(10), ' ')[:100]}")

        try:
            translation = translate_with_ollama(entry.msgid, args)
            suggestion = {
                "msgid": entry.msgid,
                "msgstr": translation,
            }
            if entry.msgctxt:
                suggestion["msgctxt"] = entry.msgctxt

            suggestions[key(suggestion)] = suggestion
            succeeded += 1
            print(f"  -> {translation}")
        except Exception as exc:
            failed += 1
            print(f"  ERRO: {exc}", file=sys.stderr)

        # Salva após cada mensagem para preservar o progresso.
        output_path.write_text(
            json.dumps(list(suggestions.values()), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        time.sleep(0.05)

    print("\n===== RESUMO =====")
    print(f"Sugestões geradas: {succeeded}")
    print(f"Falhas:            {failed}")
    print(f"Fuzzy ignoradas:   {fuzzy_count}")
    print(f"Plurais ignoradas: {plural_count}")
    print(f"Arquivo:           {output_path.relative_to(ROOT)}")
    print("\nRevise as sugestões antes de copiá-las para translations/.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
