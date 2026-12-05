# Validador e Gerador de Boleto — Azure (camada grátis)

Projeto do desafio **DIO | Microsoft Application Platform**: serviço que **gera** e **autentica** boletos, devolvendo o **código de barras**, o **valor** e a imagem do código.

**API pública:** https://boleto-validador-diolab.azurewebsites.net

> Escopo entregue: **gerar e validar**. O ramo opcional `Salvar boleto` (Service Bus + Cosmos DB) do diagrama da DIO **não foi implementado** — o pedido foi só o validador e o boleto.

## Arquitetura

```
Cliente HTTP
   ├── POST /gerar     -> código de barras de 44 dígitos + imagem SVG + valor
   └── POST /validar   -> autentica o código (tamanho, banco, vencimento, valor)
            └── Web App Python 3.11 em App Service Plan F1 (Free), South Africa North
```

A lógica replica as Azure Functions do repositório oficial da DIO (`fnGeradorBoletos` e `fnValidaBoleto`):

- `banco(3)` = `008` (fixo, como no lab)
- `vencimento(8)` = `yyyyMMdd`
- `valor(8)` = valor em centavos, com zero à esquerda
- restante preenchido com `0` até completar **44 caracteres**

## Endpoints

### Gerar boleto — `POST /gerar`
Request:
```json
{ "valor": "123,45", "dataVencimento": "2026-12-20" }
```
Response:
```json
{
  "barcode": "00820261220000123450000000000000000000000000",
  "valorOriginal": 123.45,
  "dataVencimento": "2026-12-20",
  "valorEmbedido": "00001234",
  "imagemSvg": "<svg ...>...</svg>"
}
```

### Validar boleto — `POST /validar`
Request:
```json
{ "barcode": "00820261220000123450000000000000000000000000" }
```
Response:
```json
{ "valido": true, "mensagem": "Boleto válido", "banco": "008", "vencimento": "20-12-2026", "valor": "123.45" }
```

Código inválido devolve `{"valido": false, "mensagem": "..."}` com HTTP 200; campos obrigatórios ausentes devolvem HTTP 400.

### Health check — `GET /health`
```json
{"status":"ok","servico":"validador-boleto","endpoints":["POST /gerar","POST /validar"]}
```

## Testes rápidos (curl)

```bash
BASE=https://boleto-validador-diolab.azurewebsites.net
curl -s $BASE/health
curl -s -X POST $BASE/gerar -H 'Content-Type: application/json' \
  -d '{"valor":"123,45","dataVencimento":"2026-12-20"}'
curl -s -X POST $BASE/validar -H 'Content-Type: application/json' \
  -d '{"barcode":"00820261220000123450000000000000000000000000"}'
```

Resultados verificados no ar: health HTTP 200; geração devolveu barcode de 44 dígitos; validação devolveu `valido: true`, vencimento `20-12-2026` e valor `123.45`; código curto devolve `valido: false`.

## Provisionamento na Azure (camada gratuita)

```bash
# Assinatura: Azure for Students (plano F1 Free, South Africa North)
az webapp create --resource-group DIOLAB001 --plan diolab-apim-plan \
  --name boleto-validador-diolab --runtime "PYTHON:3.11"
az webapp config appsettings set --resource-group DIOLAB001 \
  --name boleto-validador-diolab --settings PORT=8000
az webapp config set --resource-group DIOLAB001 \
  --name boleto-validador-diolab --startup-file "sh startup.sh"

# Empacotar e publicar
python3 -c "import zipfile; z=zipfile.ZipFile('deploy.zip','w'); z.write('app.py'); z.write('startup.sh'); z.close()"
az webapp deploy --resource-group DIOLAB001 --name boleto-validador-diolab \
  --src-path deploy.zip --type zip
```

Status do deploy: `RuntimeSuccessful`, 1 instância, 0 falhas. Custo: **R$ 0** (plano Free).

## Insights

- O lab original usa **Azure Functions + Service Bus + Cosmos DB**; aqui o mesmo contrato de entrada/saída foi mantido em um **Web App Python**, sem dependências pagas.
- O código gerado é **determinístico**: mesmo valor e mesma data produzem sempre o mesmo código de 44 dígitos.
- A validação confere **tamanho**, **somente dígitos**, **data yyyyMMdd** e recupera o **valor** dos dígitos 11–18.
- A imagem é um **SVG ilustrativo** (Code128 simplificado). Para uso bancário real seriam necessários o gerador certificado e os dígitos verificadores oficiais.

## Print do processo

Diagrama do desafio (enunciado DIO) — `Gerador-Boleto` e `Validar-Boleto` implementados; `Salvar boleto` fora de escopo:

![Diagrama do desafio](docs/image.png)

![Arquitetura DIO](docs/image-2.png)

## Referências

- Laboratório original: https://github.com/digitalinnovationone/Microsoft_Application_Platform
- Curso DIO: https://web.dio.me/
- Web App publicada: https://boleto-validador-diolab.azurewebsites.net
