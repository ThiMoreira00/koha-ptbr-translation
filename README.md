# Koha — Tradução pt-BR

Repositório para manutenção e complementação dos catálogos de tradução para português brasileiro (pt-BR) do Koha.

O projeto separa catálogos originais, auditoria, sugestões de IA, traduções aprovadas e catálogos gerados. Os arquivos originais não são alterados pelos scripts.

## Estrutura

```text
koha-ptbr-translation/
├── audit/
│   └── 26.11/
├── build/
│   └── 26.11/
├── catalogs/
│   └── 26.11/
├── docs/
├── scripts/
│   ├── Modelfile
│   ├── apply_translations.py
│   └── translate_with_ai.py
├── suggestions/
│   └── 26.11/
├── translations/
│   └── 26.11/
└── README.md
```

- `catalogs/`: catálogos PO originais do Koha.
- `audit/`: extrações usadas para auditoria das mensagens.
- `catalogs/`: catálogos PO originais fornecidos pelo Koha; não devem ser editados.
- `suggestions/`: sugestões geradas ou revisadas pela IA; ainda não representam traduções aprovadas.
- `translations/`: traduções revisadas e aprovadas que podem ser aplicadas aos catálogos.
- `build/`: cópias completas dos catálogos com as traduções aprovadas aplicadas.
- `scripts/Modelfile`: fonte única das instruções e parâmetros do modelo tradutor.
- `scripts/translate_with_ai.py`: integração entre os catálogos e o Ollama.
- `scripts/apply_translations.py`: aplicação das traduções aprovadas aos catálogos originais.

## Requisitos

- Python 3.10 ou superior.
- [Ollama](https://ollama.com/) instalado e em execução.
- GNU gettext para validação dos catálogos PO.
- Dependência Python `polib`.

Instale a dependência:

```powershell
py -m pip install polib
```

## Verificar o progresso das traduções

Conte todas as traduções da versão configurada por padrão:

```powershell
py .\scripts\count_translations.py
```

Consulte outra versão ou somente um catálogo:

```powershell
py .\scripts\count_translations.py --version 26.11
py .\scripts\count_translations.py --catalog pt-BR-staff-prog.po
```

Por padrão, o contador usa `build/<versão>/` quando o catálogo gerado existe e volta para `catalogs/<versão>/` para catálogos ainda sem build. Isso permite acompanhar o progresso após aplicar traduções aprovadas.

Para escolher explicitamente a origem:

```powershell
py .\scripts\count_translations.py --source catalog
py .\scripts\count_translations.py --source build
```

O relatório considera somente entradas não obsoletas e não plurais. Entradas vazias são consideradas pendentes, e entradas marcadas como `fuzzy` são informadas separadamente.

## Configurar o modelo de tradução

O projeto utiliza um modelo local personalizado do Ollama. As instruções de tradução ficam exclusivamente no arquivo `scripts/Modelfile`; elas não são duplicadas no código Python.

Baixe o modelo-base indicado no Modelfile. Para a configuração atual:

```powershell
ollama pull qwen3.5:4b
```

Crie o modelo personalizado a partir da raiz do repositório:

```powershell
ollama create koha-translator -f .\scripts\Modelfile
```

Confira se o modelo foi criado:

```powershell
ollama list
```

Sempre que o `Modelfile` for alterado, recrie o modelo com o comando `ollama create` para aplicar as mudanças.

### Responsabilidades

- **Modelfile:** contém as instruções de tradução, terminologia, regras de preservação de placeholders e demais configurações permanentes do modelo.
- **Ollama:** executa o modelo personalizado `koha-translator`.
- **Script Python:** lê as mensagens dos catálogos, envia o texto ao modelo e armazena as respostas como sugestões. Não contém um segundo prompt de sistema nem redefine as regras de tradução.
- **API do Ollama:** recebe `think: false` na chamada de chat para desativar a saída de raciocínio do Qwen3.5. Esse controle é feito na solicitação, não por uma instrução duplicada no Python.

## Gerar sugestões com IA

As sugestões geradas por IA não são definidas nem validadas por um tradutor especialista e não constituem uma tradução profissional ou integral do Koha. Esta ferramenta serve somente como apoio para traduzir frases selecionadas; cada sugestão deve ser avaliada por uma pessoa antes de ser aprovada e aplicada.

Com o Ollama em execução e o modelo `koha-translator` criado, execute na raiz do repositório:

```powershell
py .\scripts\translate_with_ai.py --version 26.11 --catalog pt-BR-staff-prog.po
```

Para gerar sugestões para todos os catálogos PO da versão:

```powershell
py .\scripts\translate_with_ai.py --version 26.11 --all
```

`--catalog` também aceita um caminho para qualquer arquivo PO. Use `--output` para escolher o caminho do JSON de sugestões:

```powershell
py .\scripts\translate_with_ai.py --catalog .\catalogs\26.11\pt-BR-opac-bootstrap.po --output .\suggestions\26.11\pt-BR-opac-bootstrap.json
```

O script:

1. abre `catalogs/26.11/pt-BR-staff-prog.po`;
2. seleciona mensagens sem tradução;
3. ignora entradas `fuzzy`, obsoletas e plurais;
4. envia cada `msgid` ao modelo `koha-translator`;
5. salva as respostas em `suggestions/26.11/pt-BR-staff-prog.json`;
6. persiste o progresso durante a execução.

O script envia somente a mensagem do catálogo como conteúdo do usuário. As instruções e regras de tradução são carregadas do modelo personalizado, por meio do `Modelfile`.

### Opções

Processar somente as primeiras 10 mensagens:

```powershell
py .\scripts\translate_with_ai.py --version 26.11 --catalog pt-BR-staff-prog.po --limit 10
```

Informar outro modelo Ollama:

```powershell
py .\scripts\translate_with_ai.py --version 26.11 --catalog pt-BR-staff-prog.po --model koha-translator
```

Alterar o endereço do serviço Ollama:

```powershell
py .\scripts\translate_with_ai.py --host http://localhost:11434
```

Regenerar sugestões já existentes:

```powershell
py .\scripts\translate_with_ai.py --version 26.11 --catalog pt-BR-staff-prog.po --force
```

Por padrão, sugestões já existentes são preservadas e não são processadas novamente. O parâmetro `--force` permite regenerá-las.

## Revisar e aprovar sugestões

As sugestões são gravadas em JSON com os campos `msgid` e `msgstr`. Quando houver contexto de mensagem, o campo `msgctxt` também será preservado.

Revise cada sugestão antes de aprová-la. Confira especialmente:

- sentido e contexto da interface;
- terminologia bibliotecária e administrativa;
- placeholders, variáveis e sequências de formatação;
- tags HTML/XML, código e sintaxe de templates;
- clareza, concordância e consistência com traduções existentes.

Edite o JSON em `suggestions/26.11/`. Isso não aprova as entradas automaticamente.

Quando terminar a revisão, aprovar todas as sugestões do catálogo é suficiente:

```powershell
py .\scripts\approve_translations.py --version 26.11 --catalog pt-BR-staff-prog.po
```

Para aprovar todos os JSON disponíveis em `suggestions/<versão>/`:

```powershell
py .\scripts\approve_translations.py --version 26.11 --all
```

`--catalog` aceita o nome ou caminho do arquivo PO. Também é possível indicar diretamente os caminhos JSON com `--suggestions` e `--output`.

Por padrão, o script mescla as sugestões aprovadas no JSON correspondente em `translations/26.11/`, atualizando entradas já existentes e preservando entradas aprovadas anteriormente. Para substituir completamente o arquivo aprovado pelas sugestões atuais, use:

```powershell
py .\scripts\approve_translations.py --version 26.11 --catalog pt-BR-staff-prog.po --replace
```

A pasta `suggestions/` não é aplicada automaticamente ao catálogo final.

## Aplicar traduções aprovadas

Depois de revisar e registrar as traduções aprovadas, execute:

```powershell
py .\scripts\apply_translations.py
```

Sem argumentos, o script aplica `pt-BR-staff-prog.po`. Para aplicar todos os catálogos que já possuem traduções aprovadas:

```powershell
py .\scripts\apply_translations.py --version 26.11 --all
```

Para escolher um catálogo por nome ou caminho:

```powershell
py .\scripts\apply_translations.py --version 26.11 --catalog pt-BR-opac-bootstrap.po
```

`--translations` e `--output` aceitam caminhos explícitos. Se apenas `--output` for informado, o nome do arquivo determina o catálogo de entrada e o JSON aprovado correspondente. Catálogos sem JSON aprovado são ignorados no modo `--all`.

O processo não deve modificar o catálogo original. Entradas já traduzidas, fuzzy, ambíguas ou não encontradas são tratadas de forma conservadora, conforme as regras do script.

## Validar o catálogo gerado

No Windows, valide a sintaxe e a formatação do catálogo com:

```powershell
msgfmt --check --check-format -o NUL .\build\26.11\pt-BR-staff-prog.po
```

No Linux ou macOS, substitua `NUL` por `/dev/null`.

Revise também as alterações antes de utilizar o catálogo:

```powershell
git diff -- .\build\26.11\pt-BR-staff-prog.po
```

## Princípios do projeto

- Os catálogos originais são preservados.
- As instruções de tradução ficam centralizadas no `Modelfile`.
- A IA gera sugestões; não aprova traduções.
- Somente traduções revisadas entram em `translations/`.
- Os catálogos completos gerados em `build/` podem ser versionados.
- Placeholders, variáveis, tags, código e metadados PO devem ser preservados.

## Licença

Respeite os avisos de direitos autorais e os termos de licença aplicáveis aos catálogos originais do Koha e às contribuições deste repositório.
