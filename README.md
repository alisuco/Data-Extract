# Extração de dados de notas fiscais usando textract e LLM via AWS bedrock e AWS lambda

## Sobre o Projeto

O presente projeto tem como objetivo construir uma API Rest em Python para receber imagens de notas fiscais e devolver as especificações contidas nas notas. O sistema utiliza uma arquitetura serverless na AWS, combinando OCR (Optical Character Recognition) com inteligência artificial para extrair e estruturar dados fiscais de forma automatizada e precisa.

## Funcionalidades

- **Upload de NF-e** via endpoint REST com suporte a múltiplos formatos (JPG, PNG, PDF)
- **Armazenamento inteligente** em buckets S3 organizados por forma de pagamento
- **Reconhecimento de texto** com Amazon Textract usando análise de formulários
- **Processamento NLP** com spaCy para identificação e validação de campos específicos
- **Enriquecimento contextual** com consulta automática à API da Receita Federal via CNPJ
- **Refinamento de dados** com modelo DeepSeek R1 via AWS Bedrock
- **Classificação automática** por forma de pagamento (dinheiro/PIX vs outros)
- **Validação robusta** de formatos e dados extraídos
- **Retorno padronizado** em JSON com campos estruturados

## Tecnologias Utilizadas

- **AWS Services**:

  - **API Gateway**: Gerenciamento de rotas e endpoints REST
  - **Lambda (Python 3.12)**: Processamento serverless das requisições
  - **S3**: Armazenamento de notas fiscais organizadas por diretórios
  - **Textract**: OCR para extração de texto e análise de formulários
  - **Bedrock**: Acesso ao modelo DeepSeek R1 para refinamento de dados
  - **CloudWatch**: Monitoramento e logs da aplicação

- **Frameworks e Bibliotecas**:

  - **spaCy (v3.7.5)**: Processamento de linguagem natural em português
  - **requests-toolbelt**: Processamento de dados multipart/form-data
  - **boto3**: SDK oficial da AWS para Python
  - **pt_core_news_sm**: Modelo de NLP em português para spaCy

- **APIs Externas**:
  - **ReceitaWS**: Consulta de dados empresariais via CNPJ
- **Modelos de IA**:
  - **DeepSeek R1**: Modelo LLM para estruturação e validação de dados fiscais

## Requisitos

- **Conta AWS** com permissões para:
  - S3 (criação e gestão de buckets)
  - Textract (análise de documentos)
  - Lambda (execução de funções)
  - Bedrock (acesso a modelos LLM)
  - API Gateway (criação de endpoints)
  - CloudWatch (monitoramento e logs)
- **Python 3.12** ou superior
- **Docker** (para build das layers de dependências)
- **Bibliotecas Python**:
  ```bash
  boto3>=1.26.0
  spacy==3.7.5
  requests-toolbelt==1.0.0
  pt-core-news-sm (modelo spaCy em português)
  ```

## Arquitetura da Solução

![Diagrama da Arquitetura](assets/sprints_4-5-6.jpg)

O sistema segue uma arquitetura serverless com os seguintes componentes:

1. **API Gateway**: Recebe requisições HTTP POST no endpoint `/api/v1/invoice`
2. **Lambda Function**: Processa a imagem da nota fiscal através de:
   - Decodificação base64 e parsing multipart
   - Envio para Textract (OCR)
   - Processamento NLP com spaCy
   - Enriquecimento via API da Receita Federal
   - Refinamento com DeepSeek R1 via Bedrock
   - Classificação e armazenamento no S3
3. **S3 Bucket**: Organização automática dentro de um único bucket onde, baseado na forma de pagamento identificada, a imagem da nota fiscal é armazenada na pasta correspondente:
   - `dinheiro/`: Notas pagas em dinheiro ou PIX
   - `outros/`: Demais formas de pagamento
4. **Layer**: Bibliotecas otimizadas (spaCy, dependencies)

## Como utilizar

### Endpoint da API

```
POST https://ulj55qnuof.execute-api.us-east-1.amazonaws.com/grupo-2/api/v1/invoice
```

### Fazendo uma requisição

Acessar via POSTMAN (ou software semelhante) o endpoint POST `/api/v1/invoice` e realizar a requisição, inserindo uma nota fiscal em formato jpg, png ou pdf.

**Exemplo com cURL:**

```bash
curl --location --request POST \
"https://ulj55qnuof.execute-api.us-east-1.amazonaws.com/grupo-2/api/v1/invoice" \
--form file=@NFCEmodelo.jpg
```

**Headers obrigatórios:**

- `Content-Type: multipart/form-data`

**Body:**

- Campo `file`: Arquivo da nota fiscal (JPG, PNG ou PDF)

### Formatos suportados

- **JPG/JPEG**: Imagens de notas fiscais
- **PNG**: Imagens de notas fiscais
- **PDF**: Documentos PDF de notas fiscais

### Processamento interno

1. **Validação**: Verificação do formato do arquivo
2. **OCR**: Extração de texto via Amazon Textract
3. **NLP**: Identificação de entidades e dados com spaCy
4. **Enriquecimento**: Consulta automática de dados empresariais via CNPJ
5. **IA**: Refinamento e estruturação com DeepSeek R1
6. **Armazenamento**: Classificação automática no S3 por forma de pagamento

## Respostas

### Sucesso - 201 Created

Retorna um JSON estruturado com os dados extraídos da nota fiscal:

```json
{
  "nome_emissor": "EMPRESA EXEMPLO LTDA",
  "CNPJ_emissor": "12.345.678/0001-90",
  "endereco_emissor": "RUA EXEMPLO, 123 - CENTRO - SAO PAULO/SP",
  "CNPJ_CPF_consumidor": "123.456.789-00",
  "data_emissao": "15/08/2024",
  "numero_nota_fiscal": "000123456",
  "serie_nota_fiscal": "001",
  "valor_total": "1500,00",
  "forma_pgto": "DINHEIRO"
}
```

**Campos retornados:**

- `nome_emissor`: Razão social da empresa emissora (formatado em maiúsculas)
- `CNPJ_emissor`: CNPJ formatado (XX.XXX.XXX/XXXX-XX)
- `endereco_emissor`: Endereço completo expandido (R→RUA, AV→AVENIDA)
- `CNPJ_CPF_consumidor`: CPF ou CNPJ do consumidor formatado
- `data_emissao`: Data no formato DD/MM/AAAA
- `numero_nota_fiscal`: Número da nota (6-9 dígitos)
- `serie_nota_fiscal`: Série da nota (3 dígitos)
- `valor_total`: Valor total no formato original
- `forma_pgto`: Forma de pagamento classificada (DINHEIRO|PIX|CREDITO|DEBITO|TRANSFERENCIA)

### Erro - 400 Bad Request

```json
{
  "error": "Bad Request",
  "message": "Content-Type invalido ou ausente"
}
```

### Erro - 415 Unsupported Media Type

```json
{
  "error": "Unsupported Media Type",
  "message": "Extensao nao suportada"
}
```

### Erro - 500 Internal Server Error

```json
{
  "error": "Internal Server Error",
  "message": "Mensagem detalhada do erro"
}
```

## Estrutura do Projeto

```
📁 sprints-4-5-6-pb-aws-maio/
├── 📄 README.md                    # Documentação do projeto
├── 📁 assets/                      # Recursos visuais
│   └── sprints_4-5-6.jpg         # Diagrama da arquitetura
├── 📁 dataset/                     # Dados de teste
│   └── NFs.zip                    # Amostras de notas fiscais
├── 📁 functions/                   # Código das funções Lambda
│   └── nf-extract/                # Função principal de extração
│       ├── lambda_function.py     # Handler principal da Lambda
│       ├── operations_data.py     # Operações com Textract e S3
│       ├── model_llm.py          # Interface com DeepSeek R1
│       ├── context_data.py       # Enriquecimento via API Receita
│       └── process_data.py       # Processamento NLP com spaCy
└── 📁 layer/                       # Dependências otimizadas
    ├── build_layer_libs.sh       # Script de build do layer
    ├── Dockerfile                # Container para otimização
    └── requirements.txt          # Dependências Python
```

## Deploy e Configuração

### 1. Preparação das Dependências

```bash
cd layer/
chmod +x build_layer_libs.sh
./build_layer_libs.sh
```

Este script:

- Cria uma imagem Docker otimizada
- Instala as dependências Python
- Remove arquivos desnecessários (**pycache**, tests)
- Gera `layer-libs.zip` otimizado para Lambda

### 2. Configuração AWS

- **Bucket S3**: `"compass-ia-grupo2"`
  - Diretório `dinheiro/`: Notas pagas em dinheiro/PIX
  - Diretório `outros/`: Demais formas de pagamento
- **Lambda Layer**: Upload do `layer-libs.zip`
- **Bedrock**: Acesso ao modelo `us.deepseek.r1-v1:0`
- **API Gateway**: Endpoint configurado com CORS

## Características Técnicas

### Otimizações Implementadas

- **Layer otimizado**: Remoção de arquivos desnecessários e strip de símbolos
- **Processamento em pipeline**: OCR → NLP → Enriquecimento → IA → Classificação
- **Validação robusta**: Múltiplas camadas de validação de dados
- **Fallbacks inteligentes**: Estratégias alternativas para extração de dados
- **Cache de contexto**: Reutilização de dados empresariais consultados

### Algoritmos de Extração

- **Regex patterns**: Para CNPJ, CPF, datas e números de NF
- **NLP contextual**: Identificação baseada em palavras-chave
- **Validação temporal**: Verificação de datas válidas
- **Classificação automática**: Lógica baseada em forma de pagamento

### Segurança e Boas Práticas

- **Validação de input**: Verificação de formatos e tipos de arquivo
- **Error handling**: Tratamento abrangente de exceções
- **Logs estruturados**: CloudWatch para monitoramento
- **Timeouts**: Configuração adequada para APIs externas

## Dificuldades

Durante o desenvolvimento deste projeto, a equipe enfrentou alguns desafios significativos que impactaram o cronograma e a curva de aprendizado. As principais dificuldades encontradas foram:

- **Integração entre os serviços da AWS**: A configuração e integração dos múltiplos serviços AWS (Lambda, S3, Textract, Bedrock, API Gateway) apresentaram complexidades técnicas significativas, especialmente na definição correta de políticas IAM e na configuração de comunicação entre os serviços. A documentação extensa e a necessidade de compreender as nuances de cada serviço demandaram tempo considerável da equipe.

- **Ambiente de desenvolvimento**: O material de apoio fornecido para o desafio gerou confusão inicial quanto ao ambiente de desenvolvimento adequado a ser utilizado. Essa ambiguidade resultou na necessidade de refazer algumas configurações e processos, causando retrabalho e impactando o cronograma planejado pela equipe.

- **Testes através do comando curl**: A validação da API utilizando os comandos curl fornecidos na descrição do desafio apresentou dificuldades práticas. Os testes não funcionaram conforme esperado inicialmente, exigindo debugging adicional e a busca por métodos alternativos de validação da funcionalidade implementada.

## Autores

- [Alison da Costa Silva](https://github.com/alisuco)
- [Caio Henrique Lopes Sousa](https://github.com/cls2311)
- [Filipe da Silva Rodrigues](https://github.com/filipe-rds)
- [Stefhany Nunes Adiers](https://github.com/SNunesA)
